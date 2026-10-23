#!/usr/bin/env python
"""Summarize paired decoder attribution and saved selection behavior."""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path('/data4/ybwang/jar-diagnostics-20261023')


def read(name):
    return json.loads((ROOT / name).read_text())


def csv_file(name, rows):
    with (ROOT / 'analysis' / name).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    result = read('full/results.json')
    verified = read('full_verification.json')
    assert verified['integrity_passed']
    summary = read('analysis/summary.json')
    lookup = {(r['dataset'], r['selector'], r['decoder']): r for r in summary['dataset_metrics_complete_source_panel']}
    datasets = list(dict.fromkeys(t['dataset'] for t in result['results']))
    decompositions = []
    for dataset in datasets:
        for metric in ['fixed_nmae', 'remaining_nmae', 'max_group_loss', 'rho']:
            def value(s, d):
                return lookup[(dataset, s, d)][metric]
            selection_jar = value('jar_full', 'jar') - value('asts', 'jar')
            selection_inla = value('jar_full', 'inla') - value('asts', 'inla')
            decoder_asts = value('asts', 'jar') - value('asts', 'inla')
            decoder_full = value('jar_full', 'jar') - value('jar_full', 'inla')
            gap = value('jar_full', 'jar') - value('asts', 'inla')
            assert abs(gap - selection_jar - decoder_asts) < max(1e-9, abs(gap) * 1e-12)
            assert abs(gap - selection_inla - decoder_full) < max(1e-9, abs(gap) * 1e-12)
            decompositions.append(dict(dataset=dataset, metric=metric,
                source_records=lookup[(dataset, 'jar_full', 'jar')]['source_records'],
                diagonal_gap_full_jar_minus_asts_inla=gap,
                selection_gap_under_jar=selection_jar, decoder_gap_under_asts_mask=decoder_asts,
                selection_gap_under_inla=selection_inla, decoder_gap_under_full_mask=decoder_full,
                selection_decoder_interaction=selection_jar-selection_inla))
    csv_file('attribution_decomposition.csv', decompositions)
    sequence_rows, sequence_counts = [], defaultdict(Counter)
    for task in verified['tasks']:
        for control, comparison in task['online_order_comparison'].items():
            row = dict(dataset=task['dataset'], sample_id=task['sample_id'], seed=task['selection_seed'], control=control, **comparison)
            sequence_rows.append(row)
            counts = sequence_counts[(task['dataset'], control)]
            counts['available_selector_pairs'] += 1
            for flag in ['same_first_batch', 'same_final_mask', 'same_purchase_order']:
                counts[flag] += bool(comparison[flag])
            counts['same_first_batch_then_diverged'] += bool(comparison['same_first_batch'] and not comparison['same_final_mask'])
    csv_file('selection_sequences.csv', sequence_rows)
    csv_file('selection_sequence_summary.csv', [dict(dataset=d, control=c, **n) for (d, c), n in sorted(sequence_counts.items())])
    cost_cache = []
    for dataset in datasets:
        tasks = [t for t in result['results'] if t['dataset'] == dataset]
        checked = [t for t in verified['tasks'] if t['dataset'] == dataset]
        complete_rows = [r for t in tasks for r in t['rows'] if r['status'] == 'completed']
        inla = [r for r in complete_rows if r['decoder'] == 'inla']
        costs = sorted({t['cost_total'] for t in checked})
        caps = sorted({t['budget_cap'] for t in checked})
        full = sorted({t['cost_full'] for t in checked})
        cost_cache.append(dict(dataset=dataset, planned_tasks=len(tasks),
            completed_tasks=sum(t['status'] == 'completed' for t in tasks),
            successful_metric_rows=len(complete_rows), successful_inla_rows=len(inla),
            reused_inla_rows=sum(bool(r.get('reused_from')) for r in inla),
            fresh_inla_decode_rows=sum(not r.get('reused_from') for r in inla),
            actual_costs=costs, budget_caps=caps, full_costs=full,
            successful_selectors_same_cost=all(t['all_completed_selectors_identical_cost'] for t in checked)))
    failures = []
    for task in result['results']:
        for row in task['rows']:
            if row['status'] == 'completed':
                continue
            folder = Path(task['task_directory']) / row['selector']
            attempts = []
            for p in sorted(folder.glob('attempt-*/run.json')):
                run = json.loads(p.read_text())
                fields = ['stop_status', 'stop_reason', 'failure_phase', 'acquisition_rounds', 'cost_total', 'budget_cap', 'unique_units', 'oom', 'timeout']
                attempts.append(dict(path=str(p.parent), **{k: run.get(k) for k in fields}))
            failures.append(dict(dataset=task['dataset'], sample_id=task['sample_id'], seed=task['master_seed'],
                selector=row['selector'], decoder=row.get('decoder'), error=row.get('error'), attempts=attempts))
    details = dict(cost_and_cache=cost_cache, formal_failures=failures,
        counts=dict(planned_tasks=len(result['results']), completed_tasks=result['completed'], failed_tasks=result['failed'],
            successful_metric_rows=verified['verified_unique_metric_rows'], failure_rows=len(failures), csv_rows=verified['csv_rows'],
            missing_metric_outputs=len(verified['missing_metric_rows']),
            reused_inla_rows=sum(r['reused_inla_rows'] for r in cost_cache),
            fresh_inla_decode_rows=sum(r['fresh_inla_decode_rows'] for r in cost_cache)),
        attribution_note='Both algebraic paths are reported. Selection-decoder interaction prevents a unique percentage attribution.',
        sequence_scope='Available successful selector pairs, including pairs in partially failed source records. No imputation.')
    (ROOT / 'analysis/evidence_summary.json').write_text(json.dumps(details, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(details['counts']))


if __name__ == '__main__':
    main()
