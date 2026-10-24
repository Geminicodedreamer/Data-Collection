"""Run offline audits and retain exact argv, outputs and status; no new trials."""
import datetime
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time

root = Path(os.environ["JAR_COMP_ROOT"])
repo = Path(os.environ["JAR_COMP_REPO"])
for label, argv in (
    ("portable-analysis", [sys.executable, str(root / "scripts/analyze.py"), "--root", str(root)]),
    ("frozen-protocol-audit", [sys.executable, str(root / "scripts/audit_protocol.py"), "--root", str(root)]),
):
    start = datetime.datetime.now(datetime.timezone.utc).isoformat()
    tick = time.monotonic()
    with (root / "logs" / (label + ".stdout.log")).open("wb") as stdout, (root / "logs" / (label + ".stderr.log")).open("wb") as stderr:
        result = subprocess.run(argv, cwd=repo, stdout=stdout, stderr=stderr)
    row = dict(label=label, argv=argv, cwd=str(repo), shell_command=shlex.join(argv), started_utc=start,
        finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        elapsed_seconds=time.monotonic() - tick, exit_code=result.returncode)
    with (root / "postprocess-commands.jsonl").open("a") as handle:
        handle.write(json.dumps(row, sort_keys=True) + "\n")
    print(json.dumps(row))
    if result.returncode:
        raise SystemExit(result.returncode)
