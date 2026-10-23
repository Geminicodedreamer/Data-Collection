"""Source-weighted Chinese report for conditional development action diagnostics."""
from __future__ import annotations

from collections import Counter, defaultdict
import json
import math
from numbers import Real
import os
from pathlib import Path
import tempfile


METRICS = (
    "screening_regret", "scoring_regret", "total_regret", "shortlist_best_hit",
    "effect_sign_agreement", "effect_mae", "effect_rho_rank_correlation",
    "horizon_rank_correlation",
)


def _number(value):
    return (isinstance(value, Real) and not isinstance(value, bool)
            and math.isfinite(float(value)))


def _metric(value, name):
    if name == "shortlist_best_hit" and isinstance(value, bool):
        return float(value)
    return float(value) if _number(value) else None


def _issue(result, row, status, reason):
    return dict(dataset=result.get("dataset", "?"), sample_id=result.get("sample_id", "?"),
                master_seed=result.get("master_seed"), state_selector=row.get("state_selector", "—"),
                requested_fraction=row.get("requested_fraction"), status=status, reason=str(reason))


def summarize_results(results):
    """Average finite seed-repeat values within each source, then weight sources equally.

    Every metric retains its own finite-value denominator. Source records can
    share an independent unit; the report counts those units without pretending
    that a source average is an independent-unit average or an inferential test.
    """
    groups = defaultdict(list)
    tasks_seen, rows_seen = set(), set()
    task_status, row_status = Counter(), Counter()
    issues, duplicates = [], []
    n_rows, n_aggregated, n_empty = 0, 0, 0
    for result in results:
        task_key = (result.get("dataset"), result.get("sample_id"), result.get("master_seed", 0))
        if task_key in tasks_seen:
            raise ValueError("Duplicate source/seed tasks would reweight action diagnostics")
        tasks_seen.add(task_key)
        task_status[str(result.get("status", "unspecified"))] += 1
        rows = result.get("rows", [])
        if not rows:
            n_empty += 1
            issues.append(_issue(result, {}, result.get("status", "empty_task"),
                                 result.get("error") or "任务没有状态行；不填补任何指标"))
        for row in rows:
            n_rows += 1
            status = str(row.get("status", "unspecified"))
            row_status[status] += 1
            if row.get("duplicate_of_fraction") is not None:
                duplicates.append(_issue(result, row, "duplicate_checkpoint",
                    f"重复已购状态；首次请求比例为 {row['duplicate_of_fraction']}，本行不进入汇总"))
                continue
            if status != "completed":
                issues.append(_issue(result, row, status,
                    row.get("error") or row.get("reason") or row.get("message") or "未提供原因"))
                continue
            summary = row.get("summary")
            fraction, actual = row.get("requested_fraction"), row.get("actual_fraction")
            if (not isinstance(summary, dict) or not summary
                    or not _number(fraction) or not _number(actual)):
                issues.append(_issue(result, row, "completed_but_unaggregated",
                    "completed 行缺少有效 summary、requested_fraction 或 actual_fraction"))
                continue
            selector = row.get("state_selector")
            if not isinstance(selector, str) or not selector:
                raise ValueError("Completed action diagnostics require a state_selector")
            if any(not isinstance(name, str) or not name for name in task_key[:2]):
                raise ValueError("Completed diagnostics require dataset and sample_id")
            row_key = (*task_key, selector, float(fraction))
            if row_key in rows_seen:
                raise ValueError("Duplicate source/seed/state checkpoints would reweight diagnostics")
            rows_seen.add(row_key)
            groups[(task_key[0], selector, float(fraction))].append((result, row))
            n_aggregated += 1
    aggregated = []
    for (dataset, selector, requested), items in sorted(groups.items()):
        by_source = defaultdict(list)
        for result, row in items:
            by_source[result["sample_id"]].append((result, row))
        independent, missing_units = set(), 0
        for sample_items in by_source.values():
            units = {json.dumps(result["independent_unit"], sort_keys=True)
                     for result, _ in sample_items if result.get("independent_unit") not in (None, "")}
            if len(units) > 1:
                raise ValueError("Independent unit changes across seeds of one source")
            independent.update(units)
            missing_units += not bool(units)
        metrics = {}
        for name in METRICS:
            source_means, finite_rows = [], 0
            for sample_items in by_source.values():
                values = [_metric(row["summary"].get(name), name) for _, row in sample_items]
                values = [value for value in values if value is not None]
                finite_rows += len(values)
                if values:
                    source_means.append(sum(values) / len(values))
            metrics[name] = dict(
                mean=sum(source_means) / len(source_means) if source_means else None,
                source_count=len(source_means), row_count=finite_rows,
                excluded_row_count=len(items) - finite_rows)
        actuals = [float(row["actual_fraction"]) for _, row in items]
        aggregated.append(dict(dataset=dataset, state_selector=selector, requested_fraction=requested,
            actual_fraction_min=min(actuals), actual_fraction_max=max(actuals),
            source_count=len(by_source), independent_unit_count=len(independent),
            sources_missing_independent_unit=missing_units, seed_row_count=len(items), metrics=metrics))
    return dict(schema="collectbench-action-value-report-v1", task_count=len(tasks_seen),
        task_status=dict(sorted(task_status.items())), row_count=n_rows,
        row_status=dict(sorted(row_status.items())), empty_task_count=n_empty,
        aggregated_row_count=n_aggregated, duplicate_row_count=len(duplicates),
        groups=aggregated, issues=issues, duplicates=duplicates)


