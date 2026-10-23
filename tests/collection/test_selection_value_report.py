from copy import deepcopy
import json

import pytest

from collectbench.selection_value_diagnostics import SCHEMA, CANDIDATE_PROTOCOL, arm_config
from collectbench.selection_value_report import (
    summarize_results, render_report, write_report, regenerate_report,
    summarize_probes, write_probe_report,
)


def row(arm, error, *, rho=None, fraction=.4, **overrides):
    value = dict(selector=arm, budget_fraction=fraction, status="completed", fixed_nmae=error,
        remaining_nmae=error / .6, rho=error * 10 if rho is None else rho,
        max_group_loss=error * 2, group_losses={"global": error, "hard": error * 2},
        initial_nmae=1., cumulative_direct_removal=.3, cumulative_remaining_change=.7 - error,
        cost_total=4., purchased_entry_fraction=.4, unit_purchased_fraction=.4,
        column_coverage_range=.2, spatial_bin_hhi=.3, group_observed_fractions={"global": .4},
        checkpoint_hash="checkpoint", task_hash="same-task", initial_mask_hash="same-mask",
        initial_prediction_hash="same-initial", evaluation="offline_only", candidate_protocol=CANDIDATE_PROTOCOL,
        **arm_config(arm, {})[2])
    value.update(overrides)
    return value


def task(sample, seed, random=.2, full=.1, *, unit="object", **overrides):
    value = dict(dataset="room", sample_id=sample, master_seed=seed, independent_unit=unit,
        status="completed", rows=[row("random", random), row("jar_full", full)])
    value.update(overrides)
    return value


def manifest(results, *, arms=None, budgets=None):
    return dict(schema=SCHEMA, selection_value=dict(arms=arms or ["random", "jar_full"], budget_fractions=budgets or [.4]),
        tasks=[dict(dataset=r["dataset"], sample_id=r["sample_id"], master_seed=r["master_seed"],
                    jar_checkpoint_hash="checkpoint", split="val") for r in results])


def get_pair(summary, metric="fixed_nmae"):
    return next(p for p in summary["paired_vs_random"] if p["metric"] == metric)


def test_report_cli_rejects_failed_probe_verification_even_when_trajectories_complete(monkeypatch, tmp_path):
    import collectbench.selection_value_report as report
    monkeypatch.setattr(report, "regenerate_report", lambda *args: dict(
        issues=[], source_rows=[], selection_value={"arms": ["random"]},
        evidence_binding={"status": "verified_with_failed_runs"}))
    assert report.main(["--results", "results.json", "--manifest", "manifest.json", "--output", str(tmp_path)]) == 1


def test_source_weighting_and_source_level_win_counts():
    results = [task("a", 0, random=.5, full=.1), task("a", 1, random=.5, full=.7),
               task("a", 2, random=.5, full=.7), task("b", 0, random=.2, full=.4)]
    before = deepcopy(results)
    summary = summarize_results(results, manifest(results))
    assert results == before
    # Seed mean for source a is .5: source a ties, source b loses.
    full = next(g for g in summary["groups"] if g["selector"] == "jar_full")
    assert full["metrics"]["fixed_nmae"] == pytest.approx(.45)
    assert full["complete_source_records"] == 2
    assert full["complete_seed_rows"] == 4
    assert full["independent_units"] == 1
    p = get_pair(summary)
    assert p["mean_difference"] == pytest.approx(.1)
    assert (p["win_count"], p["tie_count"], p["loss_count"]) == (0, 1, 1)


def test_complete_panel_excludes_whole_source_if_any_registered_arm_seed_fails():
    results = [task("a", 0), task("a", 1), task("b", 0)]
    registration = manifest(results)
    results[1]["status"] = "failed"
    results[1]["rows"][1] = dict(selector="jar_full", budget_fraction=.4, status="failed", error="out of memory")
    summary = summarize_results(results, registration)
    assert len(summary["source_rows"]) == 2
    assert all(r["sample_id"] == "b" for r in summary["source_rows"])
    assert summary["excluded_sources"][0]["incomplete_arm_seed_count"] == 1
    assert summary["groups"][0]["complete_source_records"] == 1
    assert summary["groups"][0]["planned_source_records"] == 2
    assert summary["row_status"] == {"completed": 5, "failed": 1}
    assert "out of memory" in render_report(summary)


