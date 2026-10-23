#!/usr/bin/env python
"""Copy the reviewed run into a dedicated results worktree, with raw evidence."""
import hashlib
import json
from pathlib import Path
import shutil
import tarfile

ROOT = Path('/data4/ybwang/jar-diagnostics-20261023')
DEST = Path('/data4/ybwang/Data-Collection-diagnostics-20261023/results/acquisition-diagnostics-20261023')


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(8 * 1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def main():
    assert json.loads((ROOT / 'full_verification.json').read_text())['integrity_passed']
    assert json.loads((ROOT / 'provenance/postrun_identity.json').read_text())['passed']
    assert (ROOT / 'logs/formal_controller.exitcode').exists()
    assert (ROOT / 'README.md').exists()
    DEST.mkdir(parents=True, exist_ok=True)
    for p in sorted(ROOT.iterdir()):
        if p.is_file() and p.suffix in {'.json', '.md'}:
            shutil.copy2(p, DEST / p.name)
    for name in ['full', 'analysis', 'formal_manifests', 'manifest.suites', 'smoke_manifest.suites', 'logs', 'scripts', 'provenance']:
        shutil.copytree(ROOT / name, DEST / name, dirs_exist_ok=True,
            ignore=shutil.ignore_patterns('__pycache__', 'downloaded_index_files', '*.pyc'))
    for name in ['smoke', 'smoke_r2']:
        (DEST / name).mkdir(exist_ok=True)
        for p in (ROOT / name).iterdir():
            if p.is_file() and p.suffix in {'.json', '.csv'}:
                shutil.copy2(p, DEST / name / p.name)
    archive = DEST / 'raw_evidence.tar.gz'
    with tarfile.open(archive, 'w:gz', compresslevel=6) as tar:
        for name in ['formal_parts', 'smoke', 'smoke_r2', 'provenance/downloaded_index_files']:
            tar.add(ROOT / name, arcname=name)
    assert archive.stat().st_size < 95 * 1024**2, 'Split raw evidence into smaller archives before GitHub upload.'
    files = [p for p in sorted(DEST.rglob('*')) if p.is_file() and p.name != 'SHA256SUMS.json']
    hashes = {str(p.relative_to(DEST)): sha256(p) for p in files}
    (DEST / 'SHA256SUMS.json').write_text(json.dumps(hashes, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(destination=str(DEST), files=len(files), bytes=sum(p.stat().st_size for p in files),
        evidence_bytes=archive.stat().st_size, evidence_sha256=sha256(archive))))


if __name__ == '__main__':
    main()
