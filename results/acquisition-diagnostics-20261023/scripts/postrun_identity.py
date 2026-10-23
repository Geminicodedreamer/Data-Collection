#!/usr/bin/env python
"""Recheck frozen inputs after every formal worker has exited."""
import datetime
import json
from pathlib import Path
import subprocess
import sys

import numpy
import scipy
import torch

REPO = Path('/data4/ybwang/Data-Collection')
ROOT = Path('/data4/ybwang/jar-diagnostics-20261023')
sys.path.insert(0, str(REPO))
from collectbench.data import SparseDataset
from collectbench.utils import atomic_json, file_hash, source_identity


def main():
    states = json.loads((ROOT / 'formal_controller_status.json').read_text())['jobs']
    assert len(states) == 19 and all(j['state'] == 'finished' for j in states.values())
    version = json.loads((ROOT / 'provenance/code_version.json').read_text())
    inventory = json.loads((ROOT / 'artifact_inventory.json').read_text())
    manifest = json.loads((ROOT / 'manifest.json').read_text())
    checks = []

    def check(name, actual, expected):
        checks.append(dict(name=name, matches=actual == expected, actual=actual, expected=expected))

    check('source_identity', source_identity(), version['source'])
    check('manifest_sha256', file_hash(ROOT / 'manifest.json'), version['manifest_sha256'])
    check('branch', subprocess.check_output(['git', 'branch', '--show-current'], cwd=REPO, text=True).strip(), 'main')
    check('origin_main', subprocess.check_output(['git', 'rev-parse', 'origin/main'], cwd=REPO, text=True).strip(), version['origin_main'])
    check('source_and_paper_diff', subprocess.check_output(['git', 'diff', 'HEAD', '--name-only', '--',
          'collectbench', 'methods', 'baselines', 'experiments/collection', 'server', 'tests', 'paper'], cwd=REPO, text=True).strip(), '')
    for name, expected in manifest['source_files'].items():
        check('frozen_manifest_input:' + name, file_hash(REPO / 'results' / name), expected)
    data = []
    for item in inventory['datasets']:
        dataset = item['dataset']
        source = SparseDataset(dataset, 'train', item['data_root'])
        identity = source.identity(full_hashes=True)
        check('data_identity:' + dataset, identity, item['expected_data_identity'])
        data.append(dict(dataset=dataset, data_hash=identity['data_hash'], files=len(identity['files'])))
        for kind, artifact in item['artifacts'].items():
            check(f'{dataset}:{kind}:checkpoint', file_hash(artifact['path']), artifact['checkpoint_sha256'])
            check(f'{dataset}:{kind}:sidecar', file_hash(artifact['sidecar_path']), artifact['sidecar_sha256'])
    repair = json.loads((ROOT / 'provenance/inla_dependency_repair.json').read_text())
    check('INLA_native_binary', file_hash(repair['installed_native_binary_path']), repair['installed_native_binary_sha256'])
    check('INLA_public_dependency', file_hash(repair['dependency_path']), repair['dependency_sha256'])
    report = dict(passed=all(c['matches'] for c in checks), checked_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        source=source_identity(), checks=checks, datasets=data,
        actual_loaded_python_modules={m.__name__: dict(version=m.__version__, path=m.__file__) for m in [numpy, scipy, torch]},
        worktree_status=subprocess.check_output(['git', 'status', '--porcelain'], cwd=REPO, text=True).splitlines(),
        note='Read-only post-run verification. Original model and data files, frozen thresholds, algorithm and paper sources were not modified.')
    atomic_json(ROOT / 'provenance/postrun_identity.json', report)
    print(json.dumps(dict(passed=report['passed'], checks=len(checks), mismatches=[c['name'] for c in checks if not c['matches']], datasets=data)))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
