#!/usr/bin/env python
"""Run disjoint manifests in tmux, preserving every process exit and output."""
import datetime
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
sys.path.insert(0, '/data4/ybwang/Data-Collection')
from collectbench.utils import atomic_json, file_hash, source_identity

ROOT = Path('/data4/ybwang/jar-diagnostics-20261023')
REPO = Path('/data4/ybwang/Data-Collection')
PYTHON = '/data4/ltfeng/qmix/venv/bin/python'


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def main():
    gate = json.loads((ROOT / 'smoke_verification.json').read_text())
    assert gate['passed'] and gate['completed_tasks'] == 7 and gate['verified_unique_metric_rows'] == 56
    assert int((ROOT / 'logs/smoke_r2.exitcode').read_text()) == 0
    assert int((ROOT / 'logs/tests_cuda.exitcode').read_text()) == 0
    assert int((ROOT / 'logs/preflight_r2.exitcode').read_text()) == 0
    version = json.loads((ROOT / 'provenance/code_version.json').read_text())
    assert source_identity() == version['source']
    schedule = json.loads((ROOT / 'formal_schedule.json').read_text())
    state_path = ROOT / 'formal_controller_status.json'
    previous = json.loads(state_path.read_text()) if state_path.exists() else {}
    states = previous.get('jobs', {})
    waiting = []
    for job in schedule['jobs']:
        assert file_hash(job['manifest']) == job['manifest_sha256']
        saved = states.get(job['name'])
        if saved and saved.get('state') == 'finished':
            continue
        if saved and saved.get('state') == 'running':
            try:
                os.kill(saved['pid'], 0)
            except ProcessLookupError:
                pass
            else:
                raise RuntimeError(f"Prior worker {saved['pid']} still exists; refusing duplicate writer")
        waiting.append(job)
    active = {}
    for job in schedule['jobs']:
        states.setdefault(job['name'], dict(job, state='pending'))

    def save():
        atomic_json(state_path, {'updated_at': now(), 'source': source_identity(), 'jobs': states,
            'finished': sum(s['state'] == 'finished' for s in states.values()),
            'failed_processes': sum(s.get('exitcode', 0) != 0 for s in states.values() if s['state'] == 'finished')})

    save()
    while waiting or active:
        for job in waiting[:]:
            used = sum(item['job']['gpu'] == job['gpu'] for item in active.values())
            if used >= schedule['max_workers_per_gpu']:
                continue
            env = os.environ.copy()
            env['CUDA_VISIBLE_DEVICES'] = str(job['gpu'])
            command = [PYTHON, '-m', 'collectbench.acquisition_diagnostics', '--manifest', job['manifest'],
                       '--output', job['output'], '--device', 'cuda', '--resume']
            log_path = ROOT / 'logs' / ('formal_' + job['name'] + '.log')
            handle = log_path.open('a')
            handle.write('\n' + now() + ' command=' + json.dumps(command) + '\n')
            handle.flush()
            process = subprocess.Popen(command, cwd=REPO, env=env, stdout=handle, stderr=subprocess.STDOUT,
                                       start_new_session=True)
            states[job['name']] = dict(job, state='running', pid=process.pid, started_at=now(),
                                      command=command, log=str(log_path), resume=True)
            active[job['name']] = dict(job=job, process=process, handle=handle)
            waiting.remove(job)
            print(now(), 'launched', job['name'], 'GPU', job['gpu'], 'pid', process.pid, flush=True)
            save()
        for name, item in list(active.items()):
            code = item['process'].poll()
            if code is None:
                continue
            item['handle'].close()
            states[name].update(state='finished', exitcode=code, finished_at=now())
            (ROOT / 'logs' / ('formal_' + name + '.exitcode')).write_text(str(code) + '\n')
            print(now(), 'finished', name, 'exit', code, flush=True)
            del active[name]
            save()
        if active:
            time.sleep(5)
    save()
    aggregate = subprocess.run([PYTHON, str(ROOT / 'scripts/aggregate_results.py')], cwd=REPO)
    if aggregate.returncode:
        return aggregate.returncode
    verified = subprocess.run([PYTHON, str(ROOT / 'scripts/verify_outputs.py'), '--output', str(ROOT / 'full'),
                               '--report', str(ROOT / 'full_verification.json')], cwd=REPO)
    analysis = subprocess.run([PYTHON, str(ROOT / 'scripts/analyze_results.py')], cwd=REPO)
    return verified.returncode or analysis.returncode or (1 if any(s.get('exitcode', 0) for s in states.values()) else 0)


if __name__ == '__main__':
    raise SystemExit(main())
