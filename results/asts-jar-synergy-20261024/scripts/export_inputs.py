"""Snapshot the exact original inputs, failed registration, and historical controls."""
import argparse
import shutil
from pathlib import Path
from common import read, save, sha, trajectory

p = argparse.ArgumentParser()
p.add_argument("--root", type=Path, required=True)
p.add_argument("--source", type=Path, required=True)
p.add_argument("--history", type=Path, required=True)
p.add_argument("--prior-failed", type=Path, required=True)
a = p.parse_args()
root = a.root.resolve()
registration = read(root / "registration.json")
specs = {s["dataset"]: s for s in registration["base_panel"]["tasks"]}
mapping = {}


def copy(src, rel, expected=None):
    src = Path(src)
    dst = root / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    actual = sha(src)
    if expected is not None:
        assert actual == expected, str(src)
    shutil.copy2(src, dst)
    assert sha(dst) == actual
    mapping[str(src)] = dict(path=rel.as_posix(), sha256=actual, bytes=src.stat().st_size)


for dataset, spec in sorted(specs.items()):
    for model, suffix in (("jar", ".json"), ("asts", ".collection.json")):
        src = Path(spec[f"{model}_checkpoint"])
        dst = Path("inputs/models") / dataset / model / src.name
        copy(src, dst, spec[f"{model}_checkpoint_hash"])
        copy(str(src) + suffix, Path(str(dst) + suffix))
    for name, expected in sorted(spec["provenance"]["expected_data_identity"]["files"].items()):
        copy(Path(spec["data_root"]) / dataset / name, Path("inputs/datasets") / dataset / name, expected)
for name in ("jar_configs.json", "frozen_protocols.json"):
    copy(a.source / "results/configuration" / name, Path("inputs/configuration") / name)
for src in sorted(a.prior_failed.rglob("*")):
    if src.is_file() and not set(src.relative_to(a.prior_failed).parts) & {"runtime", "__pycache__"}:
        copy(src, Path("prior-failed-registration") / src.relative_to(a.prior_failed))
save(root / "inputs/frozen_inputs.json", dict(files=mapping, scope="Seven full original prepared datasets, parent checkpoints/sidecars and frozen configuration; byte identities preserved"))

# Only matching 40% Random and Full trajectories are relevant to the new frozen controls.
history = a.history / "pilot"
current_keys = {(s["dataset"], s["sample_id"], s["master_seed"]) for s in registration["base_panel"]["tasks"]}
selected = []
for task in read(history / "results.json")["results"]:
    key = (task["dataset"], task["sample_id"], task["master_seed"])
    if key not in current_keys:
        continue
    for row in task.get("rows", []):
        if row["selector"] not in ("random", "jar_full") or row["budget_fraction"] != .4 or row["status"] != "completed":
            continue
        src = trajectory(history, row)
        rel = Path("history/controls") / src.relative_to(history)
        shutil.copytree(src, root / rel, dirs_exist_ok=True)
        selected.append(dict(dataset=key[0], sample_id=key[1], selection_seed=key[2], row=row, evidence_directory=rel.as_posix()))
for name in ("manifest.json", "verification.json", "results.json", "identity.json"):
    if (history / name).exists():
        copy(history / name, Path("history/original") / name)
save(root / "history/control_index.json", dict(source=str(a.history), trajectories=selected,
    note="Original immutable paths kept as provenance; use evidence_directory for portable resolution. Seoul records changed under the explicitly authorized jointly held-out registration."))
print(f"Snapshotted {len(mapping)} input/metadata files and {len(selected)} historical controls")
