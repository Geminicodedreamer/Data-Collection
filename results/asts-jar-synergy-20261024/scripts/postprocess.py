"""Log exact offline commands, checks, time and return status."""
import argparse,datetime,json,os,shlex,subprocess,sys,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args();root=a.root.resolve()
for name in ('audit_training','cache_audit','analyze','audit'):
 argv=[sys.executable,str(root/'scripts'/f'{name}.py'),'--root',str(root)];started=datetime.datetime.now(datetime.timezone.utc).isoformat();t=time.monotonic()
 with (root/'logs'/f'{name}.stdout.log').open('wb') as out,(root/'logs'/f'{name}.stderr.log').open('wb') as err:r=subprocess.run(argv,stdout=out,stderr=err)
 row=dict(label=name,argv=argv,shell_command=shlex.join(argv),cwd=os.getcwd(),started_utc=started,elapsed_seconds=time.monotonic()-t,exit_code=r.returncode)
 with (root/'postprocess-commands.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
 print(json.dumps(row),flush=True)
 if r.returncode:raise SystemExit(r.returncode)
