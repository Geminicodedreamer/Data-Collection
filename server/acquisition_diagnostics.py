"""Build and launch paired diagnostics from the published, frozen experiment panel."""
from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from collectbench.utils import atomic_json, digest, file_hash, read_json


def remap(path, mappings):
    value = str(path)
    for old, new in sorted(mappings, key=lambda pair: -len(pair[0])):
        old = old.rstrip("/\\")
        if value == old or value.startswith(old + "/") or value.startswith(old + "\\"):
            return new.rstrip("/\\") + value[len(old):]
    return value


def checked_protocol(wrapper):
    protocol = copy.deepcopy(wrapper["data"])
    expected = protocol.pop("protocol_hash")
    if digest(protocol) != expected:
        raise ValueError("Published frozen protocol hash mismatch")
    protocol["protocol_hash"] = expected
    if protocol["selection_split"] not in ("val", "train_nested"):
        raise ValueError("Protocol was not frozen on development data")
    return protocol


def build_manifest(results, *, datasets=None, seeds=(0, 1, 2), mappings=(),
                   data_root=None, limit=None, inla_threads=2, inla_timeout=600):
    results = Path(results)
    configs = read_json(results / "configuration/jar_configs.json")
    protocols = read_json(results / "configuration/frozen_protocols.json")
    records = read_json(results / "main_records.json")
    datasets = list(datasets or configs)
    if len(set(datasets)) != len(datasets):
        raise ValueError("Dataset list must not contain duplicates")
    if not seeds or len(set(seeds)) != len(seeds) or any(s < 0 for s in seeds):
        raise ValueError("Use unique nonnegative selection seeds")
    if limit is not None and limit < 1:
        raise ValueError("Smoke panel limit must be positive")
    if inla_threads < 1 or inla_timeout <= 0:
        raise ValueError("INLA resource limits must be positive")
    tasks = []
    for dataset in datasets:
        config = copy.deepcopy(configs[dataset])
        jar = checked_protocol(protocols["jar_" + dataset])
        baseline = checked_protocol(protocols["baseline_" + dataset])
        level = "medium"
        thresholds = jar["thresholds"][dataset][level]
        if thresholds != baseline["thresholds"][dataset][level]:
            raise ValueError(f"{dataset}: JAR and ASTS original thresholds differ")
        if jar["quality_groups"] != baseline["quality_groups"]:
            raise ValueError(f"{dataset}: quality group definitions differ")
        if config.get("groups", {}) != jar["quality_groups"]:
            raise ValueError(f"{dataset}: config groups differ from frozen protocol")
        for key, default in (("loss", "nmae"), ("tolerance", 1.)):
            if config.get(key, default) != jar.get(key, default) or baseline.get(key, default) != jar.get(key, default):
                raise ValueError(f"{dataset}: {key} differs from frozen protocol")
        if jar["data_identities"][dataset] != baseline["data_identities"][dataset]:
            raise ValueError(f"{dataset}: JAR and ASTS data identities differ")
        budget = float(config["budget_fraction"])
        models = [m for m in jar["models"] if m["dataset"] == dataset and m["kind"] == "joint" and m["master_seed"] == 0]
        asts_models = [m for m in baseline["models"] if m["dataset"] == dataset and m["kind"] == "asts"
                       and m["master_seed"] == 0 and abs(float(m["rate"]) - budget) < 1e-12]
        if len(models) != 1 or len(asts_models) != 1:
            raise ValueError(f"{dataset}: expected one frozen JAR and ASTS checkpoint at budget {budget}")
        model, asts = models[0], asts_models[0]
        selected = [r for r in records if r["metrics"]["dataset"] == dataset
                    and r["metrics"]["method"] == "joint_acquisition" and r["metrics"]["master_seed"] == 0]
        ids = sorted({r["item"]["task_id"].removeprefix(dataset + "/") for r in selected})
        if not ids or len(ids) != len(selected):
            raise ValueError(f"{dataset}: missing or duplicated published panel entries")
        if limit is not None:
            ids = ids[:limit]
        # No model selection or threshold refit takes place in diagnostics.
        config.update(mode="fixed_budget", quality_level=level, initial_fraction=0.,
                      evaluation_scope="diagnostic_smoke" if limit else "acquisition_diagnostics")
        config["diagnostic_inla"] = dict(inla_threads=inla_threads, inla_timeout=inla_timeout)
        for sample_id in ids:
            for seed in seeds:
                tasks.append(dict(dataset=dataset, sample_id=sample_id, split="test",
                    data_root=str(data_root) if data_root else remap(config["data_root"], mappings),
                    layout=config.get("data_layout", "current"), thresholds=thresholds,
                    config=config, jar_checkpoint=remap(model["checkpoint"], mappings),
                    jar_checkpoint_hash=model["checkpoint_hash"],
                    asts_checkpoint=remap(asts["checkpoint"], mappings),
                    asts_checkpoint_hash=asts["checkpoint_hash"], master_seed=seed,
                    provenance=dict(jar_protocol_hash=jar["protocol_hash"], asts_protocol_hash=baseline["protocol_hash"],
                        expected_data_identity=jar["data_identities"][dataset],
                        original_jar_checkpoint=model["checkpoint"], original_asts_checkpoint=asts["checkpoint"],
                        checkpoint_training_master_seed=0, selection_seed=seed,
                        seed_interpretation="selection repetitions with the SAME trained checkpoint; not retraining seeds",
                        original_result_source_commit="9e1afebc60e2ee3c5deee31e5a1953d729cc834f")))
    return dict(schema="acquisition-diagnostics-v1", tasks=tasks,
                purpose="diagnostic attribution, not a final decoder-swapped algorithm comparison",
                smoke=limit is not None, expected_task_count=len(tasks),
                source_files={str(p.relative_to(results)): file_hash(p) for p in
                    (results/"configuration/jar_configs.json", results/"configuration/frozen_protocols.json", results/"main_records.json")},
                selection_seeds=list(seeds), checkpoint_training_master_seed=0,
                thresholds_changed=False)


