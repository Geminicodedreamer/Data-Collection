#!/usr/bin/env python
"""Descriptive paired contrasts, averaging selection repetitions within source first."""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0, '/data4/ybwang/Data-Collection')
from collectbench.utils import atomic_json

ROOT = Path('/data4/ybwang/jar-diagnostics-20261023')
conditions = [('random', 'jar'), ('asts', 'jar'), ('jar_full', 'jar'),
              ('random', 'inla'), ('asts', 'inla'), ('jar_full', 'inla'),
              ('jar_myopic', 'jar'), ('jar_frozen_order', 'jar')]
names = ['Random/JAR', 'ASTS/JAR', 'Full/JAR', 'Random/INLA', 'ASTS/INLA', 'Full/INLA', 'Myopic/JAR', 'Frozen/JAR']
metrics = ['fixed_nmae', 'remaining_nmae', 'max_group_loss', 'rho', 'cost_total']
contrasts = {
    'selection_full_minus_asts_under_jar': (('jar_full', 'jar'), ('asts', 'jar')),
    'selection_full_minus_asts_under_inla': (('jar_full', 'inla'), ('asts', 'inla')),
    'selection_full_minus_random_under_jar': (('jar_full', 'jar'), ('random', 'jar')),
    'selection_full_minus_random_under_inla': (('jar_full', 'inla'), ('random', 'inla')),
    'selection_asts_minus_random_under_jar': (('asts', 'jar'), ('random', 'jar')),
    'selection_asts_minus_random_under_inla': (('asts', 'inla'), ('random', 'inla')),
    'decoder_jar_minus_inla_under_random': (('random', 'jar'), ('random', 'inla')),
    'decoder_jar_minus_inla_under_asts': (('asts', 'jar'), ('asts', 'inla')),
    'decoder_jar_minus_inla_under_full': (('jar_full', 'jar'), ('jar_full', 'inla')),
    'full_minus_myopic': (('jar_full', 'jar'), ('jar_myopic', 'jar')),
    'full_minus_frozen': (('jar_full', 'jar'), ('jar_frozen_order', 'jar')),
    'diagonal_full_jar_minus_asts_inla': (('jar_full', 'jar'), ('asts', 'inla')),
}


