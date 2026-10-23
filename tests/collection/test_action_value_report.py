from copy import deepcopy
import json

import pytest

from collectbench.action_value_report import (
    INPUT_SCHEMA, main, regenerate_report, render_report, summarize_results, write_report,
)
from collectbench.utils import digest


def state(value, *, fraction=.1, actual=.1, **summary):
    metrics = dict(screening_regret=value, scoring_regret=2 * value, total_regret=3 * value,
                   shortlist_best_hit=True, effect_sign_agreement=.5, effect_mae=.2,
                   effect_rho_rank_correlation=.8, horizon_rank_correlation=.4)
    metrics.update(summary)
    return dict(state_selector="random", requested_fraction=fraction, actual_fraction=actual,
                status="completed", summary=metrics)


def task(sample, seed, rows, *, status="completed", unit="shared", **extra):
    return dict(dataset="room", sample_id=sample, master_seed=seed, independent_unit=unit,
                status=status, rows=rows, **extra)


def test_averages_seeds_within_source_before_equal_source_weighting():
    results = [
        task("a", 0, [state(0, actual=.1, effect_sign_agreement=.2, shortlist_best_hit=True)]),
        task("a", 1, [state(3, actual=.12, effect_sign_agreement=.4, shortlist_best_hit=False)]),
        task("a", 2, [state(6, actual=.1, effect_sign_agreement=.6, shortlist_best_hit=False)]),
        task("b", 0, [state(9, actual=.15, effect_sign_agreement=.8, shortlist_best_hit=True)]),
    ]
    original = deepcopy(results)
    summary = summarize_results(results)
    assert results == original
    group, = summary["groups"]
    assert group["metrics"]["screening_regret"]["mean"] == 6  # Pooled-row mean would be 4.5.
    assert group["metrics"]["effect_sign_agreement"]["mean"] == pytest.approx(.6)
    assert group["metrics"]["shortlist_best_hit"]["mean"] == pytest.approx(2 / 3)
    assert group["source_count"] == 2
    assert group["independent_unit_count"] == 1
    assert group["seed_row_count"] == 4
    assert (group["actual_fraction_min"], group["actual_fraction_max"]) == (.1, .15)


def test_null_and_nonfinite_correlations_are_excluded_with_denominators():
    summary = summarize_results([
        task("a", 0, [state(1, effect_rho_rank_correlation=None)]),
        task("a", 1, [state(1, effect_rho_rank_correlation=1)]),
        task("a", 2, [state(1, effect_rho_rank_correlation=float("nan"))]),
        task("b", 0, [state(1, effect_rho_rank_correlation=-1)]),
    ])
    stat = summary["groups"][0]["metrics"]["effect_rho_rank_correlation"]
    assert stat == dict(mean=0., source_count=2, row_count=2, excluded_row_count=2)
    text = render_report(summary)
    assert "0 (2/2)" in text
    assert "null" in text and "不记作零" in text


def test_failed_terminal_skipped_and_empty_tasks_are_retained_without_imputation():
    results = [
        task("a", 0, [state(4), dict(state_selector="jar_full", requested_fraction=.2,
                                   status="failed", error="model mismatch | candidate")], status="failed"),
        task("a", 1, [dict(state_selector="random", requested_fraction=.1,
                           status="terminal_no_action", reason="no affordable units")]),
        task("b", 0, [dict(state_selector="random", status="skipped", reason="earlier failure")], status="failed"),
        task("c", 0, [], status="failed", error="checkpoint missing"),
    ]
    summary = summarize_results(results)
    assert summary["task_count"] == 4
    assert summary["empty_task_count"] == 1
    assert summary["row_count"] == 4
    assert summary["aggregated_row_count"] == 1
    assert summary["row_status"] == dict(completed=1, failed=1, skipped=1, terminal_no_action=1)
    assert len(summary["issues"]) == 4
    assert summary["groups"][0]["metrics"]["screening_regret"]["mean"] == 4
    text = render_report(summary)
    for reason in ("model mismatch \\| candidate", "no affordable units", "earlier failure", "checkpoint missing"):
        assert reason in text
    assert "条件于成功状态" in text


def test_duplicate_zero_checkpoint_is_excluded_instead_of_reweighted():
    duplicate = state(1000, fraction=.1, actual=0.)
    duplicate["duplicate_of_fraction"] = 0.
    summary = summarize_results([task("a", 0, [state(2, fraction=0., actual=0.), duplicate])])
    assert summary["row_status"]["completed"] == 2
    assert summary["duplicate_row_count"] == 1
    assert summary["aggregated_row_count"] == 1
    assert len(summary["groups"]) == 1
    assert summary["groups"][0]["requested_fraction"] == 0
    assert summary["groups"][0]["metrics"]["screening_regret"]["mean"] == 2
    assert "首次请求比例为 0.0" in render_report(summary)


