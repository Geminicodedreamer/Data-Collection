"""Restore evidence and recompute reports, preserving the expected failure."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import time

target = Path(sys.argv[1]).resolve()
restored = Path(sys.argv[2]).resolve()
restored.mkdir(parents=True, exist_ok=False)
publication = target / 'publication'
record = json.loads((publication / 'archive_manifest.json').read_text())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
archive = target / record['archive']
assert sha(archive) == record['sha256']
with tarfile.open(archive, 'r:gz') as handle:
    entries = handle.getmembers()
    assert len(entries) == len(record['member_sha256'])
    for entry in entries:
        assert entry.isfile() and not Path(entry.name).is_absolute() and '..' not in Path(entry.name).parts
        assert entry.name in record['member_sha256']
    handle.extractall(restored, filter='data')
for name, expected in record['member_sha256'].items():
    assert sha(restored / name) == sha(target / name) == expected
commands = []


def run(label, args):
    command = [sys.executable] + args
    start = time.monotonic()
    started_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with (publication / (label + '.log')).open('wb') as log:
        result = subprocess.run(command, cwd=os.environ['JAR_V3_REPO'], stdout=log, stderr=subprocess.STDOUT)
    commands.append(dict(label=label, argv=command, cwd=os.environ['JAR_V3_REPO'],
        started_at=started_at, elapsed_seconds=time.monotonic() - start, exitcode=result.returncode))
    (publication / (label + '.exitcode')).write_text(str(result.returncode) + '\n')
    return result.returncode


code = run('restored-verify', ['-m', 'collectbench.selection_value_diagnostics',
    '--verify-only', '--output', str(restored / 'smoke')])
expected_verification = json.loads((target / 'smoke/verification.json').read_text())
actual_verification = json.loads((restored / 'smoke/verification.json').read_text())
assert code == 1 and actual_verification == expected_verification
assert actual_verification['verified_trajectories'] == 9 and actual_verification['verified_prefixes'] == 45
assert actual_verification['matched_state_probes']['failed_states'] == 1
code = run('restored-report', ['-m', 'collectbench.selection_value_report',
    '--results', str(restored / 'smoke/results.json'), '--manifest', str(restored / 'smoke/manifest.json'),
    '--output', str(restored / 'smoke/recomputed-report')])
assert code == 1
report_files = sorted(p.relative_to(target / 'smoke/report').as_posix()
    for p in (target / 'smoke/report').rglob('*') if p.is_file())
for name in report_files:
    assert sha(target / 'smoke/report' / name) == sha(restored / 'smoke/recomputed-report' / name)
result = dict(archive_integrity='passed', restored_member_count=len(record['member_sha256']),
    restored_directory=str(restored), verification_recomputed_exactly=True,
    reports_recomputed_byte_identically=report_files, original_scientific_status=actual_verification['status'],
    expected_failure_preserved=True,
    note='The archive is intact and all available metrics/reports recompute. Exit 1 is expected because the original probe task failed; this does not turn the smoke gate into a pass.', commands=commands)
(publication / 'restore_verification.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