def write_csv(path, rows):
    if not rows:
        return
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    result = json.loads((ROOT / 'full/results.json').read_text())
    manifest = json.loads((ROOT / 'manifest.json').read_text())
    specs = {(s['dataset'], s['sample_id'], s['master_seed']): s for s in manifest['tasks']}
    grouped = defaultdict(lambda: defaultdict(list))
    paired = defaultdict(lambda: defaultdict(list))
    independent = {}
    failures, cache_hits, drivers = [], Counter(), Counter()
    for task in result['results']:
        key = task['dataset'], task['sample_id'], task['master_seed']
        unit = task.get('independent_unit')
        independent[key[:2]] = unit
        rows = {}
        for row in task['rows']:
            if row['status'] != 'completed':
                failures.append(dict(dataset=key[0], sample_id=key[1], seed=key[2], **row))
                continue
            condition = row['selector'], row['decoder']
            values = dict(row['metrics'], cost_total=row['cost_total'])
            values['max_group_loss'] = max(values['group_losses'].values())
            rows[condition] = values
            grouped[(key[0], key[1], condition)]['seeds'].append(key[2])
            for metric in metrics:
                grouped[(key[0], key[1], condition)][metric].append(float(values[metric]))
            for group, value in values['group_losses'].items():
                grouped[(key[0], key[1], condition)]['group_loss:' + group].append(float(value))
            eps = specs[key]['thresholds']
            driving = max(values['group_losses'], key=lambda g: values['group_losses'][g] / eps.get(g, eps['default']))
            drivers[(key[0], *condition, driving, eps.get(driving, eps['default']) <= 1e-6)] += 1
            if row.get('reused_from'):
                cache_hits[(key[0], *condition)] += 1
        if task['status'] != 'completed' and not task['rows']:
            failures.append(dict(dataset=key[0], sample_id=key[1], seed=key[2], error=task.get('error')))
        for name, (left, right) in contrasts.items():
            if left not in rows or right not in rows:
                continue
            paired[(key[0], key[1], name)]['seeds'].append(key[2])
            for metric in metrics:
                paired[(key[0], key[1], name)][metric].append(rows[left][metric] - rows[right][metric])
    source_rows, summary_rows, pair_rows, contrast_rows = [], [], [], []
    for (dataset, sample, condition), values in sorted(grouped.items()):
        row = dict(dataset=dataset, sample_id=sample, selector=condition[0], decoder=condition[1],
                   selection_repetitions=len(values['seeds']), independent_unit=json.dumps(independent[(dataset, sample)], sort_keys=True))
        row.update({metric: float(np.mean(values[metric])) for metric in metrics})
        source_rows.append(row)
    datasets = list(dict.fromkeys(t['dataset'] for t in manifest['tasks']))
    source_keys = {(s['dataset'], s['sample_id']) for s in manifest['tasks']}
    complete_sources = {(d, s) for d, s in source_keys if all(
        set(grouped.get((d, s, c), {}).get('seeds', [])) == {0, 1, 2} for c in conditions)}
    for dataset in datasets:
        for condition in conditions:
            selected = [r for r in source_rows if r['dataset'] == dataset and (r['selector'], r['decoder']) == condition]
            if not selected:
                continue
            row = dict(dataset=dataset, selector=condition[0], decoder=condition[1], source_records=len(selected),
                       independent_units=len({r['independent_unit'] for r in selected}),
                       paired_tasks=sum(r['selection_repetitions'] for r in selected))
            row.update({metric: float(np.mean([r[metric] for r in selected])) for metric in metrics})
            summary_rows.append(row)
    for (dataset, sample, name), values in sorted(paired.items()):
        row = dict(dataset=dataset, sample_id=sample, contrast=name, selection_repetitions=len(values['seeds']),
                   independent_unit=json.dumps(independent[(dataset, sample)], sort_keys=True))
        row.update({metric: float(np.mean(values[metric])) for metric in metrics})
        pair_rows.append(row)
    for dataset in datasets:
        for name in contrasts:
            selected = [r for r in pair_rows if r['dataset'] == dataset and r['contrast'] == name]
            if not selected:
                continue
            row = dict(dataset=dataset, contrast=name, source_records=len(selected),
                       independent_units=len({r['independent_unit'] for r in selected}),
                       paired_tasks=sum(r['selection_repetitions'] for r in selected))
            row.update({metric: float(np.mean([r[metric] for r in selected])) for metric in metrics})
            delta = np.array([r['fixed_nmae'] for r in selected])
            row.update(source_wins=int((delta < -1e-10).sum()), source_ties=int((np.abs(delta) <= 1e-10).sum()),
                       source_losses=int((delta > 1e-10).sum()))
            contrast_rows.append(row)
    common_rows, common_contrasts = [], []
    for dataset in datasets:
        for condition in conditions:
            selected = [r for r in source_rows if r['dataset'] == dataset and (r['selector'], r['decoder']) == condition
                        and (dataset, r['sample_id']) in complete_sources]
            if not selected:
                continue
            row = dict(dataset=dataset, selector=condition[0], decoder=condition[1], source_records=len(selected),
                       planned_source_records=sum(d == dataset for d, _ in source_keys),
                       independent_units=len({r['independent_unit'] for r in selected}), paired_tasks=3 * len(selected))
            row.update({metric: float(np.mean([r[metric] for r in selected])) for metric in metrics})
            common_rows.append(row)
        for name in contrasts:
            selected = [r for r in pair_rows if r['dataset'] == dataset and r['contrast'] == name
                        and (dataset, r['sample_id']) in complete_sources]
            if not selected:
                continue
            row = dict(dataset=dataset, contrast=name, source_records=len(selected), paired_tasks=3 * len(selected))
            row.update({metric: float(np.mean([r[metric] for r in selected])) for metric in metrics})
            delta = np.array([r['fixed_nmae'] for r in selected])
            row.update(source_wins=int((delta < -1e-10).sum()), source_ties=int((np.abs(delta) <= 1e-10).sum()),
                       source_losses=int((delta > 1e-10).sum()))
            common_contrasts.append(row)
    out = ROOT / 'analysis'
    out.mkdir(exist_ok=True)
    for name, rows in [('source_record_metrics.csv', source_rows), ('dataset_metrics.csv', summary_rows),
                       ('source_record_contrasts.csv', pair_rows), ('dataset_contrasts.csv', contrast_rows),
                       ('complete_source_metrics.csv', common_rows), ('complete_source_contrasts.csv', common_contrasts)]:
        write_csv(out / name, rows)
    group_rows = []
    for (dataset, sample, condition), values in sorted(grouped.items()):
        for name, values_list in values.items():
            if name.startswith('group_loss:'):
                group_rows.append(dict(dataset=dataset, sample_id=sample, selector=condition[0], decoder=condition[1],
                                       group=name.split(':', 1)[1], mean_group_loss=float(np.mean(values_list))))
    write_csv(out / 'source_record_group_losses.csv', group_rows)
    write_csv(out / 'rho_drivers.csv', [dict(dataset=k[0], selector=k[1], decoder=k[2], group=k[3], floor_group=k[4], paired_tasks=n)
                                      for k, n in sorted(drivers.items())])
    original_smoke = json.loads((ROOT / 'smoke/results.json').read_text())
    atomic_json(out / 'failure_inventory.json', {'formal_failed_tasks': result['failed'], 'formal_failures': failures,
        'retained_initial_smoke': {'output': str(ROOT / 'smoke'), 'failed_tasks': original_smoke['failed'],
        'failed_rows': sum(r['status'] == 'failed' for t in original_smoke['results'] for r in t['rows']),
        'root_cause': 'Unreadable original libpardiso8.so (mode 0700); preserved and repaired for smoke_r2.'}})
    atomic_json(out / 'summary.json', {'dataset_metrics_all_available': summary_rows, 'paired_contrasts_all_available': contrast_rows,
        'dataset_metrics_complete_source_panel': common_rows, 'contrasts_complete_source_panel': common_contrasts,
        'source_records_missing_any_condition_or_seed': [{'dataset': d, 'sample_id': s} for d, s in sorted(source_keys - complete_sources)],
        'cache_reuse': [dict(dataset=k[0], selector=k[1], decoder=k[2], rows=n) for k, n in sorted(cache_hits.items())],
        'aggregation': 'Mean of selection seeds within each source record, then equal-weight source records within dataset.',
        'uncertainty': 'Descriptive paired effects only. No confidence intervals or independence claims for overlapping source records.',
        'training_master_seed': 0, 'selection_seeds': [0, 1, 2], 'formal_failed_tasks': result['failed']})
    lookup = {(r['dataset'], r['selector'], r['decoder']): r for r in common_rows}
    contrast_lookup = {(r['dataset'], r['contrast']): r for r in common_contrasts}
    lines = ['# JAR 诊断实验报告', '',
             f"正式任务完成 {result['completed']}/138，失败 {result['failed']}；模型训练种子为 0，0/1/2 为同一训练模型的选择重复。", '',
             '先在每个源样本内对三个选择种子取均值，再在数据集内对源样本等权平均。不合并不同数据集的原始误差，不把选择重复当作独立训练。', '',
             '以下共同面板只比较三个种子、八种输出均齐全的源样本；它是成功完成条件下的配对结果。全部原计划任务、失败和部分成功输出均保留；使用所有可用配对的统计另见 dataset_contrasts.csv，并逐项标注覆盖数。', '',
             '## 固定分母 NMAE（越低越好）', '',
             '| 数据集（完整源样本/计划） | ' + ' | '.join(names) + ' |',
             '|---|' + '---:|' * len(names)]
    for dataset in datasets:
        coverage = f"{sum(d == dataset for d, s in complete_sources)}/{sum(d == dataset for d, s in source_keys)}"
        lines.append('| ' + dataset + '（' + coverage + '） | ' + ' | '.join(f"{lookup[(dataset, *c)]['fixed_nmae']:.6f}" if (dataset, *c) in lookup else '缺失' for c in conditions) + ' |')
    lines += ['', '## 配对差异', '', '差异为左侧减右侧，负数表示完整 JAR 的误差更低。两条共同 decoder 下的选点差异及同一 paid mask 下的 decoder 差异均保留在 CSV 中。', '',
              '| 数据集 | Full−ASTS（JAR） | Full−ASTS（INLA） | Full−Myopic | Full−Frozen |',
              '|---|---:|---:|---:|---:|']
    selected_names = ['selection_full_minus_asts_under_jar', 'selection_full_minus_asts_under_inla', 'full_minus_myopic', 'full_minus_frozen']
    for dataset in datasets:
        lines.append('| ' + dataset + ' | ' + ' | '.join(f"{contrast_lookup[(dataset, n)]['fixed_nmae']:+.6f}" if (dataset, n) in contrast_lookup else '缺失' for n in selected_names) + ' |')
    lines += ['', '剩余条目 NMAE、max group loss、rho、实际购买成本、源样本配对胜/平/负与全部 group losses 见同目录 CSV。阈值下限会放大 rho，不能用 rho 替代原始误差判断。', '',
              '## 数据与运行证据', '',
              '数据、checkpoint、sidecar 均按冻结协议核验。room 与 metro 参考误差只使用各 8 个验证样本、三个预算等级；第一轮诊断阈值未改变。', '',
              '首轮 smoke 保留 7 个失败任务、21 条 INLA 失败行；原因是原共享库对当前账户不可读。使用官方同版本安装包的依赖副本后，在全新 smoke_r2 目录重跑。未替换服务器的 R/INLA 主程序，未改变模型和算法源码。', '',
              f"正式 INLA 缓存命中 {sum(cache_hits.values())} 行，缓存行没有虚构 decode 时间。smoke 与正式目录独立，正式各分片互不重叠。同一源样本的三个种子位于同一分片、固定同一 GPU。", '',
              '交叉重建用于归因诊断；JAR 的 effect head 仍针对原 JAR decoder 训练，不能将 crossover 当作重训后的最终新算法。', '',
              '精确源码与运行环境见 ../provenance/code_version.json 和 environment_r2.json；代码提交 3500035e21c2cef3be51494371f9d6cb95de61ce。论文未修改。']
    (out / 'REPORT.md').write_text('\n'.join(lines) + '\n')
    print(json.dumps({'datasets': len(datasets), 'formal_failed_tasks': result['failed'], 'cached_inla_rows': sum(cache_hits.values()), 'report': str(out / 'REPORT.md')}))


if __name__ == '__main__':
    main()
