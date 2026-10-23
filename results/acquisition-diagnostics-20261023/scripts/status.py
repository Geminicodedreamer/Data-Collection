#!/usr/bin/env python
"""Read-only progress snapshot for the independent diagnostic runs."""
import datetime
import json
from pathlib import Path
import subprocess

root = Path('/data4/ybwang/jar-diagnostics-20261023')
schedule = json.loads((root / 'formal_schedule.json').read_text())
controller = json.loads((root / 'formal_controller_status.json').read_text())
totals = dict(completed=0, failed=0, rows=0, cache_hits=0)
jobs = []
for job in schedule['jobs']:
    state = controller['jobs'][job['name']]
    p = Path(job['output']) / 'results.json'
    results = json.loads(p.read_text()) if p.exists() else dict(completed=0, failed=0, results=[])
    nrows = sum(len(t['rows']) for t in results['results'])
    hits = sum(bool(r.get('reused_from')) for t in results['results'] for r in t['rows'])
    for name, value in [('completed', results['completed']), ('failed', results['failed']), ('rows', nrows), ('cache_hits', hits)]:
        totals[name] += value
    log = root / 'logs' / ('formal_' + job['name'] + '.log')
    recent = log.read_text(errors='replace').splitlines() if log.exists() else []
    last_task = next((l for l in reversed(recent) if l.startswith('[')), '')
    if state['state'] != 'pending':
        jobs.append(dict(name=job['name'], gpu=job['gpu'], state=state['state'], completed=results['completed'],
                         failed=results['failed'], total=job['tasks'], current=last_task))
print(json.dumps(dict(time=datetime.datetime.now().isoformat(), total_tasks=138, expected_rows=1104, **totals, jobs=jobs), indent=2))
processes = subprocess.check_output(['ps', '-u', 'ybwang', '-o', 'pid,ppid,etime,args'], text=True)
lines = [l for l in processes.splitlines() if '/inla_worker.R ' in l or '/inla.mkl ' in l]
if lines:
    with (root / 'provenance/live_inla_processes.log').open('a') as f:
        f.write(datetime.datetime.now().isoformat() + '\n' + '\n'.join(lines) + '\n')