def test_requested_fraction_and_state_selectors_are_separate_conditions():
    jar = state(10)
    jar["state_selector"] = "jar_full"
    summary = summarize_results([task("a", 0, [state(1), state(3, fraction=.2, actual=.25), jar])])
    assert len(summary["groups"]) == 3
    text = render_report(summary)
    assert "不保证不同轨迹具有相同已购成本" in text
    assert "快照不要求嵌套" in text
    assert "不是三个独立训练种子" in text
    assert "有限根动作探测池" in text
    assert "按根动作分配的随机数流" in text


def test_partial_metric_denominators_and_unknown_independent_units_remain_visible():
    row = state(2, effect_mae=None)
    summary = summarize_results([task("a", 0, [row], unit=None), task("b", 0, [state(4)], unit="b")])
    group, = summary["groups"]
    assert group["independent_unit_count"] == 1
    assert group["sources_missing_independent_unit"] == 1
    assert group["metrics"]["effect_mae"]["source_count"] == 1
    text = render_report(summary)
    assert "1+未知1源" in text
    assert "0.2 [1源/1行]" in text


def test_empty_results_and_malformed_completed_state_do_not_invent_zero_results():
    assert summarize_results([])["groups"] == []
    text = render_report(summarize_results([]))
    assert "无可汇总成功状态" in text
    row = state(1)
    del row["summary"]
    summary = summarize_results([task("a", 0, [row])])
    assert not summary["groups"]
    assert summary["issues"][0]["status"] == "completed_but_unaggregated"


def test_duplicate_task_or_checkpoint_cannot_change_weighting():
    item = task("a", 0, [state(1)])
    with pytest.raises(ValueError, match="Duplicate source/seed tasks"):
        summarize_results([item, deepcopy(item)])
    item["rows"].append(state(2))
    with pytest.raises(ValueError, match="checkpoints"):
        summarize_results([item])


def test_conflicting_independent_units_are_not_silently_counted_twice():
    with pytest.raises(ValueError, match="Independent unit changes"):
        summarize_results([task("a", 0, [state(1)], unit="a"), task("a", 1, [state(1)], unit="b")])


def test_write_report_preserves_raw_results_and_replaces_report_atomically(tmp_path, monkeypatch):
    import collectbench.action_value_report as module
    results = [task("a", 0, [state(1)])]
    original = deepcopy(results)
    summary = write_report(results, tmp_path)
    report = tmp_path / "REPORT.md"
    before = report.read_bytes()
    assert report.read_text(encoding="utf-8") == render_report(summary)
    assert json.loads((tmp_path / "summary.json").read_text(encoding="utf-8")) == summary
    assert results == original
    assert not list(tmp_path.glob("*.tmp"))

    def failed_replace(*args):
        raise OSError("simulated write interruption")

    monkeypatch.setattr(module.os, "replace", failed_replace)
    with pytest.raises(OSError, match="write interruption"):
        write_report([], tmp_path)
    assert report.read_bytes() == before
    assert not list(tmp_path.glob("*.tmp"))


def test_hypothesis_metrics_are_source_weighted_and_keep_action_denominators():
    results = [
        task("a", 0, [state(1, risk_bias_mean=-2, risk_mae_mean=2, risk_underestimate_fraction=1,
            predicted_one_step_gain_rank_correlation=None, false_optimism_fraction=None,
            false_optimism_count=0, optimistic_action_count=0)]),
        task("a", 1, [state(1, risk_bias_mean=0, risk_mae_mean=0, risk_underestimate_fraction=0,
            predicted_one_step_gain_rank_correlation=-1, false_optimism_fraction=.5,
            false_optimism_count=1, optimistic_action_count=2)]),
        task("b", 0, [state(1, risk_bias_mean=3, risk_mae_mean=3, risk_underestimate_fraction=0,
            predicted_one_step_gain_rank_correlation=1, false_optimism_fraction=1,
            false_optimism_count=3, optimistic_action_count=3)]),
    ]
    summary = summarize_results(results, study={"phase": "pilot", "purpose": "diagnose before algorithm changes"})
    group, = summary["groups"]
    assert group["metrics"]["risk_bias_mean"]["mean"] == 1
    assert group["metrics"]["risk_mae_mean"]["mean"] == 2
    assert group["metrics"]["risk_underestimate_fraction"]["mean"] == .25
    assert group["metrics"]["false_optimism_fraction"] == dict(
        mean=.75, source_count=2, row_count=2, excluded_row_count=1)
    assert group["false_optimism_actions"] == dict(false_optimism_count=4,
        optimistic_action_count=5, row_count=3, excluded_row_count=0)
    text = render_report(summary)
    assert "阶段：pilot" in text and "diagnose before algorithm changes" in text
    assert "4/5" in text and "75.0% (2/2)" in text
    assert "不计算跨数据集 rho 均值" in text


