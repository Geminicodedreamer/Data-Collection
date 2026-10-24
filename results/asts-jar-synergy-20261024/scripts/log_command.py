"""Record exact offline commands without changing experiment identity."""
import argparse
import datetime
import json
import os
import shlex
import subprocess
import time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--root',type=Path,required=True)
p.add_argument('--label',required=True)
p.add_argument('argv',nargs=argparse.REMAINDER)
a=p.parse_args()
argv=a.argv[1:] if a.argv[:1]==['--'] else a.argv
assert argv
root=a.root.resolve()
count=len(list((root/'logs').glob(a.label+'.*.stdout.log')))+1
stem=root/'logs'/f'{a.label}.{count:03d}'
started=datetime.datetime.now(datetime.timezone.utc).isoformat()
tick=time.monotonic()
with Path(str(stem)+'.stdout.log').open('wb') as stdout,Path(str(stem)+'.stderr.log').open('wb') as stderr:
    result=subprocess.run(argv,stdout=stdout,stderr=stderr)
row=dict(label=a.label,argv=argv,shell_command=shlex.join(argv),cwd=os.getcwd(),
    started_utc=started,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    elapsed_seconds=time.monotonic()-tick,exit_code=result.returncode,
    stdout=str(stem)+'.stdout.log',stderr=str(stem)+'.stderr.log')
with (root/'postprocess-commands.jsonl').open('a') as f:f.write(json.dumps(row,sort_keys=True)+'\n')
print(json.dumps(row,sort_keys=True),flush=True)
raise SystemExit(result.returncode)
