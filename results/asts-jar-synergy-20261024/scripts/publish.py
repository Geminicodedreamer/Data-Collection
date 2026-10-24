"""Publish evidence shards only after an independent restore and recomputation."""
import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys
import tarfile
import time
from pathlib import Path
from common import read, save, sha

p=argparse.ArgumentParser()
p.add_argument("--source",type=Path,required=True)
p.add_argument("--target",type=Path,required=True)
p.add_argument("--restore",type=Path,required=True)
a=p.parse_args()
src,target,restore=[p.resolve() for p in (a.source,a.target,a.restore)]
assert read(src/"study-status.json")["status"]=="completed"
assert read(src/"analysis/summary.json")["status"]=="complete"
target.mkdir(parents=True,exist_ok=False)
(target/"publication").mkdir()
save(target/"publication/publish-command.json",dict(argv=[sys.executable]+sys.argv,cwd=os.getcwd(),
    started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    environment={k:os.environ.get(k) for k in ("PYTHONPATH","PYTHONNOUSERSITE","OMP_NUM_THREADS","OPENBLAS_NUM_THREADS")}))
exclude={"runtime","cache","tmp","__pycache__","restore-check","publication"}
files=[f for f in sorted(src.rglob("*")) if f.is_file()
    and not set(f.relative_to(src).parts)&exclude and not f.name.endswith(".running.json")]
members={f.relative_to(src).as_posix():sha(f) for f in files}
archive=target/"publication/work.tar.gz"
start=time.monotonic()
with tarfile.open(archive,"w:gz",compresslevel=6) as tar:
    for f in files: tar.add(f,arcname=f.relative_to(src).as_posix(),recursive=False)
combined=sha(archive)
parts=[]
with archive.open("rb") as stream:
    while True:
        data=stream.read(60*1024*1024)
        if not data: break
        name=f"raw-evidence.tar.gz.part-{len(parts)+1:04d}"
        path=target/name
        path.write_bytes(data)
        parts.append(dict(name=name,bytes=len(data),sha256=sha(path)))
manifest=dict(schema="asts-jar-synergy-evidence-archive-v1",archive="raw-evidence.tar.gz",sha256=combined,
    bytes=archive.stat().st_size,parts=parts,member_sha256=members,
    exclusions="Runtime dependency installation tree and disposable caches only; exact package/environment/install logs retained")
save(target/"publication/archive_manifest.json",manifest)
(target/"PART_SHA256SUMS").write_text("".join(f"{r['sha256']}  {r['name']}\n" for r in parts))
(target/"ARCHIVE_SHA256SUMS").write_text(combined+"  raw-evidence.tar.gz\n")
# Browse all aggregate results and logs without downloading/extracting the archives.
for f in files:
    rel=f.relative_to(src)
    keep=(len(rel.parts)==1 or rel.parts[0] in {"analysis","scripts","logs","prior-failed-registration"}
          or (len(rel.parts)==2 and rel.parts[0].startswith(("pilot-","smoke-","baseline-smoke")))
          or (len(rel.parts)>2 and rel.parts[0].startswith(("pilot-","smoke-","baseline-smoke")) and rel.parts[1]=="report")
          or rel.as_posix() in {"inputs/frozen_inputs.json","history/control_index.json"})
    if keep:
        dest=target/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(f,dest)
merged=target/"publication/merged.tar.gz"
with merged.open("wb") as f:
    for r in parts:
        path=target/r["name"]
        assert sha(path)==r["sha256"]
        with path.open("rb") as part: shutil.copyfileobj(part,f)
assert sha(merged)==combined
restore.mkdir(parents=True,exist_ok=False)
with tarfile.open(merged,"r:gz") as tar:
    for entry in tar.getmembers():
        rel=Path(entry.name)
        assert entry.isfile() and not rel.is_absolute() and ".." not in rel.parts and entry.name in members
        dest=restore/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        with tar.extractfile(entry) as source,dest.open("wb") as out: shutil.copyfileobj(source,out)
assert all(sha(restore/name)==expected for name,expected in members.items())
commands=[]


def run(label,args):
    argv=[sys.executable]+list(map(str,args))
    tick=time.monotonic()
    started=datetime.datetime.now(datetime.timezone.utc).isoformat()
    print("Recompute "+label,flush=True)
    with (target/"publication"/f"{label}.stdout.log").open("wb") as stdout,(target/"publication"/f"{label}.stderr.log").open("wb") as stderr:
        result=subprocess.run(argv,stdout=stdout,stderr=stderr)
    commands.append(dict(label=label,argv=argv,cwd=os.getcwd(),exit_code=result.returncode,
        started_utc=started,elapsed_seconds=time.monotonic()-tick))
    save(target/"publication/restore-commands.json",commands)
    assert result.returncode==0,(label,result.returncode)