def test_h3_only_uses_multistep_paired_root_choices_and_keeps_coverage():
    def eligible(delta, outcome, changed=True, **extra):
        return state(1, full_minus_myopic_horizon_rho=delta,
            full_minus_myopic_horizon_nmae=delta / 10, full_myopic_horizon_outcome=outcome,
            full_vs_myopic_choice_diff=changed, comparison_horizon_cost=20,
            comparison_horizon_steps=2, multi_step_comparison_eligible=True, **extra)

    one_step = state(1, full_minus_myopic_horizon_rho=-100,
        full_myopic_horizon_outcome=-1, comparison_horizon_steps=1, multi_step_comparison_eligible=False)
    unknown = state(1, full_minus_myopic_horizon_rho=-100, full_myopic_horizon_outcome=-1)
    malformed = state(1, full_minus_myopic_horizon_rho=-100,
        full_myopic_horizon_outcome=-1, comparison_horizon_steps=1, multi_step_comparison_eligible=True)
    results = [task("a", 0, [eligible(-3, -1)]), task("a", 1, [eligible(0, 0, False)]),
               task("b", 0, [eligible(2, 1)]), task("c", 0, [one_step]),
               task("d", 0, [unknown]), task("e", 0, [malformed])]
    summary = summarize_results(results)
    group, = summary["groups"]
    assert group["metrics"]["full_minus_myopic_horizon_rho"] == dict(
        mean=.25, source_count=2, row_count=3, excluded_row_count=3)
    assert group["metrics"]["full_vs_myopic_choice_diff"]["mean"] == .75
    assert group["metrics"]["screening_regret"]["row_count"] == 6
    assert group["h3_coverage"] == dict(eligible_source_count=2, eligible_row_count=3,
        single_step_excluded_row_count=1, unknown_or_inconsistent_excluded_row_count=2)
    assert group["full_myopic_outcomes"] == dict(full_win=1, tie=1, full_loss=1,
        row_count=3, excluded_row_count=3)
    text = render_report(summary)
    assert "1/1/1" in text and "0.25 (2/3)" in text
    assert "比较根动作选择" in text and "不能检验多步价值" in text


def test_zero_optimistic_actions_and_legacy_h3_remain_missing():
    summary = summarize_results([task("a", 0, [state(1,
        false_optimism_count=0, optimistic_action_count=0, false_optimism_fraction=None)])])
    group, = summary["groups"]
    assert group["metrics"]["false_optimism_fraction"]["mean"] is None
    assert group["metrics"]["full_minus_myopic_horizon_rho"]["mean"] is None
    assert group["false_optimism_actions"]["optimistic_action_count"] == 0
    assert group["h3_coverage"]["unknown_or_inconsistent_excluded_row_count"] == 1
    text = render_report(summary)
    assert "— (0/0)" in text and "0/0 | 1/0" in text


def test_datasets_stay_separate_and_study_metadata_is_not_mutated():
    study = {"phase": "pilot", "hypotheses": ["H1", "H2", "H3"]}
    a, b = task("a", 0, [state(1)]), task("b", 0, [state(1000)])
    b["dataset"] = "metro"
    summary = summarize_results([a, b], study=study)
    assert [group["metrics"]["screening_regret"]["mean"] for group in summary["groups"]] == [1000, 1]
    assert "metrics" not in summary
    summary["study"]["hypotheses"].append("new")
    assert study["hypotheses"] == ["H1", "H2", "H3"]


def report_inputs(tmp_path, results=None, *, result_schema=INPUT_SCHEMA, manifest_schema=INPUT_SCHEMA, split="val"):
    result_path, manifest_path = tmp_path / "results.json", tmp_path / "manifest.json"
    bundle = dict(schema=result_schema, results=results if results is not None else [task("a", 0, [state(1)])])
    manifest = dict(schema=manifest_schema, tasks=[dict(dataset="room", sample_id="a", master_seed=0, split=split)],
                    study=dict(phase="pilot", purpose="identify acquisition failure"))
    result_path.write_text(json.dumps(bundle), encoding="utf-8")
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    return result_path, manifest_path


