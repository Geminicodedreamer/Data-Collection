"""Require nonempty verified replay and compare all nine new/old trajectories."""
import json
import os
from pathlib import Path

import numpy as np

root = Path(os.environ['JAR_V3_ROOT'])
old = Path('/data4/ybwang/Data-Collection-selection-v3-20261024/artifacts/jar-selection-value-v3/smoke')
new = root / 'smoke'
read = lambda path: json.loads(path.read_text())
verification = read(new / 'verification.json')
assert verification['status'] == 'verified' and verification['verified_trajectories'] == 9
probe_verification = verification['matched_state_probes']
assert probe_verification['status'] == 'verified'
assert probe_verification['verified_states'] > 0 and probe_verification['verified_actions'] > 0
summary = read(new / 'report/matched_state_summary.json')
assert summary['source_rows'] and any(g['source_count'] > 0 for g in summary['groups'])
assert '| movement_rss |' in (new / 'report/MATCHED_STATE_REPORT.md').read_text()
assert read(new / 'manifest.json') == read(old / 'manifest.json')
old_task, new_task = [read(folder / 'results.json')['results'][0] for folder in (old, new)]
assert (old_task['dataset'], old_task['sample_id'], old_task['master_seed']) == (
    new_task['dataset'], new_task['sample_id'], new_task['master_seed'])
old_rows, new_rows = [{row['selector']: row for row in task['rows']} for task in (old_task, new_task)]
assert old_rows.keys() == new_rows.keys() and len(new_rows) == 9
rows = []
for arm in new_rows:
    before, after = old_rows[arm], new_rows[arm]
    previous = next(old.glob('movement_rss/*/budget-0.4/' + arm + '/metrics.json'))
    current = next(new.glob('movement_rss/*/budget-0.4/' + arm + '/metrics.json'))
    previous_metrics, current_metrics = read(previous), read(current)
    with np.load(previous.parent / previous_metrics['evidence_file'], allow_pickle=False) as p, np.load(current.parent / current_metrics['evidence_file'], allow_pickle=False) as q:
        assert set(p.files) == set(q.files)
        masks_equal = np.array_equal(p['masks'], q['masks']) and np.array_equal(p['purchased'], q['purchased'])
        all_arrays_exact = all(np.array_equal(p[name], q[name], equal_nan=True) if p[name].dtype.kind in 'fc'
                              else np.array_equal(p[name], q[name]) for name in p.files)
        prediction_diff = float(np.max(np.abs(p['predictions'] - q['predictions'])))
    deltas = {name: after[name] - before[name] for name in ('fixed_nmae', 'rho', 'cost_total')}
    metrics_close = all(np.isclose(after[name], before[name], atol=1e-10, rtol=1e-8) for name in deltas)
    prefixes_equal = all(np.isclose(a['metrics']['fixed_nmae'], b['metrics']['fixed_nmae'], atol=1e-10, rtol=1e-8)
        and np.isclose(a['metrics']['rho'], b['metrics']['rho'], atol=1e-10, rtol=1e-8)
        for a,b in zip(previous_metrics['steps'], current_metrics['steps']))
    assert len(previous_metrics['steps']) == len(current_metrics['steps'])
    rows.append(dict(selector=arm, all_paid_masks_exact=masks_equal, all_evidence_arrays_exact=all_arrays_exact,
        prediction_max_abs_difference=prediction_diff, every_prefix_metrics_within_tolerance=prefixes_equal,
        final_metrics_within_tolerance=metrics_close, old_nmae=before['fixed_nmae'], new_nmae=after['fixed_nmae'],
        old_rho=before['rho'], new_rho=after['rho'], deltas=deltas))
comparison = dict(status='passed' if all(row['all_paid_masks_exact'] and row['final_metrics_within_tolerance']
    and row['every_prefix_metrics_within_tolerance'] for row in rows) else 'requires_investigation',
    old_code_commit='c6c0971d12ea0ac32dd0fe159f6b8b1e036cbd2d',
    old_result_commit='03a2832eeeefc2336e217463a5e9d76e27ccef74',
    new_code_commit='929cdaaf3230c66a784ff855b557474ed6ddd667', manifest_identical=True,
    numerical_tolerance=dict(atol=1e-10, rtol=1e-8), rows=rows,
    old_evidence_read_only=True, old_predictions_or_identities_reused=False)
(root / 'smoke_comparison.json').write_text(json.dumps(comparison, indent=2) + '\n')
assert comparison['status'] == 'passed', 'Investigate old/new smoke differences before pilot'
gate = dict(status='passed', verification=verification, matched_report_nonempty=True,
    old_smoke_comparison=comparison['status'], all_nine_evidence_arrays_exact=all(r['all_evidence_arrays_exact'] for r in rows))
(root / 'smoke_gate.json').write_text(json.dumps(gate, indent=2) + '\n')
print(json.dumps(gate, indent=2))