def preflight(manifest, device="cuda"):
    import torch
    from collectbench.data import SparseDataset
    from methods.models import load_model
    details = dict(device=device, torch=torch.__version__, cuda_available=torch.cuda.is_available())
    if device.startswith("cuda"):
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA requested but unavailable; install the matching PyTorch build or explicitly choose --device cpu")
        torch.zeros(1, device=device).add_(1)
        torch.cuda.synchronize(device)
        details["gpu"] = torch.cuda.get_device_name(device)
    checked = set()
    for task in manifest["tasks"]:
        for kind in ("jar", "asts"):
            checkpoint = task[kind + "_checkpoint"]
            if checkpoint in checked:
                continue
            if file_hash(checkpoint) != task[kind + "_checkpoint_hash"]:
                raise ValueError("Checkpoint hash mismatch: " + checkpoint)
            if kind == "jar":
                load_model(checkpoint, device=device)
            else:
                metadata = read_json(checkpoint + ".collection.json")
                if metadata["checkpoint_hash"] != task["asts_checkpoint_hash"] or metadata["method"] != "asts":
                    raise ValueError("ASTS training sidecar mismatch")
            checked.add(checkpoint)
        key = (task["dataset"], task["data_root"], task["layout"])
        if key in checked:
            continue
        source = SparseDataset(task["dataset"], "test", task["data_root"], task["layout"])
        expected = task["provenance"]["expected_data_identity"]
        if source.identity(True)["data_hash"] != expected["data_hash"]:
            raise ValueError("Dataset differs from published frozen experiment: " + task["dataset"])
        wanted = {t["sample_id"] for t in manifest["tasks"] if t["dataset"] == task["dataset"]}
        if not wanted <= source.by_id.keys():
            raise ValueError("Published sample panel missing in dataset")
        checked.add(key)
    executable = shutil.which("Rscript")
    if executable is None:
        raise RuntimeError("Rscript missing from PATH; activate the existing server R-INLA environment")
    env = os.environ.copy()
    env.setdefault("R_LIBS_USER", str(ROOT / "baselines/asts/.R/library"))
    result = subprocess.run([executable, "--vanilla", "-e", "stopifnot(requireNamespace('INLA', quietly=TRUE)); cat(as.character(packageVersion('INLA')))"],
                            capture_output=True, text=True, env=env, timeout=90)
    if result.returncode:
        raise RuntimeError("R-INLA preflight failed: " + result.stderr[-3000:])
    details.update(inla_version=result.stdout.strip(), task_count=len(manifest["tasks"]), checkpoints_verified=True,
                   data_hashes_verified=True, thresholds_changed=False)
    return details


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    build = sub.add_parser("build")
    build.add_argument("--results", default=str(ROOT / "results"))
    build.add_argument("--manifest", required=True)
    build.add_argument("--datasets", nargs="+")
    build.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    build.add_argument("--path-map", action="append", default=[], metavar="OLD=NEW")
    build.add_argument("--data-root")
    build.add_argument("--limit-per-dataset", type=int)
    build.add_argument("--inla-threads", type=int, default=2)
    build.add_argument("--inla-timeout", type=float, default=600)
    check = sub.add_parser("check")
    check.add_argument("--manifest", required=True)
    check.add_argument("--device", default="cuda")
    check.add_argument("--report")
    args = parser.parse_args()
    if args.action == "build":
        mappings = []
        for value in args.path_map:
            if "=" not in value:
                parser.error("--path-map must have OLD=NEW form")
            old, new = value.split("=", 1)
            if not old or not new:
                parser.error("--path-map prefixes cannot be empty")
            mappings.append((old, new))
        manifest = build_manifest(args.results, datasets=args.datasets, seeds=args.seeds, mappings=mappings,
                                  data_root=args.data_root, limit=args.limit_per_dataset,
                                  inla_threads=args.inla_threads, inla_timeout=args.inla_timeout)
        destination = Path(args.manifest)
        if destination.exists() and read_json(destination) != manifest:
            raise ValueError("Manifest already exists with different settings; use a new path")
        atomic_json(destination, manifest)
        suites = destination.with_name(destination.stem + ".suites")
        for dataset in sorted({t["dataset"] for t in manifest["tasks"]}):
            task = next(t for t in manifest["tasks"] if t["dataset"] == dataset)
            suite = copy.deepcopy(task["config"])
            suite.update(datasets=[dataset], data_root=task["data_root"])
            atomic_json(suites / (dataset + ".json"), suite)
        print(json.dumps(dict(manifest=str(destination), tasks=len(manifest["tasks"]), smoke=manifest["smoke"])))
    else:
        report = preflight(read_json(args.manifest), args.device)
        if args.report:
            atomic_json(args.report, report)
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
