"""Source-weighted Chinese report for conditional development action diagnostics."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import json
import math
from numbers import Real
import os
from pathlib import Path
import tempfile

from .utils import atomic_json, digest, read_json


H3_METRICS = (
    "full_minus_myopic_horizon_rho", "full_minus_myopic_horizon_nmae",
    "full_vs_myopic_choice_diff", "comparison_horizon_cost",
)
METRICS = (
    "screening_regret", "scoring_regret", "total_regret", "shortlist_best_hit",
    "effect_sign_agreement", "effect_mae", "effect_rho_rank_correlation",
    "horizon_rank_correlation",
    "risk_bias_mean", "risk_mae_mean", "risk_underestimate_fraction",
    "predicted_one_step_gain_rank_correlation", "false_optimism_fraction",
) + H3_METRICS
INPUT_SCHEMA = "jar-action-value-diagnostics-v1"


def _number(value):
    return (isinstance(value, Real) and not isinstance(value, bool)
            and math.isfinite(float(value)))


def _metric(value, name):
    if name in ("shortlist_best_hit", "full_vs_myopic_choice_diff") and isinstance(value, bool):
        return float(value)
    return float(value) if _number(value) else None


def _h3_status(summary):
    steps = summary.get("comparison_horizon_steps")
    eligible = summary.get("multi_step_comparison_eligible")
    if not _number(steps) or int(steps) != steps or steps < 1:
        return "unknown_or_inconsistent"
    if eligible is True and steps > 1:
        return "eligible"
    if eligible is False and steps == 1:
        return "single_step"
    return "unknown_or_inconsistent"


def _issue(result, row, status, reason):
    return dict(dataset=result.get("dataset", "?"), sample_id=result.get("sample_id", "?"),
                master_seed=result.get("master_seed"), state_selector=row.get("state_selector", "—"),
                requested_fraction=row.get("requested_fraction"), status=status, reason=str(reason))


def summarize_results(results, study=None, *, expected_task_count=None, evidence_binding=None):
    """Average finite seed-repeat values within each source, then weight sources equally.

    Every metric retains its own finite-value denominator. Source records can
    share an independent unit; the report counts those units without pretending
    that a source average is an independent-unit average or an inferential test.
    """
    if study is not None and not isinstance(study, dict):
        raise ValueError("Study metadata must be an object")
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
                values = [_metric(row["summary"].get(name), name) for _, row in sample_items
                          if name not in H3_METRICS or _h3_status(row["summary"]) == "eligible"]
                values = [value for value in values if value is not None]
                finite_rows += len(values)
                if values:
                    source_means.append(sum(values) / len(values))
            metrics[name] = dict(
                mean=sum(source_means) / len(source_means) if source_means else None,
                source_count=len(source_means), row_count=finite_rows,
                excluded_row_count=len(items) - finite_rows)
        actuals = [float(row["actual_fraction"]) for _, row in items]
        outcomes, h3_counts, h3_sources = Counter(), Counter(), set()
        action_counts = dict(false_optimism_count=0, optimistic_action_count=0, row_count=0)
        for result, row in items:
            h3_state = _h3_status(row["summary"])
            h3_counts[h3_state] += 1
            if h3_state == "eligible":
                h3_sources.add(result["sample_id"])
            value = row["summary"].get("full_myopic_horizon_outcome")
            if h3_state == "eligible" and _number(value) and value in (-1, 0, 1):
                outcomes[{-1: "full_win", 0: "tie", 1: "full_loss"}[value]] += 1
            false_count = row["summary"].get("false_optimism_count")
            optimistic_count = row["summary"].get("optimistic_action_count")
            if (_number(false_count) and _number(optimistic_count)
                    and int(false_count) == false_count and int(optimistic_count) == optimistic_count
                    and 0 <= false_count <= optimistic_count):
                action_counts["false_optimism_count"] += int(false_count)
                action_counts["optimistic_action_count"] += int(optimistic_count)
                action_counts["row_count"] += 1
        action_counts["excluded_row_count"] = len(items) - action_counts["row_count"]
        outcome_counts = {name: outcomes[name] for name in ("full_win", "tie", "full_loss")}
        outcome_counts["row_count"] = sum(outcomes.values())
        outcome_counts["excluded_row_count"] = len(items) - sum(outcomes.values())
        h3_coverage = dict(eligible_source_count=len(h3_sources), eligible_row_count=h3_counts["eligible"],
            single_step_excluded_row_count=h3_counts["single_step"],
            unknown_or_inconsistent_excluded_row_count=h3_counts["unknown_or_inconsistent"])
        aggregated.append(dict(dataset=dataset, state_selector=selector, requested_fraction=requested,
            actual_fraction_min=min(actuals), actual_fraction_max=max(actuals),
            source_count=len(by_source), independent_unit_count=len(independent),
            sources_missing_independent_unit=missing_units, seed_row_count=len(items), metrics=metrics,
            false_optimism_actions=action_counts, full_myopic_outcomes=outcome_counts,
            h3_coverage=h3_coverage))
    declared_count = (study or {}).get("expected_task_count")
    if declared_count is not None:
        if expected_task_count is not None and expected_task_count != declared_count:
            raise ValueError("Study expected task count differs from the supplied manifest")
        expected_task_count = declared_count
    if expected_task_count is not None and (not _number(expected_task_count)
            or int(expected_task_count) != expected_task_count or expected_task_count < len(tasks_seen)):
        raise ValueError("Expected task count must cover all recorded tasks")
    pending = None if expected_task_count is None else int(expected_task_count) - len(tasks_seen)
    return dict(schema="collectbench-action-value-report-v2", study=deepcopy(study or {}), task_count=len(tasks_seen),
        expected_task_count=expected_task_count, completed_task_count=task_status["completed"],
        pending_not_run_task_count=pending, all_tasks_recorded=pending == 0 if pending is not None else None,
        evidence_binding=deepcopy(evidence_binding or {"status": "direct_results"}),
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


def _condition(group):
    return [_escape(group["dataset"]), _escape(group["state_selector"]),
            f"{group['requested_fraction']:.1%}"]


def _h1_report(groups):
    lines = ["## H1：风险和收益预测是否反映真实改善", "",
        "先看当前组风险的预测偏差，再看购买收益的排序与方向。风险偏差 = 预测组损失 − 真实组损失；"
        "负值表示低估。组之间可以重叠，组均值和低估比例是描述统计，不构成校准保证。",
        "",
        "| 数据集 | 状态策略 | 请求比例 | 风险偏差 (源/行) | 风险 MAE (源/行) | 组风险低估比例 (源/行) |",
        "|---|---|---:|---:|---:|---:|"]
    for group in groups:
        cells = _condition(group) + [_cell(group, name, counts=True) for name in ("risk_bias_mean", "risk_mae_mean")]
        cells += [_cell(group, "risk_underestimate_fraction", percent=True, counts=True)]
        lines.append("| " + " | ".join(cells) + " |")
    lines += ["", "相关系数为每个状态的 Spearman 系数，再按源样本等权平均；括号内为有效源数/有效状态行数。"
        "常量或样本不足造成的 null，以及非有限值均排除，不记作零。效果 MAE 是单元效果头预测组误差下降量与真实下降量之间的绝对误差；"
        "批次单步相关使用根批次预测的 rho 改善与实际改善。两个量来自不同预测路径，分别报告。", "",
        "| 数据集 | 状态策略 | 请求比例 | 效果 MAE | 单元效果收益排序相关 (源/行) | 批次单步收益排序相关 (源/行) | 延续风险排序相关 (源/行) |",
        "|---|---|---:|---:|---:|---:|---:|"]
    for group in groups:
        cells = _condition(group) + [_cell(group, "effect_mae")]
        cells += [_cell(group, name, counts=True) for name in ("effect_rho_rank_correlation",
            "predicted_one_step_gain_rank_correlation", "horizon_rank_correlation")]
        lines.append("| " + " | ".join(cells) + " |")
    lines += ["", "错误乐观比例的分母仅为预测单步收益为正的根批次：在这些批次中，实际收益没有超过数值容差的比例（含无改善）。"
        "没有乐观动作时比例为 null。源加权比例与原始动作计数分别列出，原始动作计数不能作为独立样本数。", "",
        "| 数据集 | 状态策略 | 请求比例 | 错误乐观比例 (源/行) | 错误乐观/乐观动作数 | 计数有效/排除状态行 |",
        "|---|---|---:|---:|---:|---:|"]
    for group in groups:
        count = group["false_optimism_actions"]
        count_text = f"{count['false_optimism_count']}/{count['optimistic_action_count']}" if count["row_count"] else "—"
        cells = _condition(group) + [_cell(group, "false_optimism_fraction", percent=True, counts=True),
            count_text, f"{count['row_count']}/{count['excluded_row_count']}"]
        lines.append("| " + " | ".join(cells) + " |")
    return lines + [""]


def _h3_report(groups):
    lines = ["## H3：多步评分选出的根动作是否更值得购买", "",
        "Full 与 Myopic 从同一状态的同一短名单分别按多步和单步预测选一个根批次。"
        "两者各自揭示购买所得的真实值，再按同一冻结策略、相同的逐步缩短规则和实际延续长度继续购买；终点总购买费用一致。"
        "这比较根动作选择，不是两套完整闭环策略的长期收益，也不证明生产规划器收益。",
        "",
        "差值均为 Full − Myopic，负值表示 Full 的真实延续结果更好。胜/平/负按 rho 的数值容差判断；"
        "NMAE 单列，避免把组风险改善直接等同于总体精度改善。胜负数是状态行计数，同一源、种子及检查点可以相关，不能用于独立性检验。", "",
        "H3 只纳入共同实际延续长度大于 1 且明确标记可比较的状态。预算边界处只剩一步的状态不能检验多步价值，"
        "从 H3 差值、不同率和胜负数中排除；旧结果缺少长度/资格字段时保持未知，不推断其资格。H1/H2 仍使用这些状态。", "",
        "| 数据集 | 状态策略 | 请求比例 | H3 可比较源/状态行 | 排除：仅一步 | 排除：未知或不一致 |",
        "|---|---|---:|---:|---:|---:|"]
    for group in groups:
        coverage = group["h3_coverage"]
        lines.append("| " + " | ".join(_condition(group) + [
            f"{coverage['eligible_source_count']}/{coverage['eligible_row_count']}",
            str(coverage["single_step_excluded_row_count"]),
            str(coverage["unknown_or_inconsistent_excluded_row_count"])]) + " |")
    lines += ["",
        "| 数据集 | 状态策略 | 请求比例 | 根动作不同率 (源/行) | rho 差值 (源/行) | NMAE 差值 (源/行) | 共同终点费用 (源/行) | Full 胜/平/负 | 有效/排除状态行 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for group in groups:
        counts = group["full_myopic_outcomes"]
        cells = _condition(group) + [_cell(group, "full_vs_myopic_choice_diff", percent=True, counts=True)]
        cells += [_cell(group, name, counts=True) for name in ("full_minus_myopic_horizon_rho",
            "full_minus_myopic_horizon_nmae", "comparison_horizon_cost")]
        cells += [f"{counts['full_win']}/{counts['tie']}/{counts['full_loss']}" if counts["row_count"] else "—",
            f"{counts['row_count']}/{counts['excluded_row_count']}"]
        lines.append("| " + " | ".join(cells) + " |")
    return lines + [""]


def render_report(summary):
    """Render hypothesis evidence without automatic acceptance thresholds."""
    status = lambda mapping: "，".join(f"{_escape(key)}={value}" for key, value in mapping.items()) or "无"
    study = summary.get("study", {})
    lines = [
        "# 开发集动作价值诊断",
        "",
        f"阶段：{_escape(study.get('phase', '未声明'))}；实际登记配置："
        f"{_escape(study.get('registered_profile', '未声明'))}。目的："
        f"{_escape(study.get('purpose', '定位下一次应修改候选生成、价值估计还是规划评分'))}。",
        "",
        "| 问题 | 要检查的证据 | 下一步如何据此设计 |",
        "|---|---|---|",
        "| H1：风险与效果预测是否对应真实改善 | 风险偏差、收益排序、错误乐观比例 | 检查实际重建收益建模与风险校准 |",
        "| H2：好动作被漏掉，还是已有候选被选错 | 同一真实延续下的筛选遗憾、评分遗憾、短名单命中 | 区分候选生成与搜索价值估计的优先级 |",
        "| H3：多步评分是否改善根动作选择 | 相同真实延续与总费用下的 Full/Myopic 配对差值 | 决定保留、修改或简化多步评分，并另做完整轨迹干预 |",
        "",
        "本报告用于定位候选筛选、动作评分和效果预测的问题，不证明算法性能提高、全局最优或采集成本下降。"
        "只汇总成功且非重复的诊断状态；失败、跳过、终止及空任务保持可见，不填补指标。",
        "",
        f"任务：{summary['task_count']}（{status(summary['task_status'])}）；"
        f"状态行：{summary['row_count']}（{status(summary['row_status'])}）。",
        f"进入汇总：{summary['aggregated_row_count']} 行；重复检查点排除：{summary['duplicate_row_count']} 行；"
        f"无状态行任务：{summary['empty_task_count']}。",
        f"计划任务：{summary['expected_task_count'] if summary['expected_task_count'] is not None else '未知'}；"
        f"已记录：{summary['task_count']}；完整成功：{summary['completed_task_count']}；"
        f"尚未运行或未记录：{summary['pending_not_run_task_count'] if summary['pending_not_run_task_count'] is not None else '未知'}。"
        "结果文件可能来自中断后的前缀；部分结果不是完整面板，已记录任务也可能失败。",
        f"报告证据绑定：{_escape(summary.get('evidence_binding', {}).get('status', '未声明'))}。"
        "legacy_unbound 表示旧结果未保存 manifest_hash，只核对任务身份，不能验证原始清单内容绑定。",
        "",
        "## 汇总口径",
        "",
        "同一数据集、状态生成策略、请求比例下，先对同一源样本的有效选择种子取均值，再对源样本等权平均。"
        "失败造成的缺失不会补零；这些是条件于成功状态的描述统计。源样本可能共享独立对象，表中单列独立对象数，"
        "不将窗口数量视为独立样本量，也不据此给出显著性结论。",
        "所有 rho、遗憾和差值只在各数据集内解释，不计算跨数据集 rho 均值；不同阈值会改变它们的尺度。",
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
    ]
    lines += _h1_report(summary["groups"])
    lines += [
        "## H2：候选筛选还是动作评分损失了收益",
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
    lines += ["", "若某指标缺失，单元格另注有效源数/有效行数；未标注时使用该行全部成功状态。", ""]
    lines += _h3_report(summary["groups"])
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
    lines += ["", "## 如何决定下一次算法修改", "",
        "先检查失败和各指标有效分母，再逐数据集、状态来源、已购比例查看证据是否一致；本报告不设置自动通过/失败阈值。",
        "",
        "- H1 若显示风险低估或收益排序失真，优先检验预测目标与实际购买收益是否对齐；不能仅凭相关性认定因果。",
        "- H2 若反复出现筛选损失，优先扩大或重构候选；若评分损失突出，优先检查风险和延续价值。"
        "当前有限探测池不能证明找到全局最优，也不能单独证明批内冗余就是根因。",
        "- H3 若根动作改变却没有一致的真实收益，考虑校准、简化规划评分；若有收益，再用相同预算的完整闭环实验验证长期价值。",
        "",
        "这一阶段用于选择后续开发方向。发现机制后需要针对性干预，再在未参与开发的测试对象上评价同预算精度和同质量采集费用。"
        "不应据此调整当前测试集的阈值或宣称胜过基线。", ""]
    return "\n".join(lines)


def write_report(results, output, study=None, *, expected_task_count=None, evidence_binding=None):
    """Write the human and machine reports without modifying raw results."""
    summary = summarize_results(results, study=study, expected_task_count=expected_task_count,
                                evidence_binding=evidence_binding)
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
    try:
        atomic_json(directory / "summary.json", summary)
    finally:
        (directory / "summary.json.tmp").unlink(missing_ok=True)
    return summary


def regenerate_report(results_path, manifest_path, output=None):
    """Regenerate reports from saved development evidence, without model inference.

    The results may be a prefix/subset of the manifest after an interrupted run.
    Missing metrics in older v1 evidence remain missing; we do not manufacture
    new counterfactual values from aggregate statistics.
    """
    results_path, manifest_path = Path(results_path), Path(manifest_path)
    bundle, manifest = read_json(results_path), read_json(manifest_path)
    if not isinstance(bundle, dict) or bundle.get("schema") != INPUT_SCHEMA:
        raise ValueError(f"Results must use {INPUT_SCHEMA}")
    if not isinstance(manifest, dict) or manifest.get("schema") != INPUT_SCHEMA:
        raise ValueError(f"Manifest must use {INPUT_SCHEMA}")
    if "manifest_hash" in bundle and bundle["manifest_hash"] != digest(manifest):
        raise ValueError("Results manifest_hash differs from the supplied manifest")
    for name in ("study", "study_hash"):
        if name in bundle and bundle[name] != manifest.get(name):
            raise ValueError(f"Results {name} differs from the supplied manifest")
    study = manifest.get("study")
    sealed = (isinstance(study, dict) and "schema" in study) or manifest.get("study_hash") is not None
    if sealed:
        from .action_value_study import validate_study_manifest
        validate_study_manifest(manifest)
    results, tasks = bundle.get("results"), manifest.get("tasks")
    if not isinstance(results, list) or not isinstance(tasks, list) or not tasks:
        raise ValueError("Expected a results list and a nonempty manifest task list")
    keys = set()
    for spec in tasks:
        if not isinstance(spec, dict) or spec.get("split") not in ("val", "train_nested"):
            raise ValueError("Report manifest requires held-out development tasks")
        key = (spec.get("dataset"), spec.get("sample_id"), spec.get("master_seed", 0))
        if any(not isinstance(name, str) or not name for name in key[:2]) or key in keys:
            raise ValueError("Manifest has missing or duplicate task identities")
        keys.add(key)
    for result in results:
        if not isinstance(result, dict):
            raise ValueError("Each result must be an object")
        key = (result.get("dataset"), result.get("sample_id"), result.get("master_seed", 0))
        if key not in keys:
            raise ValueError("Result task is absent from the supplied manifest")
        rows = result.get("rows")
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError("Each result must contain a list of state objects")
    destination = Path(output) if output is not None else results_path.parent
    raw_paths = {results_path.resolve(), manifest_path.resolve()}
    if any((destination / name).resolve() in raw_paths for name in ("REPORT.md", "summary.json")):
        raise ValueError("Report output would overwrite an input evidence file")
    binding = dict(status="manifest_hash_verified" if "manifest_hash" in bundle else "legacy_unbound",
                   manifest_hash=digest(manifest), sealed_study_validated=sealed)
    return write_report(results, destination, study=study, expected_task_count=len(tasks), evidence_binding=binding)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Regenerate H1/H2/H3 reports from saved development evidence; no inference.")
    parser.add_argument("--results", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--output", type=Path, help="Defaults to the results.json directory")
    args = parser.parse_args(argv)
    summary = regenerate_report(args.results, args.manifest, args.output)
    print(f"Report regenerated: {summary['task_count']} tasks, {summary['aggregated_row_count']} included states")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