def test_missing_tasks_and_rows_preserve_manifest_denominators():
    results = [task("a", 0), task("b", 0)]
    registration = manifest(results)
    results = results[:1]
    results[0]["rows"] = results[0]["rows"][:1]
    summary = summarize_results(results, registration)
    assert summary["expected_task_count"] == 2
    assert summary["missing_task_count"] == 1
    assert summary["missing_row_count"] == 3
    assert len(summary["issues"]) == 3
    assert not summary["source_rows"]
    assert all(g["metrics"]["fixed_nmae"] is None for g in summary["groups"])
    assert "没有完整配对" in render_report(summary)


@pytest.mark.parametrize("field,value,match", [
    ("objective", "global_nmae", "objective metadata"),
    ("root_risk_mode", "sampled_world", "root_risk_mode metadata"),
    ("candidate_protocol", "legacy_gate", "candidate protocol"),
    ("evaluation", "online", "evaluation metadata"),
    ("cost_total", 3., "Unpaired comparison: cost_total"),
    ("initial_mask_hash", "different", "Unpaired comparison: initial_mask_hash"),
    ("initial_prediction_hash", "different", "Unpaired comparison: initial_prediction_hash"),
    ("task_hash", "different", "Unpaired comparison: task_hash"),
    ("checkpoint_hash", "different", "registered manifest"),
    ("fixed_nmae", float("nan"), "Nonfinite"),
    ("max_group_loss", 3., "Raw worst-group"),
    ("cumulative_remaining_change", .91, "does not telescope"),
])
def test_wrong_objectives_or_unpaired_or_invalid_values_are_rejected(field, value, match):
    results = [task("a", 0)]
    results[0]["rows"][1][field] = value
    with pytest.raises(ValueError, match=match):
        summarize_results(results, manifest(results))


def test_duplicate_tasks_rows_and_unregistered_results_are_rejected():
    results = [task("a", 0)]
    registration = manifest(results)
    with pytest.raises(ValueError, match="Duplicate result task"):
        summarize_results(results * 2, registration)
    results[0]["rows"].append(deepcopy(results[0]["rows"][0]))
    with pytest.raises(ValueError, match="Duplicate result arm-budget"):
        summarize_results(results, registration)
    with pytest.raises(ValueError, match="outside the registered manifest"):
        summarize_results([task("unknown", 0)], registration)


def test_objective_mismatch_and_harmful_decoder_update_remain_visible():
    results = [task("a", 0, random=.2, full=.5)]
    results[0]["rows"][1].update(rho=.5, cumulative_direct_removal=.8, cumulative_remaining_change=-.3)
    summary = summarize_results(results, manifest(results))
    assert get_pair(summary)["mean_difference"] == pytest.approx(.3)
    assert get_pair(summary, "rho")["mean_difference"] == pytest.approx(-1.5)
    assert get_pair(summary, "cumulative_direct_removal")["mean_difference"] == pytest.approx(.5)
    assert get_pair(summary, "cumulative_remaining_change")["mean_difference"] == pytest.approx(-.8)
    report = render_report(summary)
    assert "未购部分改善" in report and "不能把 rho 下降" in report
    assert "过拟合" in report and "不作显著性判断" in report


def test_fully_registered_nine_arm_metadata_is_preserved():
    from collectbench.selection_value_diagnostics import ARMS
    result = task("a", 0)
    result["rows"] = [row(arm, .1) for arm in ARMS]
    summary = summarize_results([result], manifest([result], arms=list(ARMS)))
    objectives = {g["selector"]: g["objective"] for g in summary["groups"]}
    assert objectives["jar_global"] == "global_ratio"
    assert objectives["world_error_global"] == "global_nmae"
    assert objectives["random"] is None
    assert len(summary["source_rows"]) == 9


