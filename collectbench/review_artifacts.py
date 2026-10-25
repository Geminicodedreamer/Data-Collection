"""Read immutable synergy artifacts after restoration to a different host.

Only in-memory copies of task specifications are relocated. Old manifests and
identity files are never rewritten; checkpoint bytes and sidecars remain checked
by the original loaders.
"""
from __future__ import annotations

import copy
from pathlib import Path

from .utils import digest, file_hash, read_json


class StudyArtifacts:
    def __init__(self, study_root, data_root=None):
        self.root = Path(study_root).expanduser().resolve()
        if not self.root.is_dir():
            raise FileNotFoundError(self.root)
        self.data_root = Path(data_root).expanduser().resolve() if data_root else self.root / "inputs" / "datasets"
        self._models = None
        self._found = {}

    def checkpoint(self, original, expected_hash):
        if not expected_hash:
            raise ValueError("A frozen checkpoint SHA-256 is required")
        if expected_hash in self._found:
            return self._found[expected_hash]
        if self._models is None:
            self._models = sorted(p for p in self.root.rglob("*")
                if p.is_file() and p.suffix in (".npz", ".checkpoint")
                and (p.name == "model.npz" or p.suffix == ".checkpoint" or Path(str(p)+".json").is_file()))
        # Prefer the original basename; hashes, not names, establish identity.
        basename = Path(str(original).replace("\\", "/")).name
        candidates = sorted(self._models, key=lambda p: (p.name != basename, str(p)))
        for path in candidates:
            value = file_hash(path)
            self._found.setdefault(value, path)
            if value == expected_hash:
                return path
        raise FileNotFoundError(f"Checkpoint {expected_hash} ({basename}) absent from restored study {self.root}")

    def relocate(self, spec, *, require_layout=True):
        result = copy.deepcopy(spec)
        result["data_root"] = str(self.data_root)
        result["config"]["data_root"] = str(self.data_root)
        if not (self.data_root / spec["dataset"] / "metadata.json").is_file():
            raise FileNotFoundError(f"Prepared dataset missing: {self.data_root / spec['dataset']}")
        for prefix in ("jar", "asts") if require_layout else ("jar",):
            result[prefix + "_checkpoint"] = str(self.checkpoint(spec[prefix + "_checkpoint"], spec[prefix + "_checkpoint_hash"]))
        return result

    def manifest(self, adaptation_seed=0):
        return read_json(self.profile(adaptation_seed) / "manifest.json")

    def profile(self, adaptation_seed=0):
        path = self.root / f"pilot-random_control-s{adaptation_seed}"
        if not (path / "manifest.json").is_file():
            raise FileNotFoundError(path / "manifest.json")
        return path

    def trajectory(self, spec, selector, adaptation_seed=0):
        name = digest([spec["sample_id"], int(spec["master_seed"])])[:24]
        path = self.profile(adaptation_seed) / spec["dataset"] / name / "budget-0.4" / selector
        if not (path / "metrics.json").is_file():
            raise FileNotFoundError(path / "metrics.json")
        return path


def selected_specs(manifest, profile="full"):
    """Smoke covers one record/selection seed per dataset; full uses all rows."""
    tasks = manifest["tasks"]
    if profile == "full":
        return tasks
    if profile != "smoke":
        raise ValueError("Profile must be smoke or full")
    selected = {}
    for task in sorted(tasks, key=lambda s: (s["dataset"], s["sample_id"], int(s["master_seed"]))):
        selected.setdefault(task["dataset"], task)
    return list(selected.values())
