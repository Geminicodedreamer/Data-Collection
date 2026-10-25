"""Logged reviewer experiment queue; every smoke gate precedes full inference."""
from __future__ import annotations
import argparse
import datetime
import os
from pathlib import Path
import subprocess
import sys
import time

from collectbench.utils import atomic_json,digest,environment,file_hash,read_json,source_identity

ROOT=Path(__file__).resolve().parents[1]


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--study-root',required=True);p.add_argument('--data-root')
    p.add_argument('--output',required=True);p.add_argument('--device',default='cuda:0')
    p.add_argument('--stage',choices=['statistics','smoke','all'],default='all')
    p.add_argument('--skip-deep',action='store_true',help='Explicit P0/P1-only run; recorded as omitted deep controls')
    p.add_argument('--resume',action='store_true')
    a=p.parse_args(argv);out=Path(a.output).resolve();out.mkdir(parents=True,exist_ok=True)
    study=Path(a.study_root).resolve();data=Path(a.data_root).resolve() if a.data_root else study/'inputs/datasets'
    registration=dict(source=source_identity(),runner_files={str(x.relative_to(ROOT)):file_hash(x) for x in
        sorted((ROOT/'server').glob('*review*.py'))},runtime=environment(),study_root=str(study),data_root=str(data),
        device=a.device,stage=a.stage,skip_deep=a.skip_deep,
        thread_environment={k:os.environ.get(k) for k in ['CUDA_VISIBLE_DEVICES','OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','PYTHONHASHSEED']})
    if (out/'queue_registration.json').exists():
        if not a.resume or digest(read_json(out/'queue_registration.json'))!=digest(registration):
            raise ValueError('Resume requires identical code, runtime, arguments, and output directory')
    atomic_json(out/'queue_registration.json',registration);(out/'logs').mkdir(exist_ok=True)
    commands=[]
    def run(label,args):
        log=out/'logs'/f'{label}.{len(list((out/"logs").glob(label+".*.stdout.log"))):03d}'
        started=time.perf_counter();print('START '+label,flush=True)
        with Path(str(log)+'.stdout.log').open('wb') as stdout,Path(str(log)+'.stderr.log').open('wb') as stderr:
            r=subprocess.run([sys.executable,*args],cwd=ROOT,stdout=stdout,stderr=stderr)
        row=dict(label=label,argv=[sys.executable,*args],exit_code=r.returncode,seconds=time.perf_counter()-started,
            finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),stdout=str(log)+'.stdout.log',stderr=str(log)+'.stderr.log')
        commands.append(row);atomic_json(out/'queue_status.json',dict(status='running' if r.returncode==0 else 'failed',commands=commands))
        if r.returncode:raise RuntimeError(f'{label} failed; preserve logs and stop before dependent full runs')
        print('PASS '+label,flush=True)
    run('statistics',['-m','server.review_statistics','--study-root',str(study),'--output',str(out/'statistics')])
    if a.stage!='statistics':
        if not a.device.startswith('cuda'):raise ValueError('Server queue requires explicit CUDA; individual test CLIs support CPU')
        run('cuda-check',['-c',"import sys,torch; assert torch.cuda.is_available(); print(torch.__version__,torch.version.cuda,torch.cuda.get_device_name(0)); print(torch.ones(1,device=sys.argv[1]))",a.device])
        run('tests',['-m','pytest','tests/collection/test_review_decoders.py','tests/collection/test_review_deep_decoders.py',
            'tests/collection/test_review_statistics.py','tests/collection/test_review_selection.py','tests/collection/test_review_pipeline.py','-q'])
        common=['--study-root',str(study),'--data-root',str(data),'--device',a.device]
        resume=['--resume'] if a.resume else []
        def suite(module,label,profile,extra=()):
            args=['-m',module,*common,'--output',str(out/label),'--profile',profile,*extra,*resume]
            run(label,args)
            run(label+'-verify',['-m',module,'--study-root',str(study),'--output',str(out/label),'--verify-only'])
        suite('server.review_external_decoders','external-smoke','smoke')
        suite('server.review_selection','selection-smoke','smoke')
        if not a.skip_deep:suite('server.review_external_decoders','deep-smoke','smoke',['--methods','gain','brits'])
        if a.stage=='all':
            suite('server.review_external_decoders','external-full','full')
            suite('server.review_selection','selection-full','full')
            if not a.skip_deep:
                for seed in [0,1,2]:suite('server.review_external_decoders',f'deep-full-s{seed}','full',['--methods','gain','brits','--fit-seed',str(seed)])
    atomic_json(out/'queue_status.json',dict(status='completed',commands=commands,deep_omitted=a.skip_deep))
    atomic_json(out/'SHA256SUMS.json',{str(f.relative_to(out)):file_hash(f) for f in sorted(out.rglob('*')) if f.is_file() and f.name!='SHA256SUMS.json'})
    return 0


if __name__=='__main__':raise SystemExit(main())