def test_each_budget_has_its_own_complete_panel_and_datasets_are_not_pooled():
    results = [task("a", 0), dict(task("b", 0), dataset="metro")]
    registration = manifest(results, budgets=[.2, .4])
    results[0]["rows"] += [row("random", .5, fraction=.2), row("jar_full", .4, fraction=.2)]
    summary = summarize_results(results, registration)
    assert len(summary["groups"]) == 8
    metro_small = [g for g in summary["groups"] if g["dataset"] == "metro" and g["budget_fraction"] == .2]
    assert all(g["complete_source_records"] == 0 for g in metro_small)
    assert "metrics" not in summary


def test_seed_identity_and_development_split_guards():
    results = [task("a", 0, unit="one"), task("a", 1, unit="two")]
    with pytest.raises(ValueError, match="Independent source unit"):
        summarize_results(results, manifest(results))
    results = [task("a", 0), task("a", 1)]
    registration = manifest(results)
    registration["tasks"][0]["split"] = "test"
    with pytest.raises(ValueError, match="not test"):
        summarize_results(results, registration)


def test_write_report_generates_csvs_without_mutating_input(tmp_path):
    results = [task("a", 0)]
    registration = manifest(results)
    before = deepcopy(results), deepcopy(registration)
    summary = write_report(results, tmp_path, manifest=registration)
    assert (results, registration) == before
    assert json.loads((tmp_path / "summary.json").read_text(encoding="utf-8")) == summary
    assert (tmp_path / "REPORT.md").read_text(encoding="utf-8") == render_report(summary)
    assert (tmp_path / "source_means.csv").is_file()
    assert (tmp_path / "paired_vs_random.csv").is_file()
    assert (tmp_path / "issues.csv").is_file()
    assert not list(tmp_path.glob("*.tmp"))
    with pytest.raises(ValueError, match="registered manifest"):
        write_report(results, tmp_path)


def test_regeneration_reverifies_evidence_and_binds_input_files(tmp_path, monkeypatch):
    from collectbench import selection_value_diagnostics as runner
    results = [task("a", 0)]
    registration = manifest(results)
    results_path, manifest_path = tmp_path / "results.json", tmp_path / "manifest.json"
    results_path.write_text(json.dumps(dict(schema=SCHEMA, results=results)), encoding="utf-8")
    manifest_path.write_text(json.dumps(registration), encoding="utf-8")
    called = []
    def verify(path):
        called.append(path)
        return dict(status="verified", failed_trajectories=0)
    monkeypatch.setattr(runner, "verify_output", verify)
    summary = regenerate_report(results_path, manifest_path, tmp_path / "report")
    assert called == [tmp_path]
    assert summary["evidence_binding"]["status"] == "verified"
    assert len(summary["evidence_binding"]["results_sha256"]) == 64
    def failed(path):
        raise ValueError("evidence corrupt")
    monkeypatch.setattr(runner, "verify_output", failed)
    with pytest.raises(ValueError, match="evidence corrupt"):
        regenerate_report(results_path, manifest_path, tmp_path / "bad")


def probe_task(sample="a", seed=0, *, random_error=(.4, .6), jar_error=.3):
    actions = []
    for label, arm, error in [("jar_full", "jar_full", jar_error),
                              ("random_0", "random", random_error[0]), ("random_1", "random", random_error[1])]:
        actions.append(dict(selector=label, arm=arm, status="completed", cost=1.,
            metrics=dict(fixed_nmae=error, rho=error * 10, group_losses={"global": error}),
            direct_removal=.2, remaining_change=.8 - error, nmae_improvement=1. - error,
            evaluation="offline_real_return_only", **arm_config(arm, {})[2]))
    state = dict(state_id="empty", status="completed", actual_fraction=0.,
                 before=dict(fixed_nmae=1., rho=10.), actions=actions,
                 memberships=[dict(selector=origin, requested_fraction=0., actual_fraction=0.)
                              for origin in ("random", "jar_full")])
    return dict(dataset="room", sample_id=sample, master_seed=seed, independent_unit="source",
                states=[state], status="completed")


def probe_manifest(results):
    registration = manifest(results)
    registration["matched_state_probes"] = dict(enabled=True, state_fractions=[0.], random_probes=2)
    return registration


