from __future__ import annotations
import hashlib
import json
import os
import platform
import subprocess
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]

def plain(value):
    if isinstance(value, np.ndarray):
        return plain(value.tolist())
    if isinstance(value, np.generic):
        return plain(value.item())
    if isinstance(value, float) and not np.isfinite(value):
        return None
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    return value

def canonical(value):
    return json.dumps(plain(value), sort_keys=True, separators=(",", ":"), allow_nan=False).encode()

def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()

def array_hash(value):
    a = np.ascontiguousarray(value)
    h = hashlib.sha256(canonical([a.shape, a.dtype.str]))
    h.update(a.tobytes())
    return h.hexdigest()

def file_hash(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(plain(value), f, sort_keys=True, indent=2, allow_nan=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(temporary, path)

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def seed_for(master, *names):
    return int.from_bytes(hashlib.sha256(canonical([master, *names])).digest()[:8], "little")

def environment():
    from importlib.metadata import distributions
    packages = sorted((str(d.metadata.get("Name") or ""), d.version) for d in distributions())
    return dict(python=sys.version, platform=platform.platform(), executable=sys.executable,
                cpu_count=os.cpu_count(),cuda_visible_devices=os.environ.get("CUDA_VISIBLE_DEVICES"),packages=packages)

def source_identity():
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                         stderr=subprocess.DEVNULL, text=True).strip()
    except (OSError, subprocess.SubprocessError):
        exported=ROOT/"DEPLOYMENT_SOURCE.json"
        commit=read_json(exported).get("base_commit","unversioned") if exported.exists() else "unversioned"
    paths = []
    for folder in ("collectbench", "methods", "experiments/collection", "baselines"):
        paths.extend(p for p in (ROOT / folder).rglob("*")
                     if p.suffix in (".py", ".json", ".yaml", ".tex", ".R", ".r", ".toml") and "__pycache__" not in p.parts and ".git" not in p.parts and ".verification" not in p.parts)
    return dict(source_commit=commit, code_hash=digest({p.relative_to(ROOT).as_posix(): file_hash(p)
                                                       for p in sorted(paths)}))

def readonly(value, dtype=None):
    a = np.array(value, dtype=dtype, copy=True)
    a.flags.writeable = False
    return a
