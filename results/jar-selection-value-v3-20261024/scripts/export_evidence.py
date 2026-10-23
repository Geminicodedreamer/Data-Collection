"""Copy immutable smoke evidence and construct a small, hash-bound archive."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import tarfile

source = Path(os.environ['JAR_V3_ROOT'])
target = Path('/data4/ybwang/Data-Collection-selection-results-v3-20261024/results/jar-selection-value-v3-20261024')
target.mkdir(parents=True, exist_ok=False)
for directory in ('smoke', 'provenance', 'scripts'):
    shutil.copytree(source / directory, target / directory, ignore=shutil.ignore_patterns('*.running.json', '__pycache__'))
for path in sorted(source.iterdir()):
    if path.is_file() and path.suffix in ('.log', '.exitcode', '.json', '.md'):
        shutil.copy2(path, target / path.name)
publication = target / 'publication'
publication.mkdir()
raw = [target / 'smoke.json', target / 'smoke-preflight.json']
raw += sorted(p for p in (target / 'smoke').rglob('*') if p.is_file())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
members = {p.relative_to(target).as_posix(): sha(p) for p in raw}
archive = target / 'raw-evidence.tar.gz'
with tarfile.open(archive, 'w:gz', compresslevel=9) as handle:
    for path in sorted(raw):
        handle.add(path, arcname=path.relative_to(target).as_posix(), recursive=False)
assert archive.stat().st_size < 80 * 1024 * 1024
record = dict(archive=archive.name, sha256=sha(archive), bytes=archive.stat().st_size,
    parts=1, splitting_required=False, member_count=len(members), member_sha256=members,
    source_directory=str(source), publication_directory=str(target),
    omitted='Installed dependency binaries/caches/temp directories only. Their exact versions/install report are retained. No generated experimental evidence omitted.')
(publication / 'archive_manifest.json').write_text(json.dumps(record, indent=2) + '\n')
(target / 'ARCHIVE_SHA256SUMS').write_text(record['sha256'] + '  ' + archive.name + '\n')
(target / 'evidence_members.sha256').write_text(''.join(h + '  ' + name + '\n' for name, h in sorted(members.items())))
print(json.dumps({key: value for key, value in record.items() if key != 'member_sha256'}, indent=2))
