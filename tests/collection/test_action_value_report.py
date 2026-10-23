from copy import deepcopy

import pytest

from collectbench.action_value_report import render_report, summarize_results, write_report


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
    assert results == original
    assert not list(tmp_path.glob("*.tmp"))

    def failed_replace(*args):
        raise OSError("simulated write interruption")

    monkeypatch.setattr(module.os, "replace", failed_replace)
    with pytest.raises(OSError, match="write interruption"):
        write_report([], tmp_path)
    assert report.read_bytes() == before
    assert not list(tmp_path.glob("*.tmp"))
