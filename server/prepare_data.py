from pathlib import Path
import json, os, tarfile
BASE=Path("/data4/ltfeng/collection-20261021")
OLD=Path("/data4/ltfeng/qmix/datasets/processed")
NEW=BASE/"datasets"
expected=json.loads(Path("/data4/ltfeng/qmix/migration/collection_expected_primary.json").read_text())
delta=json.loads(Path("/data4/ltfeng/qmix/migration/collection_data_delta.json").read_text())
changed=set(delta["changed"]+delta["missing"])
NEW.mkdir(exist_ok=True)
reused=[]
for name in expected:
    target=NEW/name
    target.parent.mkdir(parents=True,exist_ok=True)
    if name not in changed and not target.exists():
        target.symlink_to(OLD/name)
        reused.append(name)
for name in ("data_supplement.tar.gz","body_acc.tar.gz"):
    with tarfile.open(BASE/"transfer"/name) as archive:
        for member in archive.getmembers():
            dest=(NEW/member.name).resolve()
            if not dest.is_relative_to(NEW.resolve()):
                raise ValueError("Archive path outside dedicated data directory")
        archive.extractall(NEW)
missing=[name for name in expected if not (NEW/name).exists()]
if missing: raise FileNotFoundError(str(missing))
datasets=[]
for d in sorted(NEW.iterdir()):
    if not (d/"metadata.json").exists(): continue
    m=json.loads((d/"metadata.json").read_text())
    datasets.append(dict(dataset=d.name,split_counts=m["split_counts"],release=m.get("completion_release")))
report=dict(reused_arrays=len(reused),reused_from=str(OLD),supplemented_primary=sorted(changed),datasets=datasets)
(BASE/"queue"/"data_staging.json").write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
