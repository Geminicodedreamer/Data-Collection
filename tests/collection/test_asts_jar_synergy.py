"""Native ASTS mask fidelity, train-only feedback, and matched mask adaptation."""
import copy
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import numpy as np
import pytest

pytest.importorskip("torch")
from test_joint_acquisition import trained
from test_selection_value_diagnostics import registered_manifest
from test_acquisition_diagnostics import edge_task, fake_asts
from collectbench.acquisition_diagnostics import acquire_asts
from collectbench.asts_jar import ASTSRankingPolicy, load_asts, ranked_completion
from collectbench.asts_jar_training import fit_layout, register_layout, mask_bank, adapt_decoder, training_source
from collectbench.oracle import ObservationOracle
from collectbench.utils import atomic_json, digest, file_hash, read_json
from server.asts_jar_synergy import ARMS


@pytest.mark.parametrize("initial", [(), (0,), (3,)])
def test_direct_batches_preserve_native_edge_grouped_mask(initial):
    from dataclasses import replace
    task = replace(edge_task(), initial_units=initial, budget_cap=2.4)
    asts = fake_asts(features=2)
    results = []
    for offset in (0., 1000.):
        oracle = ObservationOracle(task, np.arange(task.n_entries) + offset)
        if initial:
            oracle.acquire(np.array(initial))
        native = ObservationOracle(task, np.arange(task.n_entries) + offset)
        if initial:
            native.acquire(np.array(initial))
        acquire_asts(task, native, asts)
        policy = ASTSRankingPolicy(asts, dict(batch_size=1))
        policy.reset(task, oracle.state())
        while True:
            action = policy.next_action(oracle.state(), oracle.remaining_budget, None)
            if action.kind == "stop":
                break
            oracle.acquire(np.array(action.units))
        np.testing.assert_array_equal(oracle.state().purchased, native.state().purchased)
        results.append(oracle.state().purchased)
    np.testing.assert_array_equal(*results)
    assert not asts.recorder.calls


def panel_with_asts(trained, tmp_path):
    from baselines.asts.baseline import ASTS
    from collectbench.legacy_runtime.data import Layout
    from collectbench.development import checkpoint_training_ids
    manifest = registered_manifest(trained, tmp_path)
    spec = manifest["tasks"][0]
    spec["config"].update(budget_fraction=.4)
    spec["provenance"].update(development_source=dict(split="val", ids=[spec["sample_id"]]),
        checkpoint_training_records=dict(jar=sorted(checkpoint_training_ids(read_json(str(trained[1]) + ".json"), "jar", spec["dataset"]))))
    asts = ASTS(Layout(spec["dataset"], (4, 1), 2, True, "vector"),
        dict(rate=.4, initial_sensors=1, training_record_ids={spec["dataset"]: ["generated-train-0", "generated-train-1"]}))
    asts.ranking = np.array([3, 1, 0, 2])
    asts.residual_rank_length = 3
    asts.selected_config = dict(prior_range=1., minimum_distance=.1, boundary_distance=0.)
    asts.prior = SimpleNamespace(mean=np.zeros(2), variance=1.)
    path = tmp_path / "asts.checkpoint"
    asts.save(path)
    ids = ["generated-train-0", "generated-train-1"]
    metadata = dict(checkpoint_hash=file_hash(path), method="asts", dataset=spec["dataset"], split="train",
        data_hash=spec["provenance"]["expected_data_identity"]["data_hash"],
        normalization_hash=spec["provenance"]["expected_data_identity"]["files"]["normalization.json"],
        config=asts.config, layout=asts.layout.as_dict(), training_record_ids=ids,
        history=[dict(stage="old_INLA")], training_seconds=100., field_visits=99)
    atomic_json(str(path) + ".collection.json", metadata)
    spec.update(asts_checkpoint=str(path), asts_checkpoint_hash=file_hash(path), asts_metadata_hash=digest(metadata))
    spec["provenance"]["checkpoint_training_records"]["asts"] = ids
    manifest["selection_value"] = dict(arms=ARMS, budget_fractions=[.4])
    manifest["matched_state_probes"] = dict(enabled=True, source_budget_fraction=.4,
        state_selectors=["random", "jar_full"], state_fractions=[0., .2], random_probes=4)
    return manifest


