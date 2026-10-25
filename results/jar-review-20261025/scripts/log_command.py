"""Log offline preparation/analysis without changing registered experiments."""
import argparse,datetime,json,os,shlex,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--label',required=True);p.add_argument('argv',nargs=argparse.REMAINDER)
a=p.parse_args();root=a.root.resolve();argv=a.argv[1:] if a.argv[:1]==['--'] else a.argv
logs=root/'postprocess-logs';logs.mkdir(exist_ok=True)
n=len(list(logs.glob(a.label+'.*.stdout.log')));stem=logs/f'{a.label}.{n:03d}'
t=time.monotonic();started=datetime.datetime.now(datetime.timezone.utc).isoformat()
with Path(str(stem)+'.stdout.log').open('wb') as out,Path(str(stem)+'.stderr.log').open('wb') as err:r=subprocess.run(argv,stdout=out,stderr=err)
row=dict(label=a.label,argv=argv,shell_command=shlex.join(argv),cwd=os.getcwd(),started_utc=started,
    finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),seconds=time.monotonic()-t,exit_code=r.returncode,
    stdout=str(stem)+'.stdout.log',stderr=str(stem)+'.stderr.log')
after_queue=(root/'queue_status.json').exists() and json.loads((root/'queue_status.json').read_text())['status']=='completed'
command_file='postrun-commands.jsonl' if after_queue else 'postprocess-commands.jsonl'
with (root/command_file).open('a') as f:f.write(json.dumps(row,sort_keys=True)+'\n')
print(json.dumps(row),flush=True)
raise SystemExit(r.returncode)
