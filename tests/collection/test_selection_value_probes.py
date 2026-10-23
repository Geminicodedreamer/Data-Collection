from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("torch")
from test_joint_acquisition import trained
from test_selection_value_diagnostics import registered_manifest
from collectbench import selection_value_diagnostics as diagnostic
from collectbench import selection_value_probes as probes
from collectbench.contracts import ObservedState
from collectbench.utils import atomic_json, read_json


def test_prefix_uses_achieved_cost_floor_not_future_mask():
    assert probes.choose_prefix([0, 3, 6], 10, .2) == 0
    assert probes.choose_prefix([0, 3, 6], 10, .4) == 1
    with pytest.raises(ValueError, match="Initial observations"):
        probes.choose_prefix([3, 6], 10, .2)


@pytest.mark.parametrize("device", ["cpu", pytest.param("cuda", marks=pytest.mark.skipif(
    not __import__("torch").cuda.is_available(), reason="CUDA unavailable"))])
def test_full_pipeline_seals_equal_cost_actions_deduplicates_states_and_replays(trained, tmp_path, monkeypatch, device):
    manifest = registered_manifest(trained, tmp_path)
    manifest["selection_value"]["budget_fractions"] = [.5]
    manifest["matched_state_probes"] = dict(enabled=True, source_budget_fraction=.5,
        state_selectors=["random", "jar_full"], state_fractions=[0., .05, .25], random_probes=3)
    monkeypatch.setattr(diagnostic, "source_identity", lambda: {"code": "fixture"})
    original_evaluate = probes.evaluate_actions
    def check_seal(*args, **kwargs):
        # Every evaluator invocation must have an already durable sealed plan.
        assert len(list(tmp_path.rglob("plan.json"))) >= 1
        return original_evaluate(*args, **kwargs)
    monkeypatch.setattr(probes, "evaluate_actions", check_seal)
    manifest_path = tmp_path / "registered.json"
    atomic_json(manifest_path, manifest)
    assert diagnostic.main(["--manifest", str(manifest_path), "--output", str(tmp_path / "out"), "--device", device]) == 0
    result = read_json(tmp_path / "out/results.json")["results"][0]
    assert result["status"] == result["probe_status"] == "completed", result
    saved = read_json(tmp_path / "out/matched_state_probes/results.json")["results"][0]
    assert saved["status"] == "completed", saved
    assert not saved["missing_sources"]
    empty = [s for s in saved["states"] if s["actual_fraction"] == 0]
    assert len(empty) == 1 and len(empty[0]["memberships"]) == 4
    assert sum(len(s["memberships"]) for s in saved["states"]) == 6
    for state in saved["states"]:
        assert len(state["actions"]) == 11  # eight policies + three random probes
        assert len({a["cost"] for a in state["actions"]}) == 1
        assert all(a["nmae_improvement"] == pytest.approx(a["direct_removal"] + a["remaining_change"])
                   for a in state["actions"])
    report = diagnostic.verify_output(tmp_path / "out")
    assert report["matched_state_probes"]["status"] == "verified"
    from collectbench.selection_value_report import main as report_main
    report_output = tmp_path / "report"
    assert report_main(["--results", str(tmp_path / "out/results.json"), "--manifest", str(manifest_path),
                        "--output", str(report_output)]) == 0
    assert (report_output / "REPORT.md").exists()
    assert (report_output / "MATCHED_STATE_REPORT.md").exists()
    counts = len(list(tmp_path.rglob("plan.json")))
    diagnostic.run_manifest(manifest, tmp_path / "out", device=device, resume=True)
    assert len(list(tmp_path.rglob("plan.json"))) == counts
    # A changed reported gain cannot survive verifier recomputation.
    directory = Path(empty[0]["state_directory"])
    state = read_json(directory / "result.json")
    state["actions"][0]["rho_improvement"] += 1
    atomic_json(directory / "result.json", state)
    with pytest.raises(ValueError, match="improvement or prediction"):
        probes.verify_probe(directory)


def test_evaluator_reveals_only_planned_units_to_decoder(trained):
    model, _, task, truth, _ = trained
    from dataclasses import replace
    task = replace(task, initial_units=(), budget_cap=4.)
    state = ObservedState(np.full(task.n_entries, np.nan), np.zeros(task.n_units, bool), 0., 0)
    config = dict(policy=dict(batch_size=1, action_limit=1, outcome_samples=1), candidates=dict(count=1))
    plan = probes.plan_actions(task, state, model, config, ["random"], 1, 7)
    chosen = plan["actions"][0]["units"]
    seen = []
    class Recorder:
        def infer(self, incoming_task, incoming_state):
            seen.append(incoming_state.mask.copy())
            return model.infer(incoming_task, incoming_state)
    evaluated, evidence = probes.evaluate_actions(task, state, truth, Recorder(), plan)
    assert len(seen) == 2
    assert not seen[0].any()
    assert np.array_equal(seen[1], np.isin(task.unit_of_entry, chosen))
    assert evaluated["actions"][0]["status"] == "completed"
    assert evidence["predictions"].shape == (1, task.n_entries)


def test_unavailable_source_is_reported_not_dropped(trained, tmp_path, monkeypatch):
    manifest = registered_manifest(trained, tmp_path)
    manifest["selection_value"]["arms"] = ["random", "jar_full"]
    manifest["selection_value"]["budget_fractions"] = [.5]
    manifest["matched_state_probes"] = dict(enabled=True, source_budget_fraction=.5,
        state_selectors=["random", "jar_full"], state_fractions=[0.], random_probes=1)
    original = diagnostic.run_trajectory
    def fail_full(*args, **kwargs):
        if args[3] == "jar_full":
            raise RuntimeError("source failure")
        return original(*args, **kwargs)
    monkeypatch.setattr(diagnostic, "run_trajectory", fail_full)
    monkeypatch.setattr(diagnostic, "source_identity", lambda: {"code": "fixture"})
    diagnostic.run_manifest(manifest, tmp_path / "out")
    saved = read_json(tmp_path / "out/matched_state_probes/results.json")["results"][0]
    assert saved["status"] == "failed"
    assert saved["missing_sources"][0]["selector"] == "jar_full"
    report = diagnostic.verify_output(tmp_path / "out")
    assert report["matched_state_probes"]["missing_sources"] == 1


def test_replay_loads_source_with_empty_caches_and_revalidates_identity(trained, tmp_path):
    import copy
    manifest = registered_manifest(trained, tmp_path)
    settings = dict(arms=["random", "jar_full"], budget_fractions=[.5])
    probe_settings = probes.checked_probe_settings(dict(enabled=True, source_budget_fraction=.5,
        state_fractions=[0., .25], random_probes=1), settings)
    spec = manifest["tasks"][0]
    output = tmp_path / "out"
    result = diagnostic.run_task(spec, output, settings=settings, source={"code": "fixture"})
    diagnostic._SOURCES.clear()
    diagnostic._DATA_IDENTITIES.clear()
    diagnostic._MODELS.clear()
    replay = probes.run_probes_for_task(spec, result, output, probe_settings, settings, source={"code": "fixture"})
    assert replay["status"] == "completed"
    assert sum(len(s["memberships"]) for s in replay["states"]) == 4
    bad = copy.deepcopy(spec)
    bad["provenance"]["expected_data_identity"]["data_hash"] = "wrong"
    diagnostic._SOURCES.clear()
    with pytest.raises(ValueError, match="data identity changed"):
        probes.run_probes_for_task(bad, result, tmp_path / "wrong", probe_settings, settings)