def test_layout_training_only_and_matched_adaptation(trained, tmp_path):
    from methods.models import load_model
    manifest = panel_with_asts(trained, tmp_path)
    spec = manifest["tasks"][0]
    parent_hash = file_hash(spec["jar_checkpoint"])
    layout = fit_layout(spec, tmp_path / "layout", "cpu")
    fitted = read_json(layout)
    original = read_json(spec["asts_checkpoint"])
    assert fitted["ranking"][0] == original["ranking"][0]
    assert fitted["selected_config"] == original["selected_config"]
    assert file_hash(spec["jar_checkpoint"]) == parent_hash
    meta = read_json(str(layout) + ".collection.json")
    assert meta["history"][0]["prefix"] == [3]
    assert meta["parent_asts"]["original_fitting_metadata"]["history"][0]["stage"] == "old_INLA"
    assert meta["training_record_ids"] == ["generated-train-0", "generated-train-1"]
    with pytest.raises(ValueError, match="actual training split"):
        training_source(spec, [spec["sample_id"]])
    spec = register_layout(spec, layout)
    bank_mask = mask_bank(spec, tmp_path / "bank", "cpu")
    assert bank_mask["all_families_equal_count"]
    paths = [adapt_decoder(spec, tmp_path / "bank", tmp_path / condition, "cpu", condition, 0, updates=16)
             for condition in ("random_control", "mask_mixture")]
    records = [read_json(p.parent / "adaptation.json") for p in paths]
    assert records[0]["schedule_hash"] == records[1]["schedule_hash"]
    assert any(a["mask_hash"] != b["mask_hash"] for a, b in zip(records[0]["history"], records[1]["history"]))
    parent = load_model(spec["jar_checkpoint"])
    for path, record in zip(paths, records):
        adapted = load_model(path)
        assert len(record["history"]) == 16
        for key, parameter in parent.network.impact.state_dict().items():
            np.testing.assert_array_equal(parameter.numpy(), adapted.network.impact.state_dict()[key].numpy())
        np.testing.assert_array_equal(parent.prior.basis, adapted.prior.basis)
        assert any(not np.array_equal(p.detach().numpy(), q.detach().numpy()) for p, q in
                   zip(parent.network.decoder.parameters(), adapted.network.decoder.parameters()))
    manifest["tasks"][0] = spec
    atomic_json(tmp_path / "panel.json", manifest)
    result = subprocess.run([sys.executable, "-m", "collectbench.selection_value_diagnostics",
        "--manifest", str(tmp_path / "panel.json"), "--output", str(tmp_path / "cli"), "--device", "cpu", "--resume"],
        cwd=Path(__file__).resolve().parents[2], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    verification = read_json(tmp_path / "cli/verification.json")
    assert verification["status"] == verification["matched_state_probes"]["status"] == "verified"
    assert verification["verified_trajectories"] == len(ARMS)
    assert verification["matched_state_probes"]["verified_actions"] > 0
    from collectbench.selection_value_report import main
    main(["--results", str(tmp_path / "cli/results.json"), "--manifest", str(tmp_path / "panel.json"),
          "--output", str(tmp_path / "report")])
    assert "asts_jar_feedback" in (tmp_path / "report/MATCHED_STATE_REPORT.md").read_text()
    from collectbench.selection_value_diagnostics import run_manifest
    run_manifest(manifest, tmp_path / "cli", resume=True)


def test_layout_identity_rejects_sidecar_and_development_leak(trained, tmp_path):
    from collectbench.data import SparseDataset, build_task
    manifest = panel_with_asts(trained, tmp_path)
    spec = manifest["tasks"][0]
    source = SparseDataset(spec["dataset"], "val", spec["data_root"])
    task, _, _ = build_task(source, spec["sample_id"], spec["thresholds"], spec["config"], 0)
    load_asts(spec, task)
    changed = copy.deepcopy(spec)
    changed["sample_id"] = "generated-train-0"
    with pytest.raises(ValueError, match="overlaps ASTS training"):
        load_asts(changed, task)
    sidecar = Path(spec["asts_checkpoint"] + ".collection.json")
    metadata = read_json(sidecar)
    metadata["config"]["rate"] = .5
    atomic_json(sidecar, metadata)
    with pytest.raises(ValueError, match="metadata differs"):
        load_asts(spec, task)
