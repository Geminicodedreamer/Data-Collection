"""Copy the complete portable run, shard, restore, and recompute all reports."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import time
import datetime

source = Path(os.environ['JAR_V3_ROOT'])
target = Path('/data4/ybwang/Data-Collection-selection-results-v3-cli-fix-20261024/results/jar-selection-value-v3-cli-fix-20261024')
target.mkdir(parents=True, exist_ok=False)
exclude = {'runtime','cache','tmp','__pycache__','raw-evidence.tar.gz','archive-verify.tar.gz','raw-evidence.previous-failed.tar.gz','archive-verify.previous-failed.tar.gz'}
for item in sorted(source.iterdir()):
    destination=target/item.name
    if item.name in exclude or item.name=='restore-check' or item.name.startswith(os.environ.get('JAR_V3_EXPORT_LABEL', 'export-results-publish') + '.'):
        continue
    if item.is_file(): shutil.copy2(item,destination)
    elif item.is_dir(): shutil.copytree(item,destination,ignore=shutil.ignore_patterns('__pycache__','*.running.json'))
(target/'publication').mkdir()
member_sha={p.relative_to(target).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
    for p in sorted(target.rglob('*')) if p.is_file() and 'publication' not in p.relative_to(target).parts}
archive_temp=source/'raw-evidence.tar.gz'
with tarfile.open(archive_temp,'w:gz',compresslevel=6) as archive:
    for name in sorted(member_sha):
        archive.add(target/name,arcname=name,recursive=False)
archive_sha=hashlib.sha256(archive_temp.read_bytes()).hexdigest()
part_size=60*1024*1024
parts=[]
with archive_temp.open('rb') as stream:
    index=1
    while True:
        content=stream.read(part_size)
        if not content:break
        name=f'raw-evidence.tar.gz.part-{index:04d}'
        path=target/name
        path.write_bytes(content)
        parts.append(dict(name=name,bytes=len(content),sha256=hashlib.sha256(content).hexdigest()))
        index+=1
record=dict(archive='raw-evidence.tar.gz',sha256=archive_sha,bytes=archive_temp.stat().st_size,
    member_count=len(member_sha),member_sha256=member_sha,parts=parts,part_size_bytes=part_size,
    omitted=['Local installed dependency binaries, temporary files and caches; exact constraints and pip report are retained.'],
    split_order='Concatenate parts in ascending numeric suffix order to reconstruct raw-evidence.tar.gz.')
(target/'publication/archive_manifest.json').write_text(json.dumps(record,indent=2)+'\n')
(target/'ARCHIVE_SHA256SUMS').write_text(archive_sha+'  '+record['archive']+'\n')
(target/'PART_SHA256SUMS').write_text(''.join(p['sha256']+'  '+p['name']+'\n' for p in parts))
(target/'evidence_members.sha256').write_text(''.join(h+'  '+name+'\n' for name,h in sorted(member_sha.items())))

def run(label,args,expected=0):
    argv=[sys.executable]+args
    started=datetime.datetime.now(datetime.timezone.utc).isoformat()
    tick=time.monotonic()
    with (target/'publication'/(label+'.log')).open('wb') as log:
        result=subprocess.run(argv,cwd=os.environ['JAR_V3_REPO'],stdout=log,stderr=subprocess.STDOUT)
    entry=dict(label=label,argv=argv,cwd=os.environ['JAR_V3_REPO'],started_at=started,
        elapsed_seconds=time.monotonic()-tick,exitcode=result.returncode)
    (target/'publication'/(label+'.command.json')).write_text(json.dumps(entry,indent=2)+'\n')
    assert result.returncode==expected,(label,result.returncode,expected)
    return entry

reconstructed=source/'archive-verify.tar.gz'
with reconstructed.open('wb') as merged:
    for part in parts:
        content = (target/part['name']).read_bytes()
        assert len(content) == part['bytes'] and hashlib.sha256(content).hexdigest() == part['sha256']
        merged.write(content)
assert hashlib.sha256(reconstructed.read_bytes()).hexdigest()==archive_sha
restore = Path(os.environ.get('JAR_V3_RESTORE', '/data4/ybwang/jar-selection-value-v3-cli-fix-restore-check-final-20261024'))
restore.mkdir(parents=True, exist_ok=False)
with tarfile.open(reconstructed,'r:gz') as archive:
    entries=archive.getmembers()
    assert len(entries)==len(member_sha)
    for entry in entries:
        path=Path(entry.name)
        assert entry.isfile() and not path.is_absolute() and '..' not in path.parts
        assert entry.name in member_sha
        destination=restore/path
        destination.parent.mkdir(parents=True,exist_ok=True)
        with archive.extractfile(entry) as data: destination.write_bytes(data.read())
for name,expected in member_sha.items():
    assert hashlib.sha256((restore/name).read_bytes()).hexdigest()==expected
check_commands=[]
for phase in ('smoke','pilot'):
    expected_verify=json.loads((target/phase/'verification.json').read_text())
    code=run('restore-'+phase+'-verify',['-m','collectbench.selection_value_diagnostics',
        '--verify-only','--output',str(restore/phase)])
    actual=json.loads((restore/phase/'verification.json').read_text())
    assert code['exitcode']==0 and actual==expected_verify and actual['status']=='verified'
    check_commands.append(code)
    code=run('restore-'+phase+'-report',['-m','collectbench.selection_value_report','--results',
        str(restore/phase/'results.json'),'--manifest',str(restore/phase/'manifest.json'),
        '--output',str(restore/phase/'recomputed-report')])
    assert code['exitcode']==0
    expected_report=target/phase/'report'; actual_report=restore/phase/'recomputed-report'
    expected_paths=sorted(p.relative_to(expected_report).as_posix() for p in expected_report.rglob('*') if p.is_file())
    assert expected_paths==sorted(p.relative_to(actual_report).as_posix() for p in actual_report.rglob('*') if p.is_file())
    for name in expected_paths:
        assert hashlib.sha256((expected_report/name).read_bytes()).digest()==hashlib.sha256((actual_report/name).read_bytes()).digest()
    check_commands.append(code)
for name in ('smoke_comparison.json','smoke_gate.json'):
    assert (target/name).is_file()
restore_record=dict(archive_sha256=archive_sha,archive_bytes=archive_temp.stat().st_size,
    restored_members=len(member_sha),part_count=len(parts),part_hashes_passed=True,
    merged_hash_passed=True,member_hashes_passed=True,
    smoke_verified=json.loads((restore/'smoke/verification.json').read_text()),
    pilot_verified=json.loads((restore/'pilot/verification.json').read_text()),
    both_reports_recomputed_byte_identically=True,
    report_file_names={phase:sorted(p.relative_to(restore/phase/'recomputed-report').as_posix()
        for p in (restore/phase/'recomputed-report').rglob('*') if p.is_file()) for phase in ('smoke','pilot')},
    recomputation_commands=check_commands)
(target/'publication/restore_verification.json').write_text(json.dumps(restore_record,indent=2)+'\n')
archive_temp.unlink(); reconstructed.unlink()
print(json.dumps({k:v for k,v in record.items() if k!='member_sha256'},indent=2))
print(json.dumps(dict(restore='passed',restored_members=len(member_sha),
    verified_trajectories=9+504,verified_probes=3+84,report_recompute='byte-identical'),indent=2))
