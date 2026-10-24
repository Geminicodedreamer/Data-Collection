"""Read-only identity, preservation, timing and completeness inventory."""
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, os.environ['JAR_V3_REPO'])
from collectbench.data import SparseDataset
from collectbench.development import partition_training
from collectbench.utils import digest, file_hash, read_json, source_identity

root = Path(os.environ['JAR_V3_ROOT'])
manifest = read_json(root / 'pilot.json')
environment = read_json(root / 'provenance/environment.json')
assert source_identity() == environment['source']
assert not subprocess.check_output(['git', 'status', '--porcelain'], text=True).strip()
preservation = read_json(root / 'provenance/preservation_before.json')
for name, expected in preservation['modified_files_sha256'].items():
    assert file_hash(Path(preservation['original_worktree']) / name) == expected
for name, expected in preservation['old_smoke_sha256'].items():
    assert file_hash(Path(preservation['old_artifacts']) / name) == expected
assert file_hash(Path(preservation['old_artifacts']) / 'smoke/manifest_identity.json') == preservation['old_smoke_identity_sha256']
inputs = []
seen = set()
for spec in manifest['tasks']:
    if spec['dataset'] in seen:
        continue
    seen.add(spec['dataset'])
    checkpoint = Path(spec['jar_checkpoint'])
    metadata = read_json(str(checkpoint) + '.json')
    assert file_hash(checkpoint) == spec['jar_checkpoint_hash']
    assert digest({k: v for k, v in metadata.items() if k != 'checkpoint_hash'}) == spec['jar_metadata_hash']
    dataset = SparseDataset(spec['dataset'], 'train' if spec['split'] == 'train_nested' else 'val', spec['data_root'], spec['layout'])
    if spec['split'] == 'train_nested':
        _, dataset.records = partition_training(dataset.records)
        dataset.by_id = {r['sample_id']: r for r in dataset.records}
    identity = dataset.identity(full_hashes=True)
    assert identity == spec['provenance']['expected_data_identity']
    samples = manifest['validation_panel'][spec['dataset']]['ids']
    assert set(samples) <= set(dataset.by_id)
    inputs.append(dict(dataset=spec['dataset'], split=spec['split'], samples=samples,
        checkpoint=str(checkpoint), checkpoint_sha256=file_hash(checkpoint),
        sidecar_sha256=file_hash(str(checkpoint) + '.json'), inference_metadata_digest=spec['jar_metadata_hash'],
        data_identity=identity, thresholds=spec['thresholds'], identities_match=True))
for name, expected in manifest['source_files'].items():
    assert file_hash(Path('results') / name) == expected
inventory = dict(status='passed', source=source_identity(), worktree_clean=True,
    original_modified_files_preserved=True, old_smoke_files_and_identities_preserved=True,
    configuration_sha256=manifest['source_files'], path_maps=[], data_root_override=None, inputs=inputs)
(root / 'provenance/postrun_input_audit.json').write_text(json.dumps(inventory, indent=2) + '\n')
counts, failures = {}, []
for phase in ('smoke', 'pilot'):
    tasks = read_json(root / phase / 'results.json')['results']
    probes = read_json(root / phase / 'matched_state_probes/results.json')['results']
    rows = [row for task in tasks for row in task['rows']]
    states = [state for task in probes for state in task['states']]
    actions = [action for state in states for action in state.get('actions', [])]
    counts[phase] = dict(trajectory_tasks_completed=sum(t['status'] == 'completed' for t in tasks),
        trajectory_tasks_failed=sum(t['status'] != 'completed' for t in tasks),
        trajectories_completed=sum(r['status'] == 'completed' for r in rows),
        trajectories_failed=sum(r['status'] != 'completed' for r in rows),
        probe_tasks_completed=sum(t['status'] == 'completed' for t in probes),
        probe_tasks_failed=sum(t['status'] != 'completed' for t in probes),
        states_completed=sum(s['status'] == 'completed' for s in states),
        states_failed=sum(s['status'] != 'completed' for s in states),
        actions_completed=sum(a['status'] == 'completed' for a in actions),
        actions_failed=sum(a['status'] != 'completed' for a in actions),
        verification=read_json(root / phase / 'verification.json'))
    for kind, records in (('trajectory_task',tasks),('trajectory',rows),('probe_task',probes),('probe_state',states),('probe_action',actions)):
        failures += [dict(phase=phase, kind=kind, record=r) for r in records if r['status'] not in ('completed',)]
    for path in (root / phase).rglob('identity.json'):
        assert read_json(path)['device'] == 'cuda:0'
    assert read_json(root / phase / 'manifest_identity.json')['environment'] == read_json(root / (phase + '-preflight.json'))['runtime']
