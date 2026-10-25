"""Self-contained evidence archive with independent verification before upload."""
import argparse,datetime,json,os,shutil,subprocess,sys,tarfile,time
from pathlib import Path
from common import read,save,sha
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--study',type=Path,required=True)
p.add_argument('--target',type=Path,required=True);p.add_argument('--restore',type=Path,required=True);a=p.parse_args()
root,study,target,restore=[p.resolve() for p in (a.root,a.study,a.target,a.restore)]
assert read(root/'queue_status.json')['status']=='completed'
assert read(root/'summary.json')['status']=='completed'
target.mkdir(parents=True,exist_ok=False);pub=target/'publication';pub.mkdir()
start=time.monotonic()
save(pub/'publish-command.json',dict(argv=[sys.executable]+sys.argv,cwd=os.getcwd(),
    started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    environment={k:os.environ.get(k) for k in ['PYTHONPATH','PYTHONNOUSERSITE','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS']}))
before=read(root/'bootstrap/input-tree-before.json')
after={str(p.relative_to(study)):sha(p) for p in sorted(study.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}
assert before==after, 'Original study changed'
save(pub/'original-input-unchanged.json',dict(status='passed',files=len(before),all_bytes_identical=True,
    source_result_commit='241cdbb1eb019e088c23f6a1ba1e3e7dbabeb8fa'))
excluded={'runtime','__pycache__','.pytest_cache'}
queue_hashes=read(root/'SHA256SUMS.json')
portable_queue_hashes={name:h for name,h in queue_hashes.items() if not set(Path(name).parts)&excluded}
assert all(sha(root/name)==h for name,h in portable_queue_hashes.items()), 'A queue-snapshot evidence file changed'
save(pub/'queue-snapshot-verification.json',dict(status='passed',files=len(portable_queue_hashes),
    unchanged=True,excluded='Only runtime installation tree and disposable caches; later offline outputs are separately archived'))
members={};sources={}
for prefix,base in [('run',root),('study',study)]:
 for f in sorted(base.rglob('*')):
  if f.is_file() and not set(f.relative_to(base).parts)&excluded:
   name=prefix+'/'+f.relative_to(base).as_posix();members[name]=sha(f);sources[name]=f
archive=pub/'work.tar.gz'
with tarfile.open(archive,'w:gz',compresslevel=6) as tar:
 for name,f in sources.items():tar.add(f,arcname=name,recursive=False)
combined=sha(archive);parts=[]
with archive.open('rb') as f:
 while True:
  b=f.read(48*1024*1024)
  if not b:break
  name=f'raw-evidence.tar.gz.part-{len(parts)+1:04d}';path=target/name;path.write_bytes(b)
  parts.append(dict(name=name,bytes=len(b),sha256=sha(path)))
manifest=dict(schema='jar-review-self-contained-archive-v1',archive_sha256=combined,archive_bytes=archive.stat().st_size,
    parts=parts,members=members,source_result_commit='241cdbb1eb019e088c23f6a1ba1e3e7dbabeb8fa',
    code=read(root/'queue_registration.json')['source'],excluded='Installed dependency binaries and bytecode/test caches only. Both complete restored input study and new evidence are included.')
save(pub/'archive_manifest.json',manifest)
(target/'PART_SHA256SUMS').write_text(''.join(f"{r['sha256']}  {r['name']}\n" for r in parts))
(target/'ARCHIVE_SHA256SUMS').write_text(combined+'  raw-evidence.tar.gz\n')
for name,f in sources.items():
 if not name.startswith('run/'):continue
 rel=f.relative_to(root)
 browse=(len(rel.parts)==1 or rel.parts[0] in {'scripts','analysis','statistics','figures','logs','bootstrap','postprocess-logs'}
     or (len(rel.parts)==2 and rel.parts[0].startswith(('external-','selection-','deep-'))))
 if browse:
  dest=target/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dest)
merged=pub/'merged.tar.gz'
with merged.open('wb') as out:
 for r in parts:
  f=target/r['name'];assert sha(f)==r['sha256']
  with f.open('rb') as inp:shutil.copyfileobj(inp,out)
assert sha(merged)==combined
restore.mkdir(parents=True,exist_ok=False)
with tarfile.open(merged,'r:gz') as tar:
 for entry in tar.getmembers():
  rel=Path(entry.name);assert entry.isfile() and not rel.is_absolute() and '..' not in rel.parts and entry.name in members
  dest=restore/rel;dest.parent.mkdir(parents=True,exist_ok=True)
  with tar.extractfile(entry) as inp,dest.open('wb') as out:shutil.copyfileobj(inp,out)
assert all(sha(restore/name)==h for name,h in members.items())
commands=[]
def run(label,argv):
 tick=time.monotonic();started=datetime.datetime.now(datetime.timezone.utc).isoformat();print('Recompute '+label,flush=True)
 with (pub/(label+'.stdout.log')).open('wb') as out,(pub/(label+'.stderr.log')).open('wb') as err:
  r=subprocess.run([sys.executable,*map(str,argv)],stdout=out,stderr=err)
 commands.append(dict(label=label,argv=[sys.executable,*map(str,argv)],cwd=os.getcwd(),started_utc=started,
     seconds=time.monotonic()-tick,exit_code=r.returncode))
 save(pub/'restore-commands.json',commands)
 assert r.returncode==0,(label,r.returncode)