def _escape(value):
    return str(value).replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def _fmt(value):
    if value is None:
        return "—"
    return f"{value:.4g}"


def _cell(group, name, *, percent=False, counts=False):
    stat = group["metrics"][name]
    value = stat["mean"]
    text = "—" if value is None else f"{value:.1%}" if percent else _fmt(value)
    if counts:
        text += f" ({stat['source_count']}/{stat['row_count']})"
    elif stat["excluded_row_count"]:
        text += f" [{stat['source_count']}源/{stat['row_count']}行]"
    return text


def render_report(summary):
    """Render the exact counts and conditional metrics without a win/loss claim."""
    status = lambda mapping: "，".join(f"{_escape(key)}={value}" for key, value in mapping.items()) or "无"
    lines = [
        "# 开发集动作价值诊断",
        "",
        "本报告用于定位候选筛选、动作评分和效果预测的问题，不证明算法性能提高、全局最优或采集成本下降。"
        "只汇总成功且非重复的诊断状态；失败、跳过、终止及空任务保持可见，不填补指标。",
        "",
        f"任务：{summary['task_count']}（{status(summary['task_status'])}）；"
        f"状态行：{summary['row_count']}（{status(summary['row_status'])}）。",
        f"进入汇总：{summary['aggregated_row_count']} 行；重复检查点排除：{summary['duplicate_row_count']} 行；"
        f"无状态行任务：{summary['empty_task_count']}。",
        "",
        "## 汇总口径",
        "",
        "同一数据集、状态生成策略、请求比例下，先对同一源样本的有效选择种子取均值，再对源样本等权平均。"
        "失败造成的缺失不会补零；这些是条件于成功状态的描述统计。源样本可能共享独立对象，表中单列独立对象数，"
        "不将窗口数量视为独立样本量，也不据此给出显著性结论。",
        "",
        "选择种子重复使用冻结模型；即使运行了三个选择种子，也不是三个独立训练种子。"
        "请求比例是检查点标签，不保证不同轨迹具有相同已购成本；请使用实际比例范围核对。"
        "ASTS 在不同请求比例下的快照不要求嵌套，不能据此解读为同一条在线购买轨迹。",
        "",
        "筛选遗憾 = 候选短名单中的最优真实延续风险 − 探测池中的最优真实延续风险；"
        "评分遗憾 = 预测评分选中动作的真实延续风险 − 短名单中的最优真实延续风险。"
        "二者均只相对于有限根动作探测池，比较采用相同深度、相同冻结策略和真实返回值的受控延续。",
        "",
        "预测评估使用原始冻结模型结果与按根动作分配的随机数流；兼容性门控不进入该受控探测，"
        "随机流也不同于生产规划器按遍历顺序共享随机数的执行方式。它用于归因，不能直接当作原生产轨迹的性能。"
        "本轮保留原采集算法作为诊断对象，仅修复预算终止顺序，不将诊断工具称为算法改进。",
        "",
        "## 筛选与评分",
        "",
        "遗憾越低越好；短名单命中率表示其包含探测池中最优真实延续动作的状态比例；"
        "效果符号一致率按每个状态已探测的单元与组计算，再按上述源样本口径平均。",
        "",
        "| 数据集 | 状态策略 | 请求比例 | 实际比例范围 | 源/独立对象/选择行 | 筛选遗憾 | 评分遗憾 | 总遗憾 | 短名单命中 | 效果符号一致 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for group in summary["groups"]:
        independent = str(group["independent_unit_count"])
        if group["sources_missing_independent_unit"]:
            independent += f"+未知{group['sources_missing_independent_unit']}源"
        cells = [_escape(group["dataset"]), _escape(group["state_selector"]),
                 f"{group['requested_fraction']:.1%}",
                 f"{group['actual_fraction_min']:.1%}–{group['actual_fraction_max']:.1%}",
                 f"{group['source_count']}/{independent}/{group['seed_row_count']}"]
        cells += [_cell(group, name) for name in ("screening_regret", "scoring_regret", "total_regret")]
        cells += [_cell(group, name, percent=True) for name in ("shortlist_best_hit", "effect_sign_agreement")]
        lines.append("| " + " | ".join(cells) + " |")
    if not summary["groups"]:
        lines.append("| 无可汇总成功状态 | — | — | — | 0/0/0 | — | — | — | — | — |")
    lines += ["", "若某指标缺失，单元格另注有效源数/有效行数；未标注时使用该行全部成功状态。",
              "", "## 效果预测与排序", "",
              "相关系数为每个状态的 Spearman 系数，再按源样本等权平均；括号内为有效源数/有效状态行数。"
              "常量或样本不足造成的 null，以及非有限值均排除，不记作零。MAE 是预测组误差下降量与真实下降量之间的绝对误差。",
              "",
              "| 数据集 | 状态策略 | 请求比例 | 效果 MAE | 效果收益排序相关 (源/行) | 延续风险排序相关 (源/行) |",
              "|---|---|---:|---:|---:|---:|"]
    for group in summary["groups"]:
        lines.append("| " + " | ".join([
            _escape(group["dataset"]), _escape(group["state_selector"]), f"{group['requested_fraction']:.1%}",
            _cell(group, "effect_mae"), _cell(group, "effect_rho_rank_correlation", counts=True),
            _cell(group, "horizon_rank_correlation", counts=True)]) + " |")
    lines += ["", "## 未汇总状态与原因", "",
              "以下计数保留失败、终止、跳过、空任务和缺字段状态；原始任务/种子定位见 results.json 与 records.csv。", "",
              "| 数据集 | 状态策略 | 状态 | 数量 | 原因 |", "|---|---|---|---:|---|"]
    issues = Counter((item["dataset"], item["state_selector"], item["status"], item["reason"])
                     for item in summary["issues"])
    for (dataset, selector, state, reason), count in sorted(issues.items(), key=lambda item: str(item[0])):
        lines.append(f"| {_escape(dataset)} | {_escape(selector)} | {_escape(state)} | {count} | {_escape(reason)} |")
    if not issues:
        lines.append("| — | — | 无 | 0 | — |")
    lines += ["", "## 重复检查点", "",
              "同一已购状态的重复请求行保留在原始结果中，但不进入上面的任何指标均值。", "",
              "| 数据集 | 状态策略 | 请求比例 | 原检查点 | 排除行数 |", "|---|---|---:|---|---:|"]
    duplicates = Counter((item["dataset"], item["state_selector"], item["requested_fraction"], item["reason"])
                         for item in summary["duplicates"])
    for (dataset, selector, fraction, reason), count in sorted(duplicates.items(), key=lambda item: str(item[0])):
        lines.append(f"| {_escape(dataset)} | {_escape(selector)} | {_fmt(fraction)} | {_escape(reason)} | {count} |")
    if not duplicates:
        lines.append("| — | — | — | — | 0 |")
    lines += ["", "筛选遗憾较大时，先检查候选覆盖与批次冗余；评分遗憾较大时，先检查风险校准、效果排序和延续评分。"
              "这些数值用于决定下一轮开发实验，不应据此调整当前测试集的阈值或宣称胜过基线。", ""]
    return "\n".join(lines)


def write_report(results, output):
    """Write ``output/REPORT.md`` atomically and return its structured summary."""
    summary = summarize_results(results)
    text = render_report(summary)
    directory = Path(output)
    directory.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=".REPORT-", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, directory / "REPORT.md")
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return summary
