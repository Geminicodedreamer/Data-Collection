#!/usr/bin/env python
"""Partition the already generated panel without changing a task specification."""
import copy
import json
from pathlib import Path
import sys
sys.path.insert(0, '/data4/ybwang/Data-Collection')
from collectbench.utils import atomic_json, digest, file_hash

root = Path('/data4/ybwang/jar-diagnostics-20261023')
manifest = json.loads((root / 'manifest.json').read_text())
directory = root / 'formal_manifests'
directory.mkdir(exist_ok=True)
specs = {}
smoke_results = json.loads((root / 'smoke_r2/results.json').read_text())
timing = {t['dataset']: sum(r.get('decoding_seconds') or 0 for r in t['rows'] if r.get('decoder') == 'inla') / 3
          for t in smoke_results['results']}
for dataset in dict.fromkeys(t['dataset'] for t in manifest['tasks']):
    tasks = [t for t in manifest['tasks'] if t['dataset'] == dataset]
    sample_ids = sorted({t['sample_id'] for t in tasks})
    # Keep every source record's three seeds together to preserve INLA reuse.
    chunk_size = 6 if dataset == 'har' else (1 if dataset == 'seoul_bike' else 2)
    chunks = [sample_ids[i:i + chunk_size] for i in range(0, len(sample_ids), chunk_size)]
    for index, samples in enumerate(chunks):
        name = dataset + (f'_{index + 1}' if len(chunks) > 1 else '')
        subset = copy.deepcopy(manifest)
        subset['tasks'] = [t for t in tasks if t['sample_id'] in samples]
        subset['expected_task_count'] = len(subset['tasks'])
        subset['partition'] = {'parent_manifest_sha256': file_hash(root / 'manifest.json'),
                               'name': name, 'source_records': samples,
                               'task_specifications_unchanged': True}
        target = directory / (name + '.json')
        if target.exists():
            assert json.loads(target.read_text()) == subset
        atomic_json(target, subset)
        specs[name] = {'name': name, 'manifest': str(target), 'output': str(root / 'formal_parts' / name),
                       'tasks': len(subset['tasks']), 'source_records': len(samples),
                       'manifest_sha256': file_hash(target),
                       'scheduling_estimate_seconds': timing[dataset] * len(samples) * 7}
all_original = [digest(t) for t in manifest['tasks']]
all_shards = [digest(t) for s in specs.values() for t in json.loads(Path(s['manifest']).read_text())['tasks']]
assert len(all_shards) == len(set(all_shards)) == 138
assert sorted(all_original) == sorted(all_shards)
ordered = sorted(specs.values(), key=lambda s: -s['scheduling_estimate_seconds'])
loads = [0., 0.]
jobs = []
for item in ordered:
    gpu = min(range(2), key=lambda g: loads[g])
    jobs.append(dict(item, gpu=gpu))
    loads[gpu] += item['scheduling_estimate_seconds']
atomic_json(root / 'formal_schedule.json', {'jobs': jobs, 'max_workers_per_gpu': 3,
    'physical_gpus': [0, 1], 'task_count': 138, 'unique_source_records': 46,
    'expected_unique_metric_rows': 1104, 'same_source_record_seeds_kept_together': True,
    'all_tasks_exact_copies_of_parent_manifest': True,
    'scheduling_basis': 'Smoke INLA time only; no metric-dependent partitioning or configuration changes.'})
print(json.dumps({'shards': len(jobs), 'tasks': len(all_shards), 'expected_rows': len(all_shards) * 8}))
