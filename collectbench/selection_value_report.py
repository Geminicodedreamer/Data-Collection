"""Balanced, source-weighted reports for frozen-decoder selection diagnostics.

The primary panel includes a source record at a budget only when every planned
selection seed and every registered arm completed. Neither missing outcomes nor
failed runs are filled with zero. This module does not choose a winning method.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import csv
import io
import json
import math
from numbers import Real
import os
from pathlib import Path
import tempfile

from .selection_value_diagnostics import (
    SCHEMA as INPUT_SCHEMA, CANDIDATE_PROTOCOL, arm_config, checked_settings,
)
from .utils import atomic_json, digest, file_hash, read_json


METRICS = (
    "fixed_nmae", "remaining_nmae", "rho", "max_group_loss", "initial_nmae",
    "cumulative_direct_removal", "cumulative_remaining_change", "cost_total",
    "purchased_entry_fraction", "unit_purchased_fraction", "column_coverage_range",
    "spatial_bin_hhi",
)
ERROR_METRICS = ("fixed_nmae", "remaining_nmae", "rho", "max_group_loss")
PAIR_IDENTITIES = ("checkpoint_hash", "task_hash", "initial_mask_hash", "initial_prediction_hash")
TIE_ATOL, TIE_RTOL = 1e-10, 1e-8


def _number(value):
    return isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(float(value))


def _mean(values):
    return math.fsum(values) / len(values) if values else None


def _task_key(task):
    return task["dataset"], task["sample_id"], task.get("master_seed", 0)


def _validate_row(row):
    """Reject mislabeled objectives or internally inconsistent completed rows."""
    _, _, expected = arm_config(row["selector"], {})
    for name, value in expected.items():
        if name not in row or row[name] != value:
            raise ValueError(f"Incorrect {name} metadata for {row['selector']}")
    if row.get("candidate_protocol") != CANDIDATE_PROTOCOL or row.get("evaluation") != "offline_only":
        raise ValueError("Wrong candidate protocol or evaluation metadata")
    for name in METRICS:
        if not _number(row.get(name)):
            raise ValueError("Nonfinite or absent completed-row metric: " + name)
    for name in PAIR_IDENTITIES:
        if not isinstance(row.get(name), str) or not row[name]:
            raise ValueError("Missing pairing identity: " + name)
    groups = row.get("group_losses")
    if not isinstance(groups, dict) or not groups or not all(_number(v) for v in groups.values()):
        raise ValueError("Completed row requires finite group losses")
    if not math.isclose(max(groups.values()), row["max_group_loss"], rel_tol=1e-9, abs_tol=1e-10):
        raise ValueError("Raw worst-group loss differs from group losses")
    change = row["initial_nmae"] - row["fixed_nmae"]
    parts = row["cumulative_direct_removal"] + row["cumulative_remaining_change"]
    if not math.isclose(change, parts, rel_tol=1e-8, abs_tol=1e-10):
        raise ValueError("NMAE decomposition does not telescope")
    if row["cumulative_direct_removal"] < -1e-10:
        raise ValueError("Direct paid error removal cannot be negative")


def summarize_results(results, manifest, *, evidence_binding=None):
    """Summarize the complete source/seed/arm panel independently at each budget."""
    if manifest.get("schema") != INPUT_SCHEMA or not manifest.get("tasks"):
        raise ValueError("A registered selection-value manifest is required")
    settings = checked_settings(manifest.get("selection_value", {}))
    arms, budgets = settings["arms"], settings["budget_fractions"]
    expected = {}
    planned_sources = defaultdict(set)
    for spec in manifest["tasks"]:
        key = _task_key(spec)
        if key in expected:
            raise ValueError("Duplicate task in manifest")
        split = spec.get("split", spec.get("config", {}).get("split"))
        if split not in ("val", "train_nested"):
            raise ValueError("Report requires held-out development tasks, not test")
        expected[key] = spec
        planned_sources[key[:2]].add(key[2])
    tasks, rows, task_status, row_status = {}, {}, Counter(), Counter()
    issues = []
    for result in results:
        key = _task_key(result)
        if key not in expected:
            raise ValueError("Result task is outside the registered manifest")
        if key in tasks:
            raise ValueError("Duplicate result task would reweight the report")
        tasks[key] = result
        task_status[str(result.get("status", "unspecified"))] += 1
        for row in result.get("rows", []):
            arm, budget = row.get("selector"), row.get("budget_fraction")
            if arm not in arms or budget not in budgets:
                raise ValueError("Result arm or budget is outside the manifest")
            row_key = (*key, float(budget), arm)
            if row_key in rows:
                raise ValueError("Duplicate result arm-budget row")
            rows[row_key] = row
            status = str(row.get("status", "unspecified"))
            row_status[status] += 1
            if status == "completed":
                _validate_row(row)
                registered_hash = expected[key].get("jar_checkpoint_hash")
                if registered_hash is not None and row["checkpoint_hash"] != registered_hash:
                    raise ValueError("Checkpoint differs from registered manifest")
            else:
                issues.append(dict(dataset=key[0], sample_id=key[1], selection_seed=key[2],
                    budget_fraction=budget, selector=arm, status=status, reason=row.get("error", "Unspecified")))
    for key in expected:
        for budget in budgets:
            complete = [rows[(*key, budget, arm)] for arm in arms
                        if (*key, budget, arm) in rows and rows[(*key, budget, arm)].get("status") == "completed"]
            # Validate the available outcomes even when another arm failed.
            for name in PAIR_IDENTITIES:
                if len({r[name] for r in complete}) > 1:
                    raise ValueError("Unpaired comparison: " + name)
            for name in ("cost_total", "initial_nmae"):
                if complete and not all(math.isclose(r[name], complete[0][name], rel_tol=0, abs_tol=1e-9)
                                        for r in complete):
                    raise ValueError("Unpaired comparison: " + name)
            for arm in arms:
                if (*key, budget, arm) not in rows:
                    issues.append(dict(dataset=key[0], sample_id=key[1], selection_seed=key[2],
                        budget_fraction=budget, selector=arm, status="missing", reason="Registered outcome not recorded"))
    source_rows, excluded = [], []
    for (dataset, sample), seeds in sorted(planned_sources.items()):
        identities = {json.dumps(tasks[(dataset, sample, seed)].get("independent_unit"), sort_keys=True)
                      for seed in seeds if (dataset, sample, seed) in tasks
                      and tasks[(dataset, sample, seed)].get("independent_unit") not in (None, "")}
        if len(identities) > 1:
            raise ValueError("Independent source unit changes between selection seeds")
        independent = json.loads(next(iter(identities))) if identities else None
        checkpoint_hashes = {row["checkpoint_hash"] for (ds, sid, _, _, _), row in rows.items()
                             if ds == dataset and sid == sample and row.get("status") == "completed"}
        if len(checkpoint_hashes) > 1:
            raise ValueError("Selection seeds must use the same frozen checkpoint")
        for budget in budgets:
            keys = [(dataset, sample, seed, budget, arm) for seed in sorted(seeds) for arm in arms]
            bad = [key for key in keys if key not in rows or rows[key].get("status") != "completed"]
            if bad:
                excluded.append(dict(dataset=dataset, sample_id=sample, budget_fraction=budget,
                    planned_selection_seeds=sorted(seeds), incomplete_arm_seed_count=len(bad),
                    expected_arm_seed_count=len(keys)))
                continue
            for arm in arms:
                repeats = [rows[(dataset, sample, seed, budget, arm)] for seed in sorted(seeds)]
                group_names = set(repeats[0].get("group_observed_fractions", {}))
                group_rates = {name: _mean([r["group_observed_fractions"][name] for r in repeats])
                               for name in group_names
                               if all(_number(r.get("group_observed_fractions", {}).get(name)) for r in repeats)}
                source_rows.append(dict(dataset=dataset, sample_id=sample, independent_unit=independent,
                    budget_fraction=budget, selector=arm, selection_seed_count=len(seeds),
                    selection_seeds=sorted(seeds), checkpoint_hash=repeats[0]["checkpoint_hash"],
                    objective=repeats[0]["objective"], root_risk_mode=repeats[0]["root_risk_mode"],
                    group_observed_fractions=group_rates,
                    **{name: _mean([r[name] for r in repeats]) for name in METRICS}))
    grouped = defaultdict(list)
    for row in source_rows:
        grouped[(row["dataset"], row["budget_fraction"], row["selector"])].append(row)
    groups, pairs = [], []
    datasets = sorted({key[0] for key in expected})
    for dataset in datasets:
        planned = len([key for key in planned_sources if key[0] == dataset])
        for budget in budgets:
            for arm in arms:
                selected = grouped[(dataset, budget, arm)]
                units = {json.dumps(r["independent_unit"], sort_keys=True) for r in selected
                         if r["independent_unit"] not in (None, "")}
                groups.append(dict(dataset=dataset, budget_fraction=budget, selector=arm,
                    objective=arm_config(arm, {})[2]["objective"], planned_source_records=planned,
                    complete_source_records=len(selected), excluded_source_records=planned - len(selected),
                    independent_units=len(units), sources_missing_independent_unit=sum(r["independent_unit"] is None for r in selected),
                    complete_seed_rows=sum(r["selection_seed_count"] for r in selected),
                    metrics={name: _mean([r[name] for r in selected]) for name in METRICS}))
                if arm == "random":
                    continue
                reference = {r["sample_id"]: r for r in grouped[(dataset, budget, "random")]}
                for name in METRICS:
                    differences, outcomes = [], Counter()
                    for row in selected:
                        left, right = row[name], reference[row["sample_id"]][name]
                        differences.append(left - right)
                        tolerance = TIE_ATOL + TIE_RTOL * max(abs(left), abs(right))
                        outcome = "tie" if abs(left - right) <= tolerance else "lower" if left < right else "higher"
                        outcomes[outcome] += 1
                    pairs.append(dict(dataset=dataset, budget_fraction=budget, selector=arm, reference="random",
                        metric=name, source_count=len(selected), mean_difference=_mean(differences),
                        lower_count=outcomes["lower"], tie_count=outcomes["tie"], higher_count=outcomes["higher"],
                        win_count=outcomes["lower"] if name in ERROR_METRICS else None,
                        loss_count=outcomes["higher"] if name in ERROR_METRICS else None))
    return dict(schema="selection-value-report-v1", study=deepcopy(manifest.get("study", {})),
        manifest_hash=digest(manifest), evidence_binding=deepcopy(evidence_binding or {"status": "rows_only"}),
        selection_value=deepcopy(settings), expected_task_count=len(expected), recorded_task_count=len(tasks),
        missing_task_count=len(expected) - len(tasks), task_status=dict(sorted(task_status.items())),
        expected_row_count=len(expected) * len(budgets) * len(arms), recorded_row_count=len(rows),
        missing_row_count=len(expected) * len(budgets) * len(arms) - len(rows), row_status=dict(sorted(row_status.items())),
        aggregation="All registered arms and selection seeds must complete for a source at a budget; average seeds within source, then equal-weight sources within each dataset.",
        interpretation="Descriptive development diagnostics with frozen checkpoints, not independent training repetitions or held-out test claims.",
        tie_tolerance=dict(atol=TIE_ATOL, rtol=TIE_RTOL), source_rows=source_rows, groups=groups,
        paired_vs_random=pairs, excluded_sources=excluded, issues=issues)


def _fmt(value):
    return "—" if value is None else f"{value:.6g}"


def _safe(value):
    return str(value).replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def render_report(summary):
    lines = ["# JAR 选点价值：控制变量诊断", "",
        "本报告检验选点是否有效，不预设 JAR 优于 Random。所有指标来自未参与决策的离线真值；"
        "未运行、失败和不完整配对不填补为零。", "",
        f"记录任务 {summary['recorded_task_count']}/{summary['expected_task_count']}；"
        f"记录轨迹 {summary['recorded_row_count']}/{summary['expected_row_count']}；"
        f"缺失轨迹 {summary['missing_row_count']}；状态计数 `{json.dumps(summary['row_status'], sort_keys=True)}`。",
        f"证据核验状态：`{_safe(summary['evidence_binding'].get('status', 'unknown'))}`。", "",
        "## 比较条件", "",
        "同一个源记录、选择种子和预算下，所有策略使用同一冻结解码器、初始观测、初始重建、任务和最终实付费用。"
        "一个源记录在某预算下只有所有预注册种子、所有策略均完成才进入主表。"
        "先在源记录内平均选择种子，再在数据集内等权平均源记录。源记录可能共享同一独立对象；"
        "选择种子不是独立训练种子。这里只报告描述统计，不计算置信区间、不作显著性判断、不计算跨数据集 rho 均值。", "",
        "预算分别从相同初始状态运行；不同预算的轨迹不要求嵌套。预测世界按当前已购值重新条件化；"
        "这轮关闭候选兼容性拒绝与在线质量停止，与旧版端到端试验的运行协议不同。", "",
        "| 策略 | 优化量 | 根风险估计 |", "|---|---|---|"]
    for arm in summary["selection_value"]["arms"]:
        metadata = arm_config(arm, {})[2]
        lines.append(f"| {arm} | {metadata['objective'] or metadata['selection_rule']} | {metadata['root_risk_mode'] or '—'} |")
    lines += ["", "global_ratio 是全局损失除以全局阈值；global_nmae 使用原始全局归一化绝对误差。"
        "同一任务的固定预算排序可能相同，但数值尺度与多步规划中的费用项不同，不能混称为同一干预。", "",
        "## 完整配对的精度与组风险", "",
        "NMAE、未购部分 NMAE、rho 和原始最差组损失越低越好。rho 使用原有组阈值；"
        "极小阈值会放大 rho，不能把 rho 下降自动解释为最差组的原始误差下降。", "",
        "| 数据集 | 预算 | 策略 | 源记录 完成/计划 | 独立对象 | 种子行 | NMAE | 未购 NMAE | rho | 原始最差组损失 | 实付费用 |",
        "|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for group in summary["groups"]:
        m = group["metrics"]
        unit = str(group["independent_units"])
        if group["sources_missing_independent_unit"]:
            unit += "+未知" + str(group["sources_missing_independent_unit"])
        cells = [group["dataset"], f"{group['budget_fraction']:.0%}", group["selector"],
            f"{group['complete_source_records']}/{group['planned_source_records']}", unit, str(group["complete_seed_rows"])]
        lines.append("| " + " | ".join(cells + [_fmt(m[name]) for name in ERROR_METRICS + ("cost_total",)]) + " |")
    lines += ["", "## 相对 Random 的配对差值", "",
        "差值 = 策略 − Random；负误差差值表示策略更好。胜/平/负按源记录内选择种子平均后判断，"
        "不是按单个选择种子计票。数值平局容差为 1e-10 + 1e-8 × 两个值绝对值的较大者。", "",
        "| 数据集 | 预算 | 策略 | 指标 | 配对源数 | 平均差值 | 胜/平/负 |",
        "|---|---:|---|---|---:|---:|---:|"]
    for pair in summary["paired_vs_random"]:
        if pair["metric"] not in ERROR_METRICS:
            continue
        lines.append("| " + " | ".join([pair["dataset"], f"{pair['budget_fraction']:.0%}", pair["selector"],
            pair["metric"], str(pair["source_count"]), _fmt(pair["mean_difference"]),
            f"{pair['win_count']}/{pair['tie_count']}/{pair['loss_count']}"]) + " |")
    lines += ["", "## 购买本身与重建更新的贡献", "",
        "逐次购买的精确分解：初始 NMAE − 最终 NMAE = 新购位置的旧误差移除量 + 仍未购位置的误差改善量。"
        "两项使用同一个全表分母，并沿轨迹求和。前者是实测值回填直接消除的误差，后者可为负，"
        "表示重建更新损害了尚未购买部分。它们描述当前解码器下的实际轨迹；不能单独证明过拟合或因果机制。", "",
        "| 数据集 | 预算 | 策略 | 初始 NMAE | 直接消除 | 未购部分改善 | 总改善 | 直接消除差值 vs Random | 未购改善差值 vs Random |",
        "|---|---:|---|---:|---:|---:|---:|---:|---:|"]
    differences = {(p["dataset"], p["budget_fraction"], p["selector"], p["metric"]): p["mean_difference"]
                   for p in summary["paired_vs_random"]}
    for group in summary["groups"]:
        m, key = group["metrics"], (group["dataset"], group["budget_fraction"], group["selector"])
        delta = m["initial_nmae"] - m["fixed_nmae"] if m["fixed_nmae"] is not None else None
        values = [m["initial_nmae"], m["cumulative_direct_removal"], m["cumulative_remaining_change"], delta]
        values += [differences.get((*key, metric)) for metric in ("cumulative_direct_removal", "cumulative_remaining_change")]
        lines.append("| " + " | ".join([key[0], f"{key[1]:.0%}", key[2]] + [_fmt(v) for v in values]) + " |")
    lines += ["", "## 缺失模式与覆盖", "",
        "列覆盖差是各列已购比例的最大值减最小值；空间 HHI 是按归一化坐标划为 4×4 格后，"
        "各格已购单元占比的平方和（空集为零）。它们用于描述购买是否集中，没有普适的最佳值。"
        "按组覆盖比例保存在 source_means.csv/summary.json。", "",
        "| 数据集 | 预算 | 策略 | 已购条目比例 | 已购单元比例 | 列覆盖差 | 空间 HHI |",
        "|---|---:|---|---:|---:|---:|---:|"]
    for group in summary["groups"]:
        lines.append("| " + " | ".join([group["dataset"], f"{group['budget_fraction']:.0%}", group["selector"]] +
            [_fmt(group["metrics"][name]) for name in METRICS[-4:]]) + " |")
    lines += ["", "## 缺失、失败与面板排除", "",
        f"排除的源记录-预算组合：{len(summary['excluded_sources'])}。完整主表条件于这些结果可用；"
        "故障原因和原始已完成证据保留，不能据此挑选有利源记录。", "",
        "| 数据集 | 源记录 | 预算 | 不完整策略×种子 / 计划 |", "|---|---|---:|---:|"]
    for row in summary["excluded_sources"]:
        lines.append(f"| {_safe(row['dataset'])} | {_safe(row['sample_id'])} | {row['budget_fraction']:.0%} | {row['incomplete_arm_seed_count']}/{row['expected_arm_seed_count']} |")
    lines += ["", "| 数据集 | 源记录 | 种子 | 预算 | 策略 | 状态 | 原因 |", "|---|---|---:|---:|---|---|---|"]
    for row in summary["issues"]:
        lines.append("| " + " | ".join(_safe(row[name]) for name in
            ("dataset", "sample_id", "selection_seed", "budget_fraction", "selector", "status", "reason")) + " |")
    if not summary["source_rows"]:
        lines += ["", "没有完整配对的源记录，不能报告策略优劣。"]
    return "\n".join(lines) + "\n"


def _atomic_text(path, text):
    descriptor, name = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def _write_csv(path, rows, fields):
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for row in rows:
        writer.writerow({name: json.dumps(row.get(name), sort_keys=True) if isinstance(row.get(name), (dict, list))
                         else row.get(name) for name in fields})
    _atomic_text(path, output.getvalue())


def write_report(results, output, study=None, *, manifest=None, evidence_binding=None):
    if manifest is None:
        raise ValueError("A registered manifest is required to preserve planned denominators")
    if study is not None and study != manifest.get("study", {}):
        raise ValueError("Study metadata differs from registered manifest")
    summary = summarize_results(results, manifest, evidence_binding=evidence_binding)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    atomic_json(output / "summary.json", summary)
    _atomic_text(output / "REPORT.md", render_report(summary))
    _write_csv(output / "source_means.csv", summary["source_rows"], ["dataset", "sample_id", "independent_unit",
        "budget_fraction", "selector", "selection_seed_count", "selection_seeds", "checkpoint_hash", "objective",
        "root_risk_mode", "group_observed_fractions", *METRICS])
    _write_csv(output / "paired_vs_random.csv", summary["paired_vs_random"], ["dataset", "budget_fraction", "selector",
        "reference", "metric", "source_count", "mean_difference", "lower_count", "tie_count", "higher_count", "win_count", "loss_count"])
    _write_csv(output / "issues.csv", summary["issues"], ["dataset", "sample_id", "selection_seed", "budget_fraction",
        "selector", "status", "reason"])
    return summary


def regenerate_report(results_path, manifest_path, output):
    bundle, manifest = read_json(results_path), read_json(manifest_path)
    if bundle.get("schema") != INPUT_SCHEMA:
        raise ValueError("Wrong results schema")
    # Recompute evidence locally; a copied verification.json is not proof.
    from .selection_value_diagnostics import verify_output
    root = Path(results_path).parent
    if digest(manifest) != digest(read_json(root / "manifest.json")):
        raise ValueError("Requested manifest differs from the recorded result manifest")
    if Path(results_path).resolve() != (root / "results.json").resolve():
        raise ValueError("Use the canonical results.json alongside the recorded evidence")
    verification = verify_output(root)
    binding = dict(status=verification["status"], verification=verification,
        results_sha256=file_hash(results_path), manifest_sha256=file_hash(manifest_path))
    summary = write_report(bundle["results"], output, manifest=manifest, evidence_binding=binding)
    if manifest.get("matched_state_probes", {}).get("enabled", False):
        from .selection_value_probes import verify_probes, SCHEMA as PROBE_SCHEMA
        probes = read_json(root / "matched_state_probes/results.json")
        if probes.get("schema") != PROBE_SCHEMA:
            raise ValueError("Wrong matched-state probe schema")
        probe_verification = verify_probes(root)
        write_probe_report(probes["results"], output, manifest,
                           evidence_binding=probe_verification)
    return summary


PROBE_METRICS = ("fixed_nmae", "rho", "max_group_loss", "direct_removal", "remaining_change", "nmae_improvement")


def summarize_probes(results, manifest, *, evidence_binding=None):
    """Keep each state-origin stratum separate; average seeds within each source."""
    from .selection_value_probes import checked_probe_settings
    trajectory = checked_settings(manifest.get("selection_value", {}))
    settings = checked_probe_settings(manifest.get("matched_state_probes", {}), trajectory)
    if not settings["enabled"]:
        raise ValueError("Matched-state probes are not registered")
    arms = [arm for arm in trajectory["arms"] if arm != "random"]
    random_labels = [f"random_{i}" for i in range(settings["random_probes"])]
    expected_labels = set(arms + random_labels)
    planned = defaultdict(set)
    for spec in manifest["tasks"]:
        planned[_task_key(spec)[:2]].add(_task_key(spec)[2])
    expected_keys = {_task_key(spec) for spec in manifest["tasks"]}
    seen, unique_states, issues, indexed = set(), set(), [], {}
    for result in results:
        key = _task_key(result)
        if key in seen or key not in expected_keys:
            raise ValueError("Duplicated or unregistered matched-state task")
        seen.add(key)
        if result.get("status") == "failed" or not result.get("states"):
            issues.append(dict(dataset=key[0], sample_id=key[1], selection_seed=key[2],
                status="failed_probe_task" if result.get("status") == "failed" else "empty_probe_task",
                reason=result.get("error", "Probe task has no complete matched-state panel")))
        for missing in result.get("missing_sources", []):
            issues.append(dict(dataset=key[0], sample_id=key[1], selection_seed=key[2],
                               status="missing_source_trajectory", reason=missing))
        for state in result.get("states", []):
            unique = (*key, state["state_id"])
            if unique in unique_states:
                raise ValueError("Duplicate physical matched state")
            unique_states.add(unique)
            actions = state.get("actions", [])
            if len({a["selector"] for a in actions}) != len(actions):
                raise ValueError("Duplicate matched-state action selector")
            action_map = {a["selector"]: a for a in actions}
            if set(action_map) - expected_labels:
                raise ValueError("Unregistered matched-state action")
            complete = (set(action_map) == expected_labels and
                        all(a.get("status") == "completed" for a in actions))
            if not complete:
                issues.append(dict(dataset=key[0], sample_id=key[1], selection_seed=key[2],
                    state_id=state["state_id"], status="incomplete_action_panel", reason=state.get("error", "Missing or failed matched action")))
                continue
            before = state["before"]
            values = {}
            for label, action in action_map.items():
                arm = "random" if label in random_labels else label
                for name, value in arm_config(arm, {})[2].items():
                    if name not in action or action[name] != value:
                        raise ValueError("Incorrect matched-state action metadata: " + name)
                if action.get("arm") != arm or action.get("evaluation") != "offline_real_return_only":
                    raise ValueError("Incorrect matched-state arm or evaluator boundary")
                metrics = action["metrics"]
                values[label] = {"fixed_nmae": metrics["fixed_nmae"], "rho": metrics["rho"],
                    "max_group_loss": max(metrics["group_losses"].values()),
                    **{name: action[name] for name in PROBE_METRICS[3:]}}
                if not all(_number(value) for value in values[label].values()):
                    raise ValueError("Nonfinite matched-state metric")
                delta = before["fixed_nmae"] - metrics["fixed_nmae"]
                if not math.isclose(delta, action["nmae_improvement"], rel_tol=1e-8, abs_tol=1e-10):
                    raise ValueError("Matched-state gain does not match before/after error")
                if not math.isclose(delta, action["direct_removal"] + action["remaining_change"], rel_tol=1e-8, abs_tol=1e-10):
                    raise ValueError("Matched-state decomposition does not telescope")
            if not all(_number(a.get("cost")) and math.isclose(a["cost"], actions[0]["cost"], rel_tol=0, abs_tol=1e-9)
                       for a in actions):
                raise ValueError("Unpaired matched-state root cost")
            random_mean = {name: _mean([values[label][name] for label in random_labels]) for name in PROBE_METRICS}
            memberships = set()
            for member in state["memberships"]:
                fraction = member["requested_fraction"]
                if member["selector"] not in settings["state_selectors"] or fraction not in settings["state_fractions"]:
                    raise ValueError("Unregistered matched-state origin or fraction")
                # An empty paid state shared by origins is one condition.
                origin = "common_initial" if fraction == 0 and state.get("actual_fraction") == 0 else member["selector"]
                memberships.add((origin, fraction))
            for origin, fraction in memberships:
                slot = (*key, origin, fraction)
                if slot in indexed:
                    raise ValueError("More than one physical state for a source/seed/condition")
                indexed[slot] = dict(independent_unit=result.get("independent_unit"), state_id=state["state_id"],
                    actual_fraction=state["actual_fraction"], root_cost=actions[0]["cost"], random_mean=random_mean,
                    arms={arm: values[arm] for arm in arms})
    # Conditions are declared, including the common empty-state stratum.
    conditions = [(origin, fraction) for fraction in settings["state_fractions"]
                  for origin in (["common_initial"] if fraction == 0 else settings["state_selectors"])]
    source_rows, excluded = [], []
    for (dataset, sample), seeds in sorted(planned.items()):
        for origin, fraction in conditions:
            selected = [indexed.get((dataset, sample, seed, origin, fraction)) for seed in sorted(seeds)]
            if any(item is None for item in selected):
                excluded.append(dict(dataset=dataset, sample_id=sample, state_origin=origin, requested_fraction=fraction,
                    missing_seed_states=sum(item is None for item in selected), planned_seed_states=len(seeds)))
                continue
            for arm in arms:
                source_rows.append(dict(dataset=dataset, sample_id=sample, state_origin=origin, requested_fraction=fraction,
                    selector=arm, selection_seed_count=len(seeds), independent_unit=selected[0]["independent_unit"],
                    actual_fraction_min=min(s["actual_fraction"] for s in selected),
                    actual_fraction_max=max(s["actual_fraction"] for s in selected),
                    root_cost=_mean([s["root_cost"] for s in selected]),
                    **{name: _mean([s["arms"][arm][name] for s in selected]) for name in PROBE_METRICS},
                    **{"random_" + name: _mean([s["random_mean"][name] for s in selected]) for name in PROBE_METRICS},
                    **{"delta_" + name: _mean([s["arms"][arm][name] - s["random_mean"][name] for s in selected]) for name in PROBE_METRICS}))
    groups = []
    for dataset in sorted({key[0] for key in planned}):
        for origin, fraction in conditions:
            for arm in arms:
                items = [r for r in source_rows if (r["dataset"], r["state_origin"], r["requested_fraction"], r["selector"])
                         == (dataset, origin, fraction, arm)]
                stats = {}
                for name in PROBE_METRICS:
                    outcomes = Counter()
                    for item in items:
                        left, right = item[name], item["random_" + name]
                        tolerance = TIE_ATOL + TIE_RTOL * max(abs(left), abs(right))
                        outcomes["tie" if abs(left - right) <= tolerance else "lower" if left < right else "higher"] += 1
                    stats[name] = dict(mean=_mean([r[name] for r in items]),
                        random_mean=_mean([r["random_" + name] for r in items]),
                        mean_difference=_mean([r["delta_" + name] for r in items]),
                        lower_count=outcomes["lower"], tie_count=outcomes["tie"], higher_count=outcomes["higher"])
                groups.append(dict(dataset=dataset, state_origin=origin, requested_fraction=fraction, selector=arm,
                    source_count=len(items), planned_source_count=sum(ds == dataset for ds, _ in planned), metrics=stats))
    return dict(schema="selection-value-probe-report-v1", evidence_binding=deepcopy(evidence_binding or {"status": "rows_only"}),
        manifest_hash=digest(manifest), settings=settings, recorded_task_count=len(seen),
        expected_task_count=len(expected_keys), missing_task_count=len(expected_keys - seen),
        failed_task_count=sum(result.get("status") == "failed" for result in results),
        unique_physical_states=len(unique_states), complete_condition_seed_states=len(indexed),
        source_rows=source_rows, groups=groups, excluded_sources=excluded, issues=issues)


def write_probe_report(results, output, manifest, *, evidence_binding=None):
    summary = summarize_probes(results, manifest, evidence_binding=evidence_binding)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    atomic_json(output / "matched_state_summary.json", summary)
    fields = ["dataset", "sample_id", "state_origin", "requested_fraction", "selector", "selection_seed_count",
              "independent_unit", "actual_fraction_min", "actual_fraction_max", "root_cost"]
    fields += list(PROBE_METRICS) + ["random_" + n for n in PROBE_METRICS] + ["delta_" + n for n in PROBE_METRICS]
    _write_csv(output / "matched_state_source_means.csv", summary["source_rows"], fields)
    lines = ["# 相同已购状态下的选点价值", "",
        "从 Random/JAR 轨迹冻结同一已购状态，先封存全部选点，再用离线真实返回值重放各个等价费用的根动作。"
        "所有策略共用当前已购值、模型、剩余预算和候选随机数流；重放结果不反馈给选点。", "",
        f"记录任务 {summary['recorded_task_count']}/{summary['expected_task_count']}；"
        f"失败任务 {summary['failed_task_count']}；"
        f"唯一物理状态 {summary['unique_physical_states']}；缺失任务 {summary['missing_task_count']}；"
        f"核验状态 `{summary['evidence_binding'].get('status', 'unknown')}`。", "",
        "每个状态先平均预注册的随机动作，再在源记录内平均选择种子；源记录等权汇总。"
        "所有动作及种子均完整的源记录才进入对应状态来源/比例条件。共用的空初始状态只展示一次；"
        "不同条件分别展示，不将重复状态合并计算独立样本数。随机动作可能重合，这是有限随机对照，不是真实最优动作。", "",
        "差值 = 策略 − 随机均值。NMAE、rho、原始最差组损失差值越低越好；直接消除、未购改善和总改善差值越高越好。"
        "前者可以说明当前状态下选点是否更值得购买；它不能替代完整闭环策略的最终质量比较。", "",
        "| 数据集 | 状态来源 | 请求比例 | 策略 | 完整/计划源数 | ΔNMAE | Δrho | Δ原始最差组 | Δ直接消除 | Δ未购改善 | NMAE 胜/平/负 |",
        "|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|"]
    for group in summary["groups"]:
        metrics = group["metrics"]
        values = [_fmt(metrics[name]["mean_difference"]) for name in PROBE_METRICS[:5]]
        wins = metrics["fixed_nmae"]
        values += [f"{wins['lower_count']}/{wins['tie_count']}/{wins['higher_count']}"]
        lines.append("| " + " | ".join([group["dataset"], group["state_origin"], f"{group['requested_fraction']:.0%}",
            group["selector"], f"{group['source_count']}/{group['planned_source_count']}"] + values) + " |")
    lines += ["", f"排除源记录-条件组合 {len(summary['excluded_sources'])}；记录问题 {len(summary['issues'])}。"
        "完整排除原因保存在 matched_state_summary.json。描述统计不提供显著性或泛化保证。", ""]
    if summary["issues"]:
        lines += ["| 数据集 | 源记录 | 选择种子 | 状态 | 原因 |", "|---|---|---:|---|---|"]
        for issue in summary["issues"]:
            lines.append("| " + " | ".join(_safe(issue.get(key, "")) for key in
                ("dataset", "sample_id", "selection_seed", "status", "reason")) + " |")
    _atomic_text(output / "MATCHED_STATE_REPORT.md", "\n".join(lines))
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    summary = regenerate_report(args.results, args.manifest, args.output)
    print(f"Report: {args.output / 'REPORT.md'}; paired source-budget panels: {len(summary['source_rows']) // len(summary['selection_value']['arms'])}")
    return int(bool(summary["issues"]) or summary["evidence_binding"].get("status") != "verified")


if __name__ == "__main__":
    raise SystemExit(main())
