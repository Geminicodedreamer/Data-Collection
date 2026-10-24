"""Final live-server check; offline restore audits deliberately use snapshots instead."""
import argparse
from pathlib import Path
from common import read,save,sha
from collectbench.utils import source_identity
p=argparse.ArgumentParser()
p.add_argument('--root',type=Path,required=True)
a=p.parse_args()
root=a.root
mapping=read(root/'inputs/frozen_inputs.json')['files']
checks=[]
for original,entry in sorted(mapping.items()):
    actual=sha(original)
    assert actual==entry['sha256'],original
    assert actual==sha(root/entry['path']),entry['path']
    checks.append(dict(original=original,sha256=actual))
source=source_identity()
assert source==read(root/'study-identity.json')['source']
save(root/'final-live-input-identity.json',dict(status='passed',source=source,files_checked=len(checks),checks=checks,
    note='After inference: originals match pre-run snapshots byte for byte; this script is intentionally separate from the path-independent restore audit.'))
print('Original files and fixed running source unchanged:',len(checks),'files')