phases=["baseline-smoke"]+[p.name for p in sorted(src.iterdir()) if p.is_dir() and p.name.startswith(("smoke-","pilot-"))]
for phase in phases:
    run(phase+"-verify",["-m","collectbench.selection_value_diagnostics","--verify-only","--output",restore/phase])
    assert read(restore/phase/"verification.json")==read(src/phase/"verification.json")
    run(phase+"-report",["-m","collectbench.selection_value_report","--results",restore/phase/"results.json",
        "--manifest",restore/phase/"manifest.json","--output",restore/phase/"recomputed-report"])
    for f in (src/phase/"report").rglob("*"):
        if f.is_file(): assert sha(f)==sha(restore/phase/"recomputed-report"/f.relative_to(src/phase/"report")),f
run("training-audit",[restore/"scripts/audit_training.py","--root",restore])
run("cache-audit",[restore/"scripts/cache_audit.py","--root",restore])
run("analysis",[restore/"scripts/analyze.py","--root",restore])
run("protocol-audit",[restore/"scripts/audit.py","--root",restore])
run("interpretation-report",[restore/"scripts/write_report.py","--root",restore])
for f in (src/"analysis").iterdir():
    if f.is_file(): assert sha(f)==sha(restore/"analysis"/f.name),f.name
for name in ('results.json','summary.json','records.csv','REPORT.md'):
    assert sha(src/name)==sha(restore/name),name
save(target/"publication/restore_verification.json",dict(status="passed",archive_sha256=combined,
    member_count=len(members),shards=len(parts),all_members_identical=True,recomputed_reports_identical=True,
    analysis_and_training_audit_identical=True,profiles_recomputed=len(phases),commands=commands,
    elapsed_seconds=time.monotonic()-start))
archive.unlink()
merged.unlink()
(target/"RESTORE.md").write_text("""# Evidence restoration and independent recomputation

Run from this results directory. All shards are ordered and below 80 MiB.

```bash
sha256sum -c PART_SHA256SUMS
cat raw-evidence.tar.gz.part-* > raw-evidence.tar.gz
sha256sum -c ARCHIVE_SHA256SUMS
mkdir restored
tar -xzf raw-evidence.tar.gz -C restored
```

`publication/archive_manifest.json` records every part and every uncompressed
member SHA-256. All original prepared data for these seven datasets, all parent
JAR/ASTS weights/sidecars, all 42 adapted weights, training masks/predictions,
complete acquisition plans, purchases, trajectory predictions, matched-state
sealed plans/predictions, environment and failures are inside the archive.
Only installed dependency binaries and disposable caches are excluded.

Use the exact code commit in `study-identity.json` for verification. Install
`requirements-collection-dev.txt`, the recorded CUDA Torch build and packages in
the environment logs. Original absolute paths in JSON are immutable provenance;
analysis scripts resolve evidence relative to the restored root. Training/input
audit uses the archived input mapping and never opens the original server paths.

For each of baseline-smoke, smoke-* and pilot-*:

```bash
python -m collectbench.selection_value_diagnostics --verify-only --output restored/PROFILE
python -m collectbench.selection_value_report --results restored/PROFILE/results.json --manifest restored/PROFILE/manifest.json --output restored/PROFILE/recomputed-report
```

Then run, from the fixed code checkout with it on PYTHONPATH:

```bash
python restored/scripts/audit_training.py --root restored
python restored/scripts/cache_audit.py --root restored
python restored/scripts/analyze.py --root restored
python restored/scripts/audit.py --root restored
python restored/scripts/write_report.py --root restored
```

This exact restore check was completed before publication for every profile;
`publication/restore_verification.json` and stdout/stderr show the commands,
exit statuses and byte-identical recomputed outputs. No GPU inference or
retraining is required to re-evaluate saved predictions. To rerun inference,
build fresh manifests using explicit path maps to restored/inputs/models,
restored/inputs/datasets and restored/training. Do not edit identity files or
resume the old run under a different environment/code/path identity.
""")
print(json.dumps(dict(status="passed",bytes=manifest["bytes"],parts=len(parts),members=len(members),elapsed_seconds=time.monotonic()-start)),flush=True)