attempts = [p for phase in ('smoke','pilot') for p in (root / phase).rglob('attempt-*') if p.is_dir()]
assert all(p.name == 'attempt-0001' for p in attempts)
status = dict(status='completed' if not failures else 'completed_with_failures',
    code_commit=environment['source']['source_commit'], code_hash=environment['source']['code_hash'],
    counts=counts, pilot_expected_trajectories=504, no_experimental_retries=True,
    all_attempts='attempt-0001', attempt_directory_count=len(attempts),
    smoke_comparison='all nine original evidence arrays exactly equal; masks/NMAE/rho unchanged',
    no_old_identity_or_prediction_reuse=True, old_results_preserved=True,
    thresholds_changed=False, test_records_evaluated=0, shared_environment_modified=False,
    dependency_resolver_notes='Local pinned install returned 0. pip reported pre-existing conflicts with unused inherited OpenCV/CuPy NumPy requirements and vLLM/xgrammar; their packages were not changed.',
    caching='Frozen weights, per-module model/data caches and task/state inference caches reused in-process. Duplicate probe batches share an evaluated prediction only within the same frozen state. No old experiment result reused; cache hit counts not instrumented.')
(root / 'run_status.json').write_text(json.dumps(status, indent=2) + '\n')
(root / 'FAILURES.json').write_text(json.dumps(dict(failures=failures, unique_failure_records=len(failures)), indent=2) + '\n')
labels = ['install-dependencies','environment','smoke-build','smoke-preflight','smoke-run','smoke-report','smoke-gate',
          'pilot-build','pilot-preflight','pilot-run','pilot-verify','pilot-report']
commands = [read_json(root / 'provenance' / (label + '.command.json')) for label in labels]
timing = dict(command_seconds={c['label']: c['elapsed_seconds'] for c in commands},
    active_command_seconds=sum(c['elapsed_seconds'] for c in commands),
    install_started_at=commands[0]['started_at'], pilot_report_finished_at=commands[-1]['finished_at'],
    install_to_pilot_report_wall_seconds=(datetime.datetime.fromisoformat(commands[-1]['finished_at']) -
        datetime.datetime.fromisoformat(commands[0]['started_at'])).total_seconds(),
    gpu=environment['gpu'], physical_gpu=1, gpu_uuid=environment['gpu_uuid'], device='cuda:0',
    per_dataset={}, note='Wall-clock command times include CPU scheduling and prior linear algebra; not GPU kernel time.')
for task in read_json(root / 'pilot/results.json')['results']:
    item = timing['per_dataset'].setdefault(task['dataset'], dict(trajectory_execution_seconds=0., completed_trajectories=0))
    for row in task['rows']:
        if row['status'] == 'completed':
            item['trajectory_execution_seconds'] += row['execution_seconds']
            item['completed_trajectories'] += 1
(root / 'timing.json').write_text(json.dumps(timing, indent=2) + '\n')
print(json.dumps(dict(status=status['status'], counts=counts, input_datasets=len(inputs),
    old_evidence_preserved=True, command_seconds=timing['command_seconds']), indent=2))
