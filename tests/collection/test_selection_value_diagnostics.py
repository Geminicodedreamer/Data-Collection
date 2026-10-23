"""Controlled value diagnostics: actual tiny model, evaluator separation, evidence."""
from dataclasses import replace
from pathlib import Path
import copy

import numpy as np
import pytest

pytest.importorskip("torch")
from test_joint_acquisition import trained
from collectbench import selection_value_diagnostics as diagnostic
from collectbench.data import SparseDataset
from collectbench.utils import atomic_json, digest, file_hash, read_json


def test_frozen_metadata_binding_rejects_changed_inference_config(trained, tmp_path):
    _, checkpoint, task, _, _ = trained
    metadata = read_json(str(checkpoint) + ".json")
    target = tmp_path / "copy.npz"
    target.write_bytes(Path(checkpoint).read_bytes())
    spec = dict(jar_checkpoint=str(target), jar_checkpoint_hash=file_hash(target), sample_id="heldout",
                jar_metadata_hash=digest({k: v for k, v in metadata.items() if k != "checkpoint_hash"}))
    atomic_json(str(target) + ".json", metadata)
    diagnostic._load_model(spec, task, "cpu")
    metadata["training_config"]["kind"] = "joint_no_local"
    atomic_json(str(target) + ".json", metadata)
    with pytest.raises(ValueError, match="metadata differs from frozen"):
        diagnostic._load_model(spec, task, "cpu")


def test_decomposition_distinguishes_direct_removal_and_harmful_reconstruction(trained):
    _, _, task, truth, _ = trained
    before = truth + task.scales
    after = truth + 2 * task.scales
    previous = np.zeros(task.n_entries, bool)
    current = task.unit_of_entry == 0
    after[current] = truth[current]
    result = diagnostic.error_decomposition(task, truth, before, after, previous, current)
    assert result["direct_removal"] > 0
    assert result["remaining_change"] < 0
    assert result["nmae_improvement"] < 0
    assert result["direct_removal"] + result["remaining_change"] == pytest.approx(result["nmae_improvement"])


def test_arm_controls_are_explicit_and_do_not_mutate_defaults():
    original = dict(lookahead_depth=2, action_limit=2, outcome_samples=2)
    assert diagnostic.arm_config("jar_full", original)[:2] == ("joint_acquisition", original)
    method, config, metadata = diagnostic.arm_config("world_error_global", original)
    assert method == "jar_myopic"
    assert config["root_risk_mode"] == "sampled_world"
    assert metadata["objective"] == config["planning_objective"] == "global_nmae"
    assert "root_risk_mode" not in original
    assert diagnostic.arm_config("jar_global", original)[2]["objective"] == "global_ratio"
    with pytest.raises(ValueError, match="registered arms"):
        diagnostic.arm_config("jar_full", dict(original, planning_objective="global_nmae"))


def registered_manifest(trained, tmp_path):
    _, checkpoint, _, _, training_source = trained
    root = training_source.directory.parent
    source = SparseDataset("movement_rss", "val", root)
    spec = dict(dataset="movement_rss", sample_id="generated-val-0", split="val", data_root=str(root),
        thresholds=.2, master_seed=1, jar_checkpoint=str(checkpoint), jar_checkpoint_hash=file_hash(checkpoint),
        config=dict(mode="fixed_budget", split="val", budget_fraction=.5, initial_fraction=0.,
            groups=dict(time_segments=2, column_groups=2), candidates=dict(count=2),
            policy=dict(action_limit=2, outcome_samples=2, lookahead_depth=2, exploration_slot=False),
            execution=dict(task_seconds=30.)),
        provenance=dict(expected_data_identity=source.identity(full_hashes=True)))
    return dict(schema=diagnostic.SCHEMA, tasks=[spec],
        selection_value=dict(arms=list(diagnostic.ARMS), budget_fractions=[.25, .5]))


def test_real_model_all_arms_pair_and_recompute_with_resume(trained, tmp_path, monkeypatch):
    manifest = registered_manifest(trained, tmp_path)
    monkeypatch.setattr(diagnostic, "source_identity", lambda: {"code": "synthetic-test-only"})
    output = tmp_path / "out"
    result = diagnostic.run_manifest(manifest, output)[0]
    assert result["status"] == "completed", result
    assert len(result["rows"]) == 18
    for fraction in (.25, .5):
        rows = [r for r in result["rows"] if r["budget_fraction"] == fraction]
        assert len({r["cost_total"] for r in rows}) == 1
        assert len({r["initial_prediction_hash"] for r in rows}) == 1
        assert len({r["initial_mask_hash"] for r in rows}) == 1
        for row in rows:
            verify = diagnostic.verify_trajectory(row["trajectory_dir"])
            assert verify["status"] == "verified"
            assert row["initial_nmae"] - row["fixed_nmae"] == pytest.approx(
                row["cumulative_direct_removal"] + row["cumulative_remaining_change"])
    resumed = diagnostic.run_manifest(manifest, output, resume=True)[0]
    assert [r["prediction_hash"] for r in resumed["rows"]] == [r["prediction_hash"] for r in result["rows"]]
    assert len(list(output.rglob("attempt-*"))) == 18
    verification = diagnostic.verify_output(output)
    assert verification["verified_trajectories"] == 18
    assert verification["failed_trajectories"] == 0
    changed = copy.deepcopy(manifest)
    changed["selection_value"]["budget_fractions"] = [.5]
    with pytest.raises(ValueError, match="manifest, code or runtime"):
        diagnostic.run_manifest(changed, output, resume=True)
    first = Path(result["rows"][0]["trajectory_dir"])
    metrics = read_json(first / "metrics.json")
    metrics["steps"][1]["metrics"]["rho"] += .2
    atomic_json(first / "metrics.json", metrics)
    with pytest.raises(ValueError, match="metric mismatch: rho"):
        diagnostic.verify_trajectory(first)


