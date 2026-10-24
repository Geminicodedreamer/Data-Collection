"""Portable evidence readers; never follow original absolute trajectory paths."""
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
import numpy as np


def read(path):
    return json.loads(Path(path).read_text())


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def csv_write(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def aggregate(rows, keys, fields):
    groups = defaultdict(list)
    for r in rows:
        groups[tuple(r[k] for k in keys)].append(r)
    return [dict(zip(keys, key), **{f: float(np.mean([r[f] for r in group])) for f in fields},
                 row_count=len(group)) for key, group in sorted(groups.items())]


def profiles(root, prefix="pilot"):
    return [p for p in sorted(Path(root).glob(prefix + "-*")) if p.is_dir() and (p / "results.json").exists()]


def condition(profile):
    _, name, seed = profile.name.split("-")
    return name, int(seed[1:])


def trajectory(profile, row):
    # Old absolute paths remain as immutable provenance in the JSON.
    parts = Path(row["trajectory_dir"]).parts
    start = parts.index(profile.name)
    return profile.joinpath(*parts[start + 1:])


def evidence(profile, row):
    directory = trajectory(profile, row)
    metrics = read(directory / "metrics.json")
    return metrics, np.load(directory / metrics["evidence_file"], allow_pickle=False)
