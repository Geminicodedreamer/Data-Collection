#!/usr/bin/env python
"""Export every raw smoke/pilot artifact and verify the archive before publishing."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import tarfile

ROOT=Path(os.environ['JAR_ACTION_ROOT']);REPO=Path(os.environ['JAR_ACTION_REPO'])
DEST=Path('/data4/ybwang/Data-Collection-action-results-v2-20261023/results/jar-action-pilot-v2-20261023')


def sha_stream(f):
    h=hashlib.sha256()
    for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
    return h.hexdigest()


def sha_file(p):
    with p.open('rb') as f:return sha_stream(f)


for profile in ['smoke','pilot']:
    assert json.loads((ROOT/(profile+'-verification.json')).read_text())['integrity_passed']
    assert (ROOT/(profile+'-run.exitcode')).read_text().strip()=='0'
assert json.loads((ROOT/'provenance/input_identity_audit.json').read_text())['passed']
DEST.mkdir(parents=True,exist_ok=True)
for p in ROOT.iterdir():
    if p.is_file() and p.suffix in ['.json','.md','.log','.exitcode']:
        shutil.copy2(p,DEST/p.name)
for name in ['analysis','provenance','scripts']:
    shutil.copytree(ROOT/name,DEST/name,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.pyc','*.running.json'))
for name in ['smoke','pilot']:
    (DEST/name).mkdir(exist_ok=True)
    for p in (ROOT/name).iterdir():
        if p.is_file():shutil.copy2(p,DEST/name/p.name)
docs=DEST/'provenance/execution_docs';docs.mkdir(exist_ok=True)
for name in ['JAR_PILOT_SERVER_PROMPT.md','JAR_ACTION_DIAGNOSTICS.md','JAR_ACTION_RESEARCH_PLAN.md']:
    shutil.copy2(REPO/'docs'/name,docs/name)
raw_files=[p for name in ['smoke','pilot'] for p in (ROOT/name).rglob('*') if p.is_file()]
expected={str(p.relative_to(ROOT)):sha_file(p) for p in sorted(raw_files)}
(DEST/'RAW_EVIDENCE_MANIFEST.json').write_text(json.dumps(expected,indent=2)+'\n')
archive=DEST/'raw_evidence.tar.gz'
with tarfile.open(archive,'w:gz',compresslevel=6) as tar:
    for name in ['smoke','pilot']:tar.add(ROOT/name,arcname=name)
assert archive.stat().st_size < 80*1024**2,'Archive must be split into ordered parts smaller than 80 MiB.'
verified={}
with tarfile.open(archive,'r:gz') as tar:
    for member in tar:
        if not member.isfile():continue
        assert member.name not in verified
        verified[member.name]=sha_stream(tar.extractfile(member))
assert verified==expected
archive_report=dict(passed=True,archive=archive.name,sha256=sha_file(archive),bytes=archive.stat().st_size,
    verified_member_files=len(verified),raw_bytes=sum(p.stat().st_size for p in raw_files),
    split_required=False,parts=[dict(name=archive.name,sha256=sha_file(archive),bytes=archive.stat().st_size)],
    concatenated_sha256=sha_file(archive),
    note='One archive under 80 MiB. The ordered one-part concatenation equals the archive; all members verified against source evidence.',
    verified_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
(DEST/'ARCHIVE_VERIFICATION.json').write_text(json.dumps(archive_report,indent=2)+'\n')
uploaded={str(p.relative_to(DEST)):sha_file(p) for p in sorted(DEST.rglob('*')) if p.is_file() and p.name!='SHA256SUMS.json'}
(DEST/'SHA256SUMS.json').write_text(json.dumps(uploaded,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(destination=str(DEST),files=len(uploaded)+1,archive=archive_report)))
