#!/usr/bin/env python
"""Record exact argv, runtime and unmodified output for a single command."""
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import time

root = Path(os.environ['JAR_ACTION_ROOT'])
label, *command = sys.argv[1:]
assert command and '/' not in label
entry = dict(label=label, argv=command, cwd=os.getcwd(),
    started_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    environment={k: os.environ.get(k) for k in ['CUDA_VISIBLE_DEVICES','PYTHONNOUSERSITE','PYTHONHASHSEED',
        'OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS','TMPDIR','XDG_CACHE_HOME','TORCH_HOME']})
start=time.monotonic()
with (root/(label+'.log')).open('ab') as log:
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    entry['pid']=process.pid
    (root/'provenance'/(label+'.running.json')).write_text(json.dumps(entry,indent=2)+'\n')
    for line in iter(process.stdout.readline,b''):
        log.write(line); log.flush()
        sys.stdout.buffer.write(line); sys.stdout.buffer.flush()
    code=process.wait()
entry.update(exitcode=code, elapsed_seconds=time.monotonic()-start,
    finished_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
(root/(label+'.exitcode')).write_text(str(code)+'\n')
(root/'provenance'/(label+'.command.json')).write_text(json.dumps(entry,indent=2)+'\n')
with (root/'provenance/commands.jsonl').open('a') as f:f.write(json.dumps(entry)+'\n')
(root/'provenance'/(label+'.running.json')).unlink()
raise SystemExit(code)
