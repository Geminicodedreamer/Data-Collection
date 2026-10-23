#!/usr/bin/env python
"""Offline integrity checks of saved paid states, predictions and paired results."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, '/data4/ybwang/Data-Collection')
from collectbench.checkpoint import load_checkpoint
from collectbench.data import SparseDataset, build_task
from collectbench.oracle import ObservationOracle
from collectbench.quality import evaluate
from collectbench.utils import array_hash, atomic_json, file_hash

EXPECTED = {('random', 'jar'), ('random', 'inla'), ('asts', 'jar'),
            ('asts', 'inla'), ('jar_full', 'jar'), ('jar_full', 'inla'),
            ('jar_myopic', 'jar'), ('jar_frozen_order', 'jar')}


def verify(output, report_path):
    output = Path(output)
    manifest = json.loads((output / 'manifest.json').read_text())
    results = json.loads((output / 'results.json').read_text())
    specs = {(s['dataset'], s['sample_id'], s['master_seed']): s for s in manifest['tasks']}
    failures, retained_failures, missing_metrics, checks, seen = [], [], [], [], set()
    sources = {}
    cache_hits = Counter()
    unique_metric_keys = set()
    all_costs = {}
    for result in results['results']:
        key = result['dataset'], result['sample_id'], result['master_seed']
        if key in seen:
            failures.append({'task': key, 'error': 'Duplicate task'})
        seen.add(key)
        if result['status'] != 'completed':
            retained_failures.append({'task': key, 'error': result.get('error', 'Task contains failed rows'),
                             'failed_rows': [r for r in result['rows'] if r['status'] != 'completed']})
        if not result['rows']:
            missing_metrics.extend([{'task': key, 'selector': s, 'decoder': d} for s, d in sorted(EXPECTED)])
            continue
        try:
            spec = specs[key]
            ds_key = spec['data_root'], spec['dataset'], spec.get('layout', 'current')
            if ds_key not in sources:
                sources.clear()
                sources[ds_key] = SparseDataset(spec['dataset'], 'test', spec['data_root'], ds_key[2])
            config = dict(spec['config'])
            config.update(mode='fixed_budget', verifier=dict(config.get('verifier', {}), enabled=False))
            task, reference, provenance = build_task(sources[ds_key], spec['sample_id'], spec['thresholds'], config, spec['master_seed'])
            directory = Path(result['task_directory'])
            complete_rows = [r for r in result['rows'] if r['status'] == 'completed']
            rows = {(r['selector'], r['decoder']): r for r in complete_rows}
            assert len(rows) == len(complete_rows) and set(rows) <= EXPECTED
            missing_metrics.extend([{'task': key, 'selector': s, 'decoder': d} for s, d in sorted(EXPECTED - set(rows))])
            if result['status'] == 'completed':
                assert len(rows) == 8 and set(rows) == EXPECTED
            states, selections, costs = {}, {}, []
            for selector in ['random', 'asts', 'jar_full', 'jar_myopic', 'jar_frozen_order']:
                folder = directory / selector
                if not (folder / 'selection.json').exists():
                    assert not any(s == selector for s, _ in rows)
                    continue
                selection = json.loads((folder / 'selection.json').read_text())
                assert selection['paid_state_file_hash'] == file_hash(folder / 'paid_state.npz')
                oracle = ObservationOracle(task, reference)
                oracle.restore(load_checkpoint(folder / 'paid_state.npz'))
                state = oracle.state()
                assert selection['mask_hash'] == array_hash(state.purchased)
                assert selection['paid_state_hash'] == state.hash
                assert np.array_equal(state.values[state.mask], reference[state.mask])
                assert selection['purchase_order'] == [x['unit'] for x in selection['payments']]
                assert np.isclose(state.cost_total, selection['cost_total'], rtol=0, atol=1e-8)
                affordable = min(task.n_units, int(np.floor((task.budget_cap + 1e-9) / task.unit_costs[0])))
                assert int(state.purchased.sum()) == affordable
                costs.append(state.cost_total)
                states[selector], selections[selector] = state, selection
            assert costs and np.allclose(costs, costs[0], rtol=0, atol=1e-8)
            all_costs[str(key)] = costs[0]
            if 'jar_frozen_order' in selections:
                frozen = selections['jar_frozen_order']['root_diagnostics']
                assert frozen['actual_returns_affect_purchase_order'] is False
                assert frozen['frozen_values'] == 'decoder_mean_pseudo_observations'
                actual_batches = [sorted(x['units']) for x in selections['jar_frozen_order']['batches']]
                assert actual_batches == [sorted(x) for x in frozen['frozen_batches']]
            for (selector, decoder), row in rows.items():
                mkey = (*key, selector, decoder)
                assert mkey not in unique_metric_keys
                unique_metric_keys.add(mkey)
                state = states[selector]
                assert row['mask_hash'] == array_hash(state.purchased)
                assert row['paid_state_hash'] == state.hash
                assert np.isclose(row['cost_total'], state.cost_total, rtol=0, atol=1e-8)
                p = directory / selector / decoder / 'prediction.npz'
                assert file_hash(p) == row['prediction_file_hash']
                prediction = load_checkpoint(p)['prediction']
                assert array_hash(prediction) == row['prediction_hash']
                assert np.isfinite(prediction).all()
                assert np.array_equal(prediction[state.mask], state.values[state.mask])
                recomputed = evaluate(prediction, reference, task, state)
                for metric in ['fixed_nmae', 'remaining_nmae', 'rho', 'mse']:
                    assert np.isclose(recomputed[metric], row['metrics'][metric], rtol=1e-12, atol=1e-12), metric
                for group, value in recomputed['group_losses'].items():
                    assert np.isclose(value, row['metrics']['group_losses'][group], rtol=1e-12, atol=1e-12)
                if row.get('reused_from'):
                    cache = Path(row['reused_from'])
                    cache_metadata = json.loads((cache / 'metadata.json').read_text())
                    assert file_hash(cache / 'prediction.npz') == cache_metadata['file_hash']
                    assert np.array_equal(load_checkpoint(cache / 'prediction.npz')['prediction'], prediction)
                    assert row['decoding_seconds'] is None
                    cache_hits[(key[0], selector, decoder)] += 1
            for selector in ['random', 'asts', 'jar_full']:
                if (selector, 'jar') not in rows or (selector, 'inla') not in rows:
                    continue
                left, right = rows[(selector, 'jar')], rows[(selector, 'inla')]
                assert left['mask_hash'] == right['mask_hash']
                assert left['paid_state_hash'] == right['paid_state_hash']
            if ('jar_full', 'jar') in rows:
                assert set(rows[('jar_full', 'jar')]['diagnostic_groups']) == {'crossover', 'online'}
            online = {}
            for control in ['jar_myopic', 'jar_frozen_order']:
                if 'jar_full' not in selections or control not in selections:
                    continue
                full = selections['jar_full']
                other = selections[control]
                full_batches = [set(x['units']) for x in full['batches']]
                other_batches = [set(x['units']) for x in other['batches']]
                prefix = 0
                for a, b in zip(full_batches, other_batches):
                    if a != b:
                        break
                    prefix += 1
                online[control] = {'same_final_mask': full['mask_hash'] == other['mask_hash'],
                    'same_purchase_order': full['purchase_order'] == other['purchase_order'],
                    'same_first_batch': full_batches[0] == other_batches[0],
                    'shared_initial_batch_count': prefix,
                    'full_batches': len(full_batches), 'control_batches': len(other_batches)}
            checks.append({'dataset': key[0], 'sample_id': key[1], 'selection_seed': key[2],
                'independent_unit': provenance['independent_unit'], 'cost_total': costs[0],
                'budget_cap': task.budget_cap, 'cost_full': task.cost_full,
                'all_five_selectors_identical_cost': len(selections) == 5,
                'all_completed_selectors_identical_cost': True,
                'three_crossovers_identical_paid_payload': all((s, d) in rows for s in ['random', 'asts', 'jar_full'] for d in ['jar', 'inla']),
                'available_crossovers_identical_paid_payload': True,
                'paid_values_and_writeback_exact': True, 'all_eight_predictions_and_metrics_verified': len(rows) == 8,
                'verified_predictions': len(rows), 'completed_selectors': sorted(selections),
                'frozen_sequence_replayed_exactly': True if 'jar_frozen_order' in selections else None,
                'online_order_comparison': online})
        except Exception as exc:
            import traceback
            failures.append({'task': key, 'error': repr(exc), 'traceback': traceback.format_exc()})
    missing = sorted(set(specs) - seen)
    if missing:
        failures.append({'error': 'Missing tasks', 'tasks': missing})
    csv_rows = list(csv.DictReader((output / 'records.csv').open()))
    csv_keys = [(r['dataset'], r['sample_id'], int(r['master_seed']), r['selector'], r['decoder'])
                for r in csv_rows if r['status'] == 'completed']
    if len(csv_keys) != len(set(csv_keys)) or set(csv_keys) != unique_metric_keys:
        failures.append({'error': 'CSV keys differ from verified metric rows'})
    all_complete = results['failed'] == 0 and len(unique_metric_keys) == len(specs) * 8
    report = {'passed': not failures and all_complete, 'integrity_passed': not failures,
              'all_planned_tasks_completed': all_complete, 'output': str(output), 'expected_tasks': len(specs),
              'completed_tasks': results['completed'], 'failed_tasks': results['failed'],
              'verified_tasks': len(checks), 'expected_unique_metric_rows': len(specs) * 8,
              'verified_unique_metric_rows': len(unique_metric_keys), 'csv_rows': len(csv_rows),
              'cache_hits': [{'dataset': k[0], 'selector': k[1], 'decoder': k[2], 'count': n}
                             for k, n in sorted(cache_hits.items())],
              'failures': failures, 'retained_scientific_or_runtime_failures': retained_failures,
              'missing_metric_rows': missing_metrics, 'tasks': checks,
              'scope': 'Offline artifact verification; no acquisition decisions or thresholds changed.'}
    atomic_json(report_path, report)
    print(json.dumps({k: report[k] for k in ['passed', 'completed_tasks', 'failed_tasks', 'verified_tasks', 'verified_unique_metric_rows', 'csv_rows']}))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    parser.add_argument('--report', required=True)
    args = parser.parse_args()
    raise SystemExit(verify(args.output, args.report))