def test_regeneration_cli_reads_saved_evidence_without_modifying_it(tmp_path, capsys):
    result_path, manifest_path = report_inputs(tmp_path)
    before = result_path.read_bytes(), manifest_path.read_bytes()
    assert main(["--results", str(result_path), "--manifest", str(manifest_path)]) == 0
    assert "1 tasks, 1 included states" in capsys.readouterr().out
    assert (result_path.read_bytes(), manifest_path.read_bytes()) == before
    summary = json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))
    assert summary["study"]["phase"] == "pilot"
    assert summary["evidence_binding"]["status"] == "legacy_unbound"
    assert summary["groups"][0]["metrics"]["risk_mae_mean"]["mean"] is None
    assert (tmp_path / "REPORT.md").read_text(encoding="utf-8") == render_report(summary)


@pytest.mark.parametrize("kwargs,message", [
    ({"result_schema": "other"}, "Results must use"),
    ({"manifest_schema": "other"}, "Manifest must use"),
    ({"split": "test"}, "held-out development"),
    ({"results": [task("different", 0, [state(1)])]}, "absent from"),
    ({"results": [dict(task("a", 0, []), rows="bad")]}, "list of state objects"),
])
def test_regeneration_rejects_wrong_evidence_schema_and_manifest(tmp_path, kwargs, message):
    result_path, manifest_path = report_inputs(tmp_path, **kwargs)
    with pytest.raises(ValueError, match=message):
        regenerate_report(result_path, manifest_path)
    assert not (tmp_path / "REPORT.md").exists()


def test_regeneration_allows_empty_interrupted_results_without_inventing_metrics(tmp_path):
    result_path, manifest_path = report_inputs(tmp_path, results=[])
    summary = regenerate_report(result_path, manifest_path, tmp_path / "derived")
    assert summary["task_count"] == 0 and not summary["groups"]
    assert summary["expected_task_count"] == 1 and summary["pending_not_run_task_count"] == 1
    assert summary["all_tasks_recorded"] is False
    assert "无可汇总成功状态" in (tmp_path / "derived" / "REPORT.md").read_text(encoding="utf-8")


def test_regeneration_verifies_manifest_binding_and_rejects_changed_metadata(tmp_path):
    result_path, manifest_path = report_inputs(tmp_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    bundle = json.loads(result_path.read_text(encoding="utf-8"))
    bundle.update(manifest_hash=digest(manifest), study=manifest["study"], study_hash=None)
    result_path.write_text(json.dumps(bundle), encoding="utf-8")
    summary = regenerate_report(result_path, manifest_path)
    assert summary["evidence_binding"]["status"] == "manifest_hash_verified"
    assert summary["all_tasks_recorded"] is True
    assert summary["completed_task_count"] == 1 and summary["pending_not_run_task_count"] == 0
    manifest["study"]["purpose"] = "changed after run"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="manifest_hash differs"):
        regenerate_report(result_path, manifest_path)


@pytest.mark.parametrize("field,value", [("study", {"phase": "different"}), ("study_hash", "wrong")])
def test_regeneration_rejects_changed_study_even_in_legacy_bundle(tmp_path, field, value):
    result_path, manifest_path = report_inputs(tmp_path)
    bundle = json.loads(result_path.read_text(encoding="utf-8"))
    bundle[field] = value
    result_path.write_text(json.dumps(bundle), encoding="utf-8")
    with pytest.raises(ValueError, match=f"Results {field} differs"):
        regenerate_report(result_path, manifest_path)


def test_regeneration_validates_sealed_study_before_reporting(tmp_path):
    result_path, manifest_path = report_inputs(tmp_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["study"]["schema"] = "jar-action-value-study-v1"
    manifest["study_hash"] = "invalid hash"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="hash"):
        regenerate_report(result_path, manifest_path)
    assert not (tmp_path / "REPORT.md").exists()


def test_partial_panel_counts_do_not_claim_completeness_and_keep_failures():
    summary = summarize_results([task("a", 0, [state(1)]), task("b", 0, [], status="failed")],
                                study={"phase": "pilot", "expected_task_count": 28})
    assert summary["expected_task_count"] == 28 and summary["task_count"] == 2
    assert summary["completed_task_count"] == 1 and summary["pending_not_run_task_count"] == 26
    assert summary["all_tasks_recorded"] is False
    assert "尚未运行或未记录：26" in render_report(summary)
    with pytest.raises(ValueError, match="cover all recorded"):
        summarize_results([task("a", 0, [state(1)])], study={"expected_task_count": 0})
