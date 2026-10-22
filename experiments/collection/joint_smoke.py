"""Runnable synthetic plumbing check, explicitly NOT a real dataset benchmark.

    python -m experiments.collection.joint_smoke --output artifacts/jar-smoke
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import numpy as np

from collectbench.utils import atomic_json, file_hash, read_json


def make_fixture(root):
    # movement_rss is used solely to exercise the existing grouped-dataset adapter.
    # Release and measurement_kind prevent these generated data being represented
    # as a published Movement RSS benchmark.
    directory = Path(root) / "movement_rss"
    directory.mkdir(parents=True)
    rng = np.random.default_rng(124)
    values, records = [], []
    axis = np.linspace(0., 2. * np.pi, 8)
    for split, count in (("train", 12), ("val", 20), ("test", 2)):
        for j in range(count):
            latent = rng.normal(size=2)
            field = np.column_stack((latent[0] * np.sin(axis) + latent[1],
                                     latent[0] * np.cos(axis) - latent[1]))
            values.append(field + rng.normal(0., .05, field.shape))
            records.append(dict(sample_id=f"generated-{split}-{j}", split=split,
                                array_index=len(values) - 1, session_id=f"fixture-{split}-{j}"))
    array = np.asarray(values)
    atomic_json(directory / "metadata.json", dict(grouped_channels=True, channels=["x", "y"],
        split_counts={"train": 12, "val": 20, "test": 2}, completion_release="synthetic-jar-smoke-NOT-benchmark"))
    atomic_json(directory / "normalization.json", dict(fit_split="train",
        mean=array[:12].mean(axis=(0, 1)).tolist(), std=array[:12].std(axis=(0, 1)).tolist()))
    (directory / "index.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    np.save(directory / "values.npy", array)
    np.save(directory / "valid_mask.npy", np.ones_like(array, bool))
    atomic_json(directory / "masks/metadata.json", dict(bitorder="little", index_sha256=file_hash(directory / "index.jsonl")))
    atomic_json(directory / "masks/conditions.json", dict(conditions=[]))
    return directory


def run_smoke(output):
    from collectbench.workflows import train, tune, run
    from collectbench.artifacts import aggregate, validate_run
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError("Use a new smoke output directory; previous evidence is preserved")
    output.mkdir(parents=True)
    make_fixture(output / "fixture_data")
    suite = dict(protocol="quality-acquisition-v1", mode="fixed_budget",
        measurement_kind="synthetic-fixture-smoke", output=str(output / "runs"),
        data_root=str(output / "fixture_data"), datasets=["movement_rss"],
        methods=["joint_acquisition", "jar_random", "jar_myopic", "jar_no_impact"],
        reconstructors=["joint"], master_seeds=[0], split="test", record_limit=2,
        tuning_records=2, budget_fraction=.5, initial_fraction=.125, loss="nmae",
        groups=dict(columns=True, column_groups=2, time_segments=2),
        policy=dict(lookahead_depth=2, action_limit=2, outcome_samples=2, exploration_slot=False),
        candidates=dict(count=8, observation_tolerance=100., max_regenerations=0),
        verifier=dict(enabled=True), training_grid=[dict(kind="joint", rank=3, time_bins=8,
            hidden=16, epochs=2, episodes_per_epoch=6, actions_per_state=2, max_train_units=8)],
        execution=dict(task_seconds=120, training_seconds=120), cost_model="unit", cost_ratio=1.,
        queries={})
    atomic_json(output / "suite.json", suite)
    train(suite)
    protocol = tune(suite, output / "protocol.json")
    manifest = run(suite, protocol)
    rows = [validate_run(manifest.parent / row["directory"]) for row in read_json(manifest)["tasks"]]
    failures = [r for r in rows if r["stop_status"] not in ("budget_exhausted", "fully_observed")]
    if failures:
        raise AssertionError([(r["method"], r["stop_status"], r["stop_reason"]) for r in failures])
    if not all(r["cost_total"] <= r["budget_cap"] + 1e-9 for r in rows):
        raise AssertionError("Budget violation")
    summary = dict(purpose="synthetic plumbing check; not efficacy evidence", tasks=len(rows),
                   statuses=sorted({r["stop_status"] for r in rows}), aggregate=str(aggregate(manifest)))
    atomic_json(output / "smoke_result.json", summary)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="artifacts/jar-smoke")
    print(json.dumps(run_smoke(parser.parse_args().output), indent=2))
