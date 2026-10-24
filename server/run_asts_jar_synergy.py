"""Sequential, logged CUDA execution of the preregistered synergy development study."""
from __future__ import annotations
import argparse
import datetime
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from collectbench.utils import atomic_json, digest, read_json, source_identity


class Study:
    def __init__(self, output, device):
        self.root = Path(output).resolve()
        self.device = device
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / "logs").mkdir(exist_ok=True)
        self.start = time.perf_counter()

    def command(self, label, argv, required=True):
        stem = self.root / "logs" / label
        attempt = len(list(stem.parent.glob(stem.name + ".*.stdout.log"))) + 1
        stem = stem.with_name(stem.name + f".{attempt:03d}")
        start = datetime.datetime.now(datetime.timezone.utc).isoformat()
        tick = time.perf_counter()
        print("START " + label + ": " + shlex.join(argv), flush=True)
        with Path(str(stem) + ".stdout.log").open("wb") as out, Path(str(stem) + ".stderr.log").open("wb") as err:
            result = subprocess.run(argv, cwd=REPO, stdout=out, stderr=err)
        row = dict(label=label, argv=argv, cwd=str(REPO), shell_command=shlex.join(argv),
            started_utc=start, finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            elapsed_seconds=time.perf_counter() - tick, exit_code=result.returncode,
            stdout=str(stem) + ".stdout.log", stderr=str(stem) + ".stderr.log")
        with (self.root / "commands.jsonl").open("a") as handle:
            handle.write(json.dumps(row, sort_keys=True) + "\n")
        print("END " + label + ": " + json.dumps(row), flush=True)
        if required and result.returncode:
            raise RuntimeError(f"{label} failed (exit {result.returncode}); preserve logs and stop")
        return result.returncode

    def python(self, label, args, required=True):
        return self.command(label, [sys.executable] + list(map(str, args)), required)

    def profile(self, label, manifest, check_script, smoke):
        directory = self.root / label
        self.python(label + "-preflight", [check_script, "check", "--manifest", manifest,
            "--device", self.device, "--report", self.root / (label + "-preflight.json")])
        run_code = self.python(label + "-run", ["-m", "collectbench.selection_value_diagnostics",
            "--manifest", manifest, "--output", directory, "--device", self.device, "--resume"], required=False)
        verify_code = self.python(label + "-verify", ["-m", "collectbench.selection_value_diagnostics",
            "--verify-only", "--output", directory], required=False)
        self.python(label + "-report", ["-m", "collectbench.selection_value_report", "--results", directory / "results.json",
            "--manifest", directory / "manifest.json", "--output", directory / "report"])
        verification = read_json(directory / "verification.json")
        probes = verification.get("matched_state_probes", {})
        gate = (not run_code and not verify_code and verification["status"] == "verified"
            and probes.get("status") == "verified" and probes.get("verified_states", 0) > 0
            and probes.get("verified_actions", 0) > 0
            and "asts_jar" in (directory / "report/MATCHED_STATE_REPORT.md").read_text())
        atomic_json(self.root / (label + "-gate.json"), dict(passed=gate, verification=verification))
        if smoke and not gate:
            raise RuntimeError(label + " smoke gate failed; stop long experiments")
        return dict(label=label, run_exit_code=run_code, verify_exit_code=verify_code, verification=verification)

    def run(self):
        from collectbench.selection_value_diagnostics import runtime_identity
        if not self.device.startswith("cuda"):
            raise ValueError("Study requires explicit CUDA")
        identity = dict(source=source_identity(), runtime=runtime_identity(self.device),
            environment={k: os.environ.get(k) for k in ("CUDA_VISIBLE_DEVICES", "PYTHONPATH", "OMP_NUM_THREADS",
                "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS", "PYTHONNOUSERSITE", "PYTHONHASHSEED")})
        if (self.root / "study-identity.json").exists() and read_json(self.root / "study-identity.json") != identity:
            raise ValueError("Code/runtime/environment differs: cannot resume")
        atomic_json(self.root / "study-identity.json", identity)
        self.command("nvidia-smi", ["nvidia-smi"])
        self.python("pip-freeze", ["-m", "pip", "freeze", "--all"])
        self.python("environment", ["-c", "import sys,torch,numpy; print(sys.version); print(torch.__version__,torch.version.cuda,numpy.__version__); print(torch.cuda.is_available(),torch.cuda.get_device_name(0)); assert torch.ones(1,device='cuda:0').is_cuda"])
        base_manifest = self.root / "baseline-smoke.json"
        self.python("baseline-smoke-build", ["server/asts_jar_diagnostics.py", "build", "--profile", "smoke",
            "--results", "results", "--manifest", base_manifest])
        profiles = [self.profile("baseline-smoke", base_manifest, "server/asts_jar_diagnostics.py", True)]
        registration = self.root / "registration.json"
        if not registration.exists():
            self.python("register", ["server/asts_jar_synergy.py", "register", "--results", "results", "--output", registration])
        train = self.root / "training"
        for stage in ("layouts", "bank", "adapt"):
            self.python("prepare-" + stage, ["server/asts_jar_synergy.py", "prepare", "--registration", registration,
                "--output", train, "--stage", stage, "--device", self.device])
        for condition, seed in (("frozen", 0), ("random_control", 0), ("mask_mixture", 0)):
            label = f"smoke-{condition}-s{seed}"
            manifest = self.root / (label + ".json")
            self.python(label + "-build", ["server/asts_jar_synergy.py", "build", "--registration", registration,
                "--training-root", train, "--profile", "smoke", "--condition", condition,
                "--adaptation-seed", seed, "--manifest", manifest])
            profiles.append(self.profile(label, manifest, "server/asts_jar_synergy.py", True))
        conditions = [("frozen", 0)] + [(c, s) for s in (0, 1, 2) for c in ("random_control", "mask_mixture")]
        for condition, seed in conditions:
            label = f"pilot-{condition}-s{seed}"
            manifest = self.root / (label + ".json")
            self.python(label + "-build", ["server/asts_jar_synergy.py", "build", "--registration", registration,
                "--training-root", train, "--profile", "pilot", "--condition", condition,
                "--adaptation-seed", seed, "--manifest", manifest])
            profiles.append(self.profile(label, manifest, "server/asts_jar_synergy.py", False))
            atomic_json(self.root / "study-status.json", dict(status="running", profiles=profiles,
                elapsed_seconds=time.perf_counter() - self.start))
        atomic_json(self.root / "study-status.json", dict(status="completed", profiles=profiles,
            elapsed_seconds=time.perf_counter() - self.start))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--device", default="cuda:0")
    args = parser.parse_args()
    study = Study(args.output, args.device)
    try:
        study.run()
    except BaseException as exc:
        atomic_json(study.root / "termination.json", dict(error=f"{type(exc).__name__}: {exc}",
            elapsed_seconds=time.perf_counter() - study.start, source=source_identity()))
        raise


if __name__ == "__main__":
    main()
