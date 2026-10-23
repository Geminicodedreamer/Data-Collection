"""Exercise the documented module entry points in fresh Python processes."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

torch = pytest.importorskip("torch")
from test_joint_acquisition import trained
from test_selection_value_diagnostics import registered_manifest
from collectbench.utils import atomic_json, file_hash, read_json


REPO = Path(__file__).resolve().parents[2]


def run_module(module, *arguments):
    environment = os.environ.copy()
    environment.update(OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    return subprocess.run([sys.executable, "-m", module, *map(str, arguments)],
                          cwd=REPO, env=environment, text=True, capture_output=True,
                          encoding="utf-8", errors="replace", timeout=180)


def require_success(completed, output=None):
    evidence = ""
    if output is not None:
        for relative in ("results.json", "matched_state_probes/results.json"):
            path = output / relative
            if path.exists():
                rows = read_json(path)["results"]
                summaries = [{key: row.get(key) for key in (
                    "status", "probe_status", "error", "traceback")} for row in rows]
                evidence += f"\n{relative}:\n{json.dumps(summaries, indent=2)}"
    assert completed.returncode == 0, completed.stdout + completed.stderr + evidence


@pytest.mark.parametrize("device", ["cpu", pytest.param("cuda", marks=pytest.mark.skipif(
    not torch.cuda.is_available(), reason="CUDA unavailable"))])
def test_module_cli_runs_verifies_reports_and_resumes_in_fresh_processes(trained, tmp_path, device):
    manifest = registered_manifest(trained, tmp_path)
    manifest["selection_value"]["budget_fractions"] = [.5]
    manifest["matched_state_probes"] = dict(enabled=True, source_budget_fraction=.5,
        state_selectors=["random", "jar_full"], state_fractions=[0., .25], random_probes=2)
    manifest_path = tmp_path / "registered.json"
    output = tmp_path / "out"
    atomic_json(manifest_path, manifest)
    arguments = ("--manifest", manifest_path, "--output", output, "--device", device)
    require_success(run_module("collectbench.selection_value_diagnostics", *arguments), output)

    result = read_json(output / "results.json")["results"][0]
    assert result["status"] == result["probe_status"] == "completed"
    assert len(result["rows"]) == 9
    assert all(row["status"] == "completed" for row in result["rows"])
    replay = read_json(output / "matched_state_probes/results.json")["results"][0]
    assert replay["status"] == "completed" and not replay["missing_sources"]
    assert sum(len(state["memberships"]) for state in replay["states"]) == 4
    assert all(len(state["actions"]) == 10 for state in replay["states"])
    assert all(action["status"] == "completed" for state in replay["states"] for action in state["actions"])

    require_success(run_module("collectbench.selection_value_diagnostics", "--output", output, "--verify-only"))
    verification = read_json(output / "verification.json")
    assert verification["verified_trajectories"] == 9
    assert verification["matched_state_probes"]["status"] == "verified"
    report = tmp_path / "report"
    require_success(run_module("collectbench.selection_value_report", "--results", output / "results.json",
                               "--manifest", manifest_path, "--output", report))
    assert (report / "REPORT.md").is_file()
    assert (report / "MATCHED_STATE_REPORT.md").is_file()

    attempts = {str(path.relative_to(output)) for path in output.rglob("attempt-*")}
    assert len(attempts) == 9 + len(replay["states"])
    protected = [*output.rglob("metrics.json"), *output.rglob("evidence.npz"),
                 *output.rglob("plan.json"), *output.rglob("result.json")]
    fingerprints = {str(path.relative_to(output)): file_hash(path) for path in protected}
    before = read_json(output / "results.json")
    require_success(run_module("collectbench.selection_value_diagnostics", *arguments, "--resume"), output)
    assert {str(path.relative_to(output)) for path in output.rglob("attempt-*")} == attempts
    assert {relative: file_hash(output / relative) for relative in fingerprints} == fingerprints
    assert read_json(output / "results.json") == before

    # A new interpreter must still reject changing the registered experiment.
    changed = copy.deepcopy(manifest)
    changed["matched_state_probes"]["random_probes"] = 3
    atomic_json(manifest_path, changed)
    rejected = run_module("collectbench.selection_value_diagnostics", *arguments, "--resume")
    assert rejected.returncode != 0
    assert "manifest, code or runtime changed" in rejected.stderr
    assert read_json(output / "results.json") == before
