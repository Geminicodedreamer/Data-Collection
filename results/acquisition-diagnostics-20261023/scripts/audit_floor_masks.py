#!/usr/bin/env python
"""Describe saved paid-mask allocation; never recalibrate thresholds from test data."""
import csv
import json
from collections import defaultdict
from pathlib import Path
import sys

import numpy as np
sys.path.insert(0, '/data4/ybwang/Data-Collection')
from collectbench.data import SparseDataset, build_task

ROOT = Path('/data4/ybwang/jar-diagnostics-20261023')
manifest = json.loads((ROOT / 'manifest.json').read_text())
results = json.loads((ROOT / 'full/results.json').read_text())
specs = {(s['dataset'], s['sample_id'], s['master_seed']): s for s in manifest['tasks']}
sources, rows = {}, []
for result in results['results']:
    ds = result['dataset']
    if ds not in ('room_occupancy', 'metro_traffic'):
        continue
    spec = specs[(ds, result['sample_id'], result['master_seed'])]
    if ds not in sources:
        sources[ds] = SparseDataset(ds, 'test', spec['data_root'], spec['layout'])
    task, _, _ = build_task(sources[ds], spec['sample_id'], spec['thresholds'], spec['config'], spec['master_seed'])
    for selector in ['random', 'asts', 'jar_full', 'jar_myopic', 'jar_frozen_order']:
        selection = json.loads((Path(result['task_directory']) / selector / 'selection.json').read_text())
        observed = np.isin(task.target_ids, selection['purchased_target_ids'])
        for group in task.quality_contract.groups:
            if not group.name.startswith('columns_'):
                continue
            rows.append(dict(dataset=ds, sample_id=spec['sample_id'], seed=spec['master_seed'], selector=selector,
                group=group.name, epsilon=group.epsilon, floor_group=group.epsilon <= 1e-6,
                group_entries=len(group.entries), paid_entries=int(observed[group.entries].sum()),
                paid_fraction=float(observed[group.entries].mean())))
with (ROOT / 'analysis/group_paid_allocation.csv').open('w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
within = defaultdict(list)
for r in rows:
    within[(r['dataset'], r['sample_id'], r['selector'], r['group'], r['epsilon'])].append(r['paid_fraction'])
across = defaultdict(list)
for (ds, sample, selector, group, eps), values in within.items():
    assert len(values) == 3
    across[(ds, selector, group, eps)].append(float(np.mean(values)))
aggregated = [dict(dataset=ds, selector=selector, group=group, epsilon=eps, floor_group=eps <= 1e-6,
    source_records=len(values), mean_paid_fraction=float(np.mean(values)))
    for (ds, selector, group, eps), values in sorted(across.items())]
with (ROOT / 'analysis/group_paid_allocation_summary.csv').open('w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=list(aggregated[0])); writer.writeheader(); writer.writerows(aggregated)
by_task = defaultdict(list)
for r in rows:
    by_task[(r['dataset'], r['sample_id'], r['seed'], r['selector'])].append(r)
source_shares = defaultdict(list)
for (ds, sample, seed, selector), groups in by_task.items():
    source_shares[(ds, sample, selector)].append(
        sum(g['paid_entries'] for g in groups if g['floor_group']) / sum(g['paid_entries'] for g in groups))
dataset_shares = defaultdict(list)
for (ds, sample, selector), values in source_shares.items():
    dataset_shares[(ds, selector)].append(float(np.mean(values)))
shares = [dict(dataset=ds, selector=selector, source_records=len(values),
    fraction_of_paid_entries_in_floor_groups=float(np.mean(values)))
    for (ds, selector), values in sorted(dataset_shares.items())]
with (ROOT / 'analysis/floor_group_budget_share.csv').open('w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=list(shares[0])); writer.writeheader(); writer.writerows(shares)
print(json.dumps(dict(group_allocations=[r for r in aggregated if r['floor_group']], floor_budget_shares=shares)))
