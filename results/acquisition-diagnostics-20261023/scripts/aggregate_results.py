#!/usr/bin/env python
"""Combine disjoint runs; retain original task directories and failed rows."""
import csv
import json
from pathlib import Path
import sys
sys.path.insert(0, '/data4/ybwang/Data-Collection')
from collectbench.utils import atomic_json, file_hash, digest

root = Path('/data4/ybwang/jar-diagnostics-20261023')
manifest = json.loads((root / 'manifest.json').read_text())
schedule = json.loads((root / 'formal_schedule.json').read_text())
expected = [(s['dataset'], s['sample_id'], s['master_seed']) for s in manifest['tasks']]
by_key, files, csv_rows, fields = {}, [], [], None
for job in schedule['jobs']:
    output = Path(job['output'])
    p = output / 'results.json'
    result = json.loads(p.read_text())
    for task in result['results']:
        key = task['dataset'], task['sample_id'], task['master_seed']
        assert key not in by_key, key
        by_key[key] = task
    with (output / 'records.csv').open() as f:
        reader = csv.DictReader(f)
        if fields is None:
            fields = reader.fieldnames
        assert reader.fieldnames == fields
        csv_rows.extend(reader)
    files.append({'name': job['name'], 'physical_gpu': job['gpu'], 'output': str(output),
        'manifest_sha256': file_hash(job['manifest']), 'results_sha256': file_hash(p),
        'records_csv_sha256': file_hash(output / 'records.csv'),
        'identity': json.loads((output / 'manifest_identity.json').read_text())})
assert set(by_key) == set(expected), (set(expected) - set(by_key), set(by_key) - set(expected))
unique = [(r['dataset'], r['sample_id'], int(r['master_seed']), r['selector'], r['decoder']) for r in csv_rows]
assert len(unique) == len(set(unique))
order = {k: i for i, k in enumerate(expected)}
csv_rows.sort(key=lambda r: (order[(r['dataset'], r['sample_id'], int(r['master_seed']))], r['selector'], r['decoder']))
merged = [by_key[k] for k in expected]
output = root / 'full'
output.mkdir(exist_ok=True)
atomic_json(output / 'manifest.json', manifest)
atomic_json(output / 'results.json', {'schema': 'acquisition-diagnostics-v1', 'results': merged,
    'completed': sum(t['status'] == 'completed' for t in merged),
    'failed': sum(t['status'] == 'failed' for t in merged),
    'aggregation': {'kind': 'disjoint_manifest_union', 'parent_manifest_sha256': file_hash(root / 'manifest.json'),
                    'task_specs_unchanged': True, 'source_runs': files}})
atomic_json(output / 'aggregation.json', {'source_runs': files, 'tasks': len(merged), 'rows': len(csv_rows),
    'resume_command': 'bash --noprofile --norc /data4/ybwang/jar-diagnostics-20261023/scripts/run_formal.sh',
    'note': 'Aggregate only. Resume individual runs through the controller, not the aggregate directory.'})
with (output / 'records.csv').open('w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(csv_rows)
print(json.dumps({'tasks': len(merged), 'rows': len(csv_rows), 'completed': sum(t['status'] == 'completed' for t in merged)}))