def test_random_choices_cannot_observe_hidden_reference(trained, tmp_path):
    model, _, original, truth, _ = trained
    task = replace(original, initial_units=(), budget_cap=3.)
    config = dict(policy=dict(batch_size=1), candidates=dict(count=2))
    identity = dict(checkpoint_hash="generated-fixture")
    first = diagnostic.run_trajectory(task, truth, model, "random", config, 5, tmp_path / "a", identity)
    second = diagnostic.run_trajectory(task, truth + 10., model, "random", config, 5, tmp_path / "b", identity)
    assert first["mask_hash"] == second["mask_hash"]
    assert first["prediction_hash"] != second["prediction_hash"]


def test_registered_budget_key_survives_floating_point_cost_arithmetic(trained, tmp_path):
    model, _, original, truth, _ = trained
    costs = np.full(original.n_units, 3.)
    task = replace(original, initial_units=(), unit_costs=costs, budget_cap=.4 * float(costs.sum()))
    assert task.budget_cap / task.cost_full != .4  # Exercise actual float drift.
    row = diagnostic.run_trajectory(task, truth, model, "random", dict(policy=dict(batch_size=1)), 0,
        tmp_path, dict(checkpoint_hash="fixture", budget_fraction=.4))
    assert row["budget_fraction"] == .4


def test_failed_load_preserves_every_expected_arm_budget(trained, tmp_path, monkeypatch):
    manifest = registered_manifest(trained, tmp_path)
    manifest["tasks"][0]["jar_checkpoint_hash"] = "wrong"
    monkeypatch.setattr(diagnostic, "source_identity", lambda: {"code": "fixture"})
    rows = diagnostic.run_manifest(manifest, tmp_path / "out")[0]["rows"]
    assert len(rows) == 18 and all(row["status"] == "failed" for row in rows)
    assert all("checkpoint hash" in row["error"] for row in rows)
    assert (tmp_path / "out/records.csv").read_text().count("failed") == 18


def test_failures_preserve_prefixes_and_retry(trained, tmp_path, monkeypatch):
    model, _, original, truth, _ = trained
    task = replace(original, initial_units=(), budget_cap=3.)
    config = dict(policy=dict(batch_size=1), candidates=dict(count=2))
    identity = dict(checkpoint_hash="generated-fixture")
    original_select = diagnostic._select_paid_only
    def fail(*args, **kwargs):
        raise RuntimeError("injected-planner-failure")
    monkeypatch.setattr(diagnostic, "_select_paid_only", fail)
    with pytest.raises(RuntimeError, match="injected"):
        diagnostic.run_trajectory(task, truth, model, "random", config, 2, tmp_path, identity)
    assert read_json(tmp_path / "attempt-0001/failure.json")["completed_prefixes"] == 1
    assert not (tmp_path / "metrics.json").exists()
    monkeypatch.setattr(diagnostic, "_select_paid_only", original_select)
    resumed = diagnostic.run_trajectory(task, truth, model, "random", config, 2, tmp_path, identity, resume=True)
    assert resumed["status"] == "completed"
    assert (tmp_path / "attempt-0001/failure.json").exists()
    assert (tmp_path / "attempt-0002/evidence.npz").exists()


def test_development_split_and_settings_guard(trained, tmp_path):
    manifest = registered_manifest(trained, tmp_path)
    spec = dict(manifest["tasks"][0], split="test")
    with pytest.raises(ValueError, match="not test"):
        diagnostic.run_task(spec, tmp_path)
    with pytest.raises(ValueError, match="including random"):
        diagnostic.checked_settings(dict(arms=["jar_full"]))


def test_nested_split_uses_physical_training_partition_and_rejects_leakage(trained, tmp_path):
    manifest = registered_manifest(trained, tmp_path)
    spec = copy.deepcopy(manifest["tasks"][0])
    spec.update(split="train_nested", sample_id="generated-train-11")
    spec["config"]["split"] = "train_nested"
    spec["provenance"]["development_source"] = dict(split="train_nested", ids=["generated-train-11"])
    # The fixture deliberately fitted all training records. Reaching this guard
    # proves train_nested was physically loaded and partitioned, and must fail.
    with pytest.raises(ValueError, match="overlaps checkpoint training"):
        diagnostic.run_task(spec, tmp_path, settings=dict(arms=["random"], budget_fractions=[.5]))
    spec["sample_id"] = "generated-train-0"
    spec["provenance"]["development_source"]["ids"] = ["generated-train-0"]
    with pytest.raises(ValueError, match="outside the held-out"):
        diagnostic.run_task(spec, tmp_path, settings=dict(arms=["random"], budget_fractions=[.5]))