def test_probes_average_random_actions_then_seeds_then_sources_and_deduplicate_initial(tmp_path):
    results = [probe_task("a", 0, jar_error=.1), probe_task("a", 1, jar_error=.3),
               probe_task("b", 0, jar_error=.6)]
    summary = write_probe_report(results, tmp_path, probe_manifest(results))
    assert summary["unique_physical_states"] == 3
    assert summary["complete_condition_seed_states"] == 3  # Not 6 despite two origin memberships.
    group, = summary["groups"]
    assert group["source_count"] == 2
    assert group["state_origin"] == "common_initial"
    nmae = group["metrics"]["fixed_nmae"]
    assert nmae["mean"] == pytest.approx(.4)
    assert nmae["random_mean"] == pytest.approx(.5)
    assert nmae["mean_difference"] == pytest.approx(-.1)
    assert (nmae["lower_count"], nmae["tie_count"], nmae["higher_count"]) == (1, 0, 1)
    assert (tmp_path / "MATCHED_STATE_REPORT.md").is_file()
    assert (tmp_path / "matched_state_source_means.csv").is_file()


def test_probe_failed_random_action_excludes_entire_source_panel_without_reweighting():
    results = [probe_task("a", 0), probe_task("a", 1), probe_task("b", 0)]
    registration = probe_manifest(results)
    results[1]["states"][0]["actions"][1]["status"] = "failed"
    summary = summarize_probes(results, registration)
    assert len(summary["source_rows"]) == 1
    assert summary["source_rows"][0]["sample_id"] == "b"
    assert summary["excluded_sources"][0]["missing_seed_states"] == 1
    assert summary["issues"][0]["status"] == "incomplete_action_panel"


def test_probe_metadata_cost_and_decomposition_guards():
    for field, value, error in [("objective", "global_nmae", "metadata"),
                                ("cost", 2., "root cost"), ("remaining_change", .99, "does not telescope")]:
        results = [probe_task()]
        results[0]["states"][0]["actions"][0][field] = value
        with pytest.raises(ValueError, match=error):
            summarize_probes(results, probe_manifest(results))


def test_probe_missing_registered_task_keeps_planned_counts():
    results = [probe_task("a"), probe_task("b")]
    registration = probe_manifest(results)
    summary = summarize_probes(results[:1], registration)
    assert summary["missing_task_count"] == 1
    assert summary["groups"][0]["planned_source_count"] == 2
    assert summary["groups"][0]["source_count"] == 1


def test_failure_before_state_creation_is_visible_in_probe_report(tmp_path):
    result = probe_task()
    result.update(status="failed", states=[], error="Source loader failed before planning")
    summary = write_probe_report([result], tmp_path, probe_manifest([result]))
    assert summary["failed_task_count"] == 1
    assert summary["unique_physical_states"] == 0
    assert summary["issues"][0]["status"] == "failed_probe_task"
    assert not summary["source_rows"]
    text = (tmp_path / "MATCHED_STATE_REPORT.md").read_text(encoding="utf-8")
    assert "Source loader failed before planning" in text
    assert "失败任务 1" in text


def test_real_runner_and_probe_archives_regenerate_reports(tmp_path, tmp_path_factory, monkeypatch):
    pytest.importorskip("torch")
    from test_joint_acquisition import trained
    from test_selection_value_diagnostics import registered_manifest
    from collectbench import selection_value_diagnostics as runner
    fixture = trained.__wrapped__(tmp_path_factory)
    registration = registered_manifest(fixture, tmp_path)
    registration["selection_value"]["budget_fractions"] = [.4]
    registration["matched_state_probes"] = dict(enabled=True, source_budget_fraction=.4,
        state_selectors=["random", "jar_full"], state_fractions=[0., .2], random_probes=2)
    monkeypatch.setattr(runner, "source_identity", lambda: {"code": "synthetic-fixture-only"})
    root = tmp_path / "run"
    results = runner.run_manifest(registration, root)
    assert results[0]["status"] == "completed"
    summary = regenerate_report(root / "results.json", root / "manifest.json", root / "report")
    assert summary["evidence_binding"]["status"] == "verified"
    assert len(summary["source_rows"]) == 9
    probes = json.loads((root / "report/matched_state_summary.json").read_text(encoding="utf-8"))
    assert probes["evidence_binding"]["status"] == "verified"
    assert len(probes["groups"]) == 24
    assert all(g["source_count"] == 1 for g in probes["groups"])