phases=['external-smoke','selection-smoke','deep-smoke','external-full','selection-full','deep-full-s0','deep-full-s1','deep-full-s2']
for phase in phases:
 module='server.review_selection' if phase.startswith('selection') else 'server.review_external_decoders'
 run(phase+'-verify',['-m',module,'--study-root',restore/'study','--output',restore/'run'/phase,'--verify-only'])
 assert read(root/phase/'verification.json')==read(restore/'run'/phase/'verification.json')
run('source-statistics',['-m','server.review_statistics','--study-root',restore/'study','--output',restore/'recomputed-statistics'])
stats_checks={}
for f in (root/'statistics').iterdir():
 if not f.is_file():continue
 other=restore/'recomputed-statistics'/f.name
 if f.name=='summary.json':
  old,new=read(f),read(other)
  oldfiles=old.pop('input_files');newfiles=new.pop('input_files')
  assert old==new
  assert [r['sha256'] for r in oldfiles]==[r['sha256'] for r in newfiles]
  stats_checks[f.name]='All metrics and input SHA-256 identical; absolute input paths legitimately relocated'
 else:
  assert sha(f)==sha(other),f.name;stats_checks[f.name]='Byte-identical'
run('combined-analysis',[restore/'run/scripts/analyze.py','--root',restore/'run'])
run('interpretation-report',[restore/'run/scripts/write_report.py','--root',restore/'run'])
for f in (root/'analysis').iterdir():
 if f.is_file():assert sha(f)==sha(restore/'run/analysis'/f.name),f.name
for name in ('summary.json','REPORT.md'):
 assert sha(root/name)==sha(restore/'run'/name),name
save(pub/'restore_verification.json',dict(status='passed',archive_sha256=combined,members=len(members),parts=len(parts),
    all_member_hashes_identical=True,profiles_reverified=len(phases),all_verification_reports_identical=True,
    statistics=stats_checks,combined_analysis_identical=True,interpretation_report_identical=True,
    original_input_unchanged=True,commands=commands,elapsed_seconds=time.monotonic()-start))
archive.unlink();merged.unlink()
(target/'RESTORE.md').write_text('''# Restore all input and output evidence

The ordered parts are each below 80 MiB (48 MiB maximum). This is self-contained:
`study/` contains the complete original restored synergy study, and `run/`
contains every new fit, training history, mask, purchase ledger, sealed plan,
prediction, result, registration, statistics and log. Only installed dependencies
and disposable Python/test caches are excluded. The pinned installation logs,
CUDA/Python versions and environment are retained in `run/bootstrap/`.

```bash
sha256sum -c PART_SHA256SUMS
cat raw-evidence.tar.gz.part-* > raw-evidence.tar.gz
sha256sum -c ARCHIVE_SHA256SUMS
mkdir restored
tar -xzf raw-evidence.tar.gz -C restored
```

Every uncompressed member SHA-256 is in `publication/archive_manifest.json`.
Use fixed code commit `2ebd28b8647bd7e7b78833db8375e9495e5b0070`, install the recorded
requirements-review.txt environment and retain its CUDA PyTorch build for inference.
Verification and statistical recomputation need no training or GPU inference.
From that code checkout, substitute the absolute restored paths:

```bash
python -m server.review_external_decoders --study-root /RESTORED/study --output /RESTORED/run/external-full --verify-only
python -m server.review_selection --study-root /RESTORED/study --output /RESTORED/run/selection-full --verify-only
python -m server.review_external_decoders --study-root /RESTORED/study --output /RESTORED/run/deep-full-s0 --verify-only
python -m server.review_external_decoders --study-root /RESTORED/study --output /RESTORED/run/deep-full-s1 --verify-only
python -m server.review_external_decoders --study-root /RESTORED/study --output /RESTORED/run/deep-full-s2 --verify-only
python -m server.review_statistics --study-root /RESTORED/study --output /RESTORED/recomputed-statistics
PYTHONPATH=. python /RESTORED/run/scripts/analyze.py --root /RESTORED/run
PYTHONPATH=. python /RESTORED/run/scripts/write_report.py --root /RESTORED/run
```

Also verify external-smoke, selection-smoke and deep-smoke with their respective
programs. All eight verification runs, source-cluster statistics, combined tables
and REPORT.md were independently recomputed before upload; see
`publication/restore_verification.json` and full restore command logs.
Only absolute input paths in statistics provenance change after moving directories;
all statistics and input hashes must match. Do not edit old manifest/identity JSON.
To perform new inference, use a fresh output registration with restored study/data
paths; do not resume a run under changed code, runtime or parameters.

`run/SHA256SUMS.json` is the original queue snapshot and includes the then-installed
runtime. Its excluded installation tree is not a missing evidence claim; use this
publication's member and part manifest for complete portable archive verification.
''')
print(json.dumps(dict(status='passed',parts=len(parts),bytes=manifest['archive_bytes'],members=len(members),seconds=time.monotonic()-start)),flush=True)
