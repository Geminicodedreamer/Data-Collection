#!/usr/bin/env python3
"""Run the registered three-arm study, retaining complete command logs."""
import datetime as dt
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time
import traceback

REPO = Path(os.environ["JAR_COMP_REPO"])
ROOT = Path(os.environ["JAR_COMP_ROOT"])
PYTHON = sys.executable
STARTED = time.perf_counter()
STAGES = []


def save(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def stage(label, arguments, allow_failure=False):
    started = time.perf_counter()
    record = dict(label=label, argv=list(map(str, arguments)), cwd=str(REPO),
        started_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
        shell_command=shlex.join(list(map(str, arguments))))
    print(f"START {label}: {record['shell_command']}", flush=True)
    with (ROOT / "logs" / (label + ".stdout.log")).open("w") as stdout, (ROOT / "logs" / (label + ".stderr.log")).open("w") as stderr:
        completed = subprocess.run(arguments, cwd=REPO, stdout=stdout, stderr=stderr)
    record.update(exit_code=completed.returncode, elapsed_seconds=time.perf_counter() - started,
                  finished_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    STAGES.append(record)
    with (ROOT / "commands.jsonl").open("a") as commands:
        commands.write(json.dumps(record, sort_keys=True) + "\n")
    save(ROOT / "timing.json", dict(elapsed_seconds=time.perf_counter() - STARTED, stages=STAGES))
    print(f"END {label}: rc={completed.returncode} seconds={record['elapsed_seconds']:.3f}", flush=True)
    if completed.returncode and not allow_failure:
        raise RuntimeError(f"{label} failed with exit code {completed.returncode}")
    return completed.returncode


def run_profile(profile):
    manifest = ROOT / (profile + ".json")
    output = ROOT / profile
    stage(profile + "-build", [PYTHON, "server/selection_value_diagnostics.py", "build",
        "--profile", profile, "--results", "results", "--arms", "random", "jar_full",
        "jar_full_complementary", "--manifest", str(manifest)])
    stage(profile + "-preflight", [PYTHON, "server/selection_value_diagnostics.py", "check",
        "--manifest", str(manifest), "--device", "cuda:0", "--report", str(ROOT / (profile + "-preflight.json"))])
    stage(profile + "-run", [PYTHON, "-m", "collectbench.selection_value_diagnostics",
        "--manifest", str(manifest), "--output", str(output), "--device", "cuda:0", "--resume"],
        allow_failure=(profile == "pilot"))
    stage(profile + "-verify", [PYTHON, "-m", "collectbench.selection_value_diagnostics",
        "--verify-only", "--output", str(output)], allow_failure=(profile == "pilot"))
    stage(profile + "-report", [PYTHON, "-m", "collectbench.selection_value_report", "--results",
        str(output / "results.json"), "--manifest", str(output / "manifest.json"), "--output", str(output / "report")],
        allow_failure=(profile == "pilot"))
    verification = json.loads((output / "verification.json").read_text())
    if profile == "smoke":
        probes = verification["matched_state_probes"]
        assert verification["status"] == "verified" and verification["verified_trajectories"] == 3
        assert probes["status"] == "verified" and probes["verified_states"] > 0 and probes["verified_actions"] > 0
        matched_report = (output / "report/MATCHED_STATE_REPORT.md").read_text()
        assert "jar_full_complementary" in matched_report
        save(ROOT / "smoke-gate.json", dict(status="passed", verification=verification,
            nonempty_matched_report=True, pilot_authorized_by_gate=True))


def main():
    clean = subprocess.check_output(["git", "status", "--porcelain"], cwd=REPO, text=True)
    assert not clean, "Code must be committed before the run"
    assert os.environ.get("CUDA_VISIBLE_DEVICES") == "1"
    stage("code-version", ["git", "rev-parse", "HEAD"])
    stage("nvidia-smi", ["nvidia-smi"])
    stage("gpu-query", ["nvidia-smi", "--query-gpu=index,uuid,name,memory.used,memory.total,utilization.gpu", "--format=csv"])
    stage("requirements", [PYTHON, "-m", "pip", "install", "--dry-run", "--no-index", "-r", "requirements-collection-dev.txt"])
    stage("pip-freeze", [PYTHON, "-m", "pip", "freeze", "--all"])
    stage("environment", [PYTHON, "-c", "import json,os,platform,sys,torch,numpy,scipy,yaml,psutil,pytest; "
        "assert torch.cuda.is_available(); x=torch.ones(2,device='cuda:0'); torch.cuda.synchronize(); "
        "print(json.dumps(dict(python=sys.version,executable=sys.executable,platform=platform.platform(),"
        "torch=str(torch.__version__),torch_cuda=torch.version.cuda,gpu=torch.cuda.get_device_name(0),"
        "visible_devices=os.environ['CUDA_VISIBLE_DEVICES'],numpy=numpy.__version__,scipy=scipy.__version__,"
        "yaml=yaml.__version__,psutil=psutil.__version__,pytest=pytest.__version__,cuda_test=x.tolist()),indent=2))"])
    run_profile("smoke")
    run_profile("pilot")
    save(ROOT / "run-status.json", dict(status="finished", elapsed_seconds=time.perf_counter() - STARTED,
        code_commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()))


if __name__ == "__main__":
    try:
        main()
    except BaseException as exc:
        save(ROOT / "run-failure.json", dict(error=f"{type(exc).__name__}: {exc}", traceback=traceback.format_exc(),
                                            elapsed_seconds=time.perf_counter() - STARTED))
        raise
