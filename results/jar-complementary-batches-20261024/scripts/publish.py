"""Archive all evidence, restore independently, and recompute existing reports."""
import argparse, hashlib, json, os, shutil, subprocess, sys, tarfile, time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--target',type=Path,required=True);p.add_argument('--restore',type=Path,required=True);a=p.parse_args()
src,target,restore=a.source,a.target,a.restore
target.mkdir(parents=True,exist_ok=False);(target/'publication').mkdir()
exclude={'runtime','cache','tmp','__pycache__','restore-check','publication'}
files=[f for f in sorted(src.rglob('*')) if f.is_file() and not set(f.relative_to(src).parts)&exclude and not any(x in f.name for x in ('raw-evidence','archive-verify','export-results-publish')) and not f.name.endswith('.running.json')]
hashfile=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
members={f.relative_to(src).as_posix():hashfile(f) for f in files}
archive=target/'publication/work.tar.gz'
with tarfile.open(archive,'w:gz',compresslevel=6) as tar:
 for f in files:tar.add(f,arcname=f.relative_to(src).as_posix(),recursive=False)
combined=hashfile(archive);parts=[]
with archive.open('rb') as stream:
 while True:
  data=stream.read(60*1024*1024)
  if not data:break
  name=f'raw-evidence.tar.gz.part-{len(parts)+1:04d}';path=target/name;path.write_bytes(data)
  parts.append(dict(name=name,bytes=len(data),sha256=hashfile(path)))
manifest=dict(archive='raw-evidence.tar.gz',sha256=combined,bytes=archive.stat().st_size,parts=parts,member_sha256=members)
(target/'publication/archive_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
(target/'PART_SHA256SUMS').write_text(''.join(f"{r['sha256']}  {r['name']}\n" for r in parts))
(target/'ARCHIVE_SHA256SUMS').write_text(combined+'  raw-evidence.tar.gz\n')
# Browse the overview, tables, source commands, manifests, reports, and logs.
for f in files:
 rel=f.relative_to(src)
 keep=(len(rel.parts)==1 or rel.parts[0] in {'analysis','scripts','logs'} or (len(rel.parts)==2 and rel.parts[0] in {'smoke','pilot'}) or (len(rel.parts)>2 and rel.parts[:2] in {('smoke','report'),('pilot','report')}))
 if keep:
  dest=target/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dest)
# Verify order, every shard, merged bytes, and every restored member.
merged=target/'publication/merged.tar.gz'
with merged.open('wb') as handle:
 for r in parts:
  path=target/r['name'];assert hashfile(path)==r['sha256'];handle.write(path.read_bytes())
assert hashfile(merged)==combined
restore.mkdir(parents=True,exist_ok=False)
with tarfile.open(merged,'r:gz') as tar:
 for entry in tar.getmembers():
  rel=Path(entry.name);assert entry.isfile() and not rel.is_absolute() and '..' not in rel.parts and entry.name in members
  dest=restore/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(tar.extractfile(entry).read())
assert all(hashfile(restore/name)==expected for name,expected in members.items())
commands=[]
def run(label,args):
 argv=[sys.executable]+list(map(str,args));t=time.monotonic()
 with (target/'publication'/f'{label}.log').open('wb') as log:r=subprocess.run(argv,stdout=log,stderr=subprocess.STDOUT)
 commands.append(dict(label=label,argv=argv,cwd=os.getcwd(),exit_code=r.returncode,elapsed_seconds=time.monotonic()-t));assert r.returncode==0,(label,r.returncode)
for phase in ('smoke','pilot'):
 run(phase+'-verify',['-m','collectbench.selection_value_diagnostics','--verify-only','--output',restore/phase])
 assert json.loads((restore/phase/'verification.json').read_text())==json.loads((src/phase/'verification.json').read_text())
 run(phase+'-report',['-m','collectbench.selection_value_report','--results',restore/phase/'results.json','--manifest',restore/phase/'manifest.json','--output',restore/phase/'recomputed-report'])
 for f in (src/phase/'report').rglob('*'):
  if f.is_file():assert hashfile(f)==hashfile(restore/phase/'recomputed-report'/f.relative_to(src/phase/'report'))
run('analysis',[restore/'scripts/analyze.py','--root',restore])
run('protocol',[restore/'scripts/audit_protocol.py','--root',restore])
for f in (src/'analysis').iterdir():
 if f.is_file():assert hashfile(f)==hashfile(restore/'analysis'/f.name),f.name
(target/'publication/restore_verification.json').write_text(json.dumps(dict(status='passed',archive_sha256=combined,member_count=len(members),shards=len(parts),all_members_identical=True,recomputed_reports_identical=True,analysis_and_protocol_identical=True,commands=commands),indent=2)+'\n')
archive.unlink();merged.unlink()
print(json.dumps(dict(status='passed',bytes=manifest['bytes'],parts=parts,members=len(members))))
