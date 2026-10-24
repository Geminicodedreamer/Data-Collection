"""Register a development-only, JAR-only controlled selection-value study."""
from __future__ import annotations

import argparse
import copy
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from collectbench.development import checkpoint_training_ids
from collectbench.selection_value_diagnostics import ARMS, KNOWN_ARMS, SCHEMA, checked_settings
from collectbench.utils import atomic_json, digest, file_hash, read_json
from server.action_value_diagnostics import checked_validation_protocol
from server.acquisition_diagnostics import remap

PROFILES = {
    "smoke": dict(datasets=["movement_rss"], limit=1, seeds=[0], budgets=[.4]),
    "pilot": dict(datasets=None, limit=2, seeds=[0, 1], budgets=[.2, .4]),
}


def build_manifest(results, *, profile="pilot", datasets=None, seeds=None, limit=None,
                   budgets=None, mappings=(), data_root=None, include_probes=True, arms=None):
    if profile not in PROFILES:
        raise ValueError("Use smoke or pilot; a larger study requires a new registration")
    defaults = PROFILES[profile]
    results = Path(results)
    configs = read_json(results / "configuration/jar_configs.json")
    protocols = read_json(results / "configuration/frozen_protocols.json")
    chosen = datasets if datasets is not None else defaults["datasets"]
    chosen = list(configs if chosen is None else chosen)
    seeds = list(defaults["seeds"] if seeds is None else seeds)
    limit = defaults["limit"] if limit is None else limit
    if not chosen or len(chosen) != len(set(chosen)) or set(chosen) - set(configs):
        raise ValueError("Specify unique registered datasets")
    if not seeds or len(seeds) != len(set(seeds)) or any(type(s) is not int or s < 0 for s in seeds):
        raise ValueError("Specify unique nonnegative selection seeds")
    if type(limit) is not int or limit < 1:
        raise ValueError("Positive source-record limit required")
    settings = checked_settings(dict(arms=list(ARMS if arms is None else arms),
        budget_fractions=list(defaults["budgets"] if budgets is None else budgets)))
    tasks, panels = [], {}
    for dataset in chosen:
        original = configs[dataset]
        config = copy.deepcopy(original)
        protocol = checked_validation_protocol(protocols["jar_" + dataset])
        for key, fallback in (("groups", {}), ("policy", {}), ("loss", "nmae"), ("tolerance", 1.)):
            expected_key = "quality_groups" if key == "groups" else key
            if config.get(key, fallback) != protocol.get(expected_key, fallback):
                raise ValueError(dataset + ": configuration differs from frozen " + key)
        if config.get("loss", "nmae") != "nmae" or config.get("cost_model", "unit") != "unit":
            raise ValueError("This controlled panel requires NMAE and unit prices")
        models = [m for m in protocol["models"] if m["dataset"] == dataset
                  and m["kind"] == "joint" and m["master_seed"] == 0]
        if len(models) != 1:
            raise ValueError(dataset + ": require exactly one frozen training-seed-0 JAR model")
        model = models[0]
        trained = checkpoint_training_ids(model["metadata"], "jar", dataset)
        development = protocol["selection_sources"][dataset]
        eligible = set(development["ids"]) - trained
        # Same metadata-only ordering as the prior pilot; no outcomes select records.
        ids = sorted(eligible, key=lambda sample: digest(["jar-action-value-panel-v1", dataset, sample]))[:limit]
        if not ids:
            raise ValueError(dataset + ": no held-out development records")
        thresholds = copy.deepcopy(protocol["thresholds"][dataset]["medium"])
        if not thresholds or any(not math.isfinite(float(v)) or v <= 0 for v in thresholds.values()):
            raise ValueError("Positive finite frozen thresholds required")
        panels[dataset] = dict(ids=ids, split=development["split"], available=len(development["ids"]),
            eligible=len(eligible), excluded_training_overlap_ids=sorted(set(development["ids"]) & trained),
            selection_source_hash=digest(development), floored_groups=[g for g, e in thresholds.items() if e <= 1e-6])
        config.pop("sample_manifest", None)
        config.update(mode="fixed_budget", split=development["split"], quality_level="medium",
            initial_fraction=0., evaluation_scope="selection_value_development_diagnostics",
            verifier=dict(config.get("verifier", {}), enabled=False))
        for sample in ids:
            for seed in seeds:
                tasks.append(dict(dataset=dataset, sample_id=sample, master_seed=seed, split=development["split"],
                    layout=config.get("data_layout", "current"),
                    data_root=str(data_root) if data_root else remap(config["data_root"], mappings),
                    config=copy.deepcopy(config), thresholds=copy.deepcopy(thresholds),
                    jar_checkpoint=remap(model["checkpoint"], mappings), jar_checkpoint_hash=model["checkpoint_hash"],
                    jar_metadata_hash=digest({k: v for k, v in model["metadata"].items() if k != "checkpoint_hash"}),
                    provenance=dict(jar_protocol_hash=protocol["protocol_hash"],
                        threshold_protocol_hash=protocol["protocol_hash"],
                        expected_data_identity=copy.deepcopy(protocol["data_identities"][dataset]),
                        development_source=copy.deepcopy(development),
                        checkpoint_training_records=dict(jar=sorted(trained)),
                        source_config_hash=digest(original), original_jar_checkpoint=model["checkpoint"],
                        checkpoint_training_master_seed=0, selection_seed=seed,
                        seed_interpretation="selection repeats with one frozen checkpoint, not independent training runs")))
    probes = dict(enabled=include_probes, source_budget_fraction=.4,
        state_selectors=["random", "jar_full"], state_fractions=[0., .2], random_probes=4)
    if include_probes and .4 not in settings["budget_fractions"]:
        raise ValueError("Matched-state probes require the registered .4 trajectory")
    if include_probes and not set(probes["state_selectors"]) <= set(settings["arms"]):
        raise ValueError("Matched-state probes require random and jar_full source arms")
    manifest = dict(schema=SCHEMA, requested_profile=profile, tasks=tasks, selection_value=settings,
        matched_state_probes=probes, validation_panel=panels, selection_seeds=seeds,
        expected_task_count=len(tasks), expected_trajectory_count=len(tasks)*len(settings["arms"])*len(settings["budget_fractions"]),
        thresholds_changed=False, checkpoint_training_master_seed=0, test_records_evaluated=0,
        purpose="diagnose selected-report value at identical decoder, state, price and budget; outcomes may favor random",
        questions=[
            "Does full JAR beat random on NMAE, worst-group ratio, or neither at equal spending?",
            "Does changing the objective or replacing learned-sigma scoring with sampled reconstruction error change this?",
            "At the same paid state, do chosen reports help directly, improve unpurchased entries, or harm reconstruction?"],
        frozen_protocol="original thresholds, one checkpoint per dataset, development records only",
        candidate_protocol="fresh_conditioned_worlds_no_rejection_gate",
        source_files={p.relative_to(results).as_posix(): file_hash(p) for p in (
            results / "configuration/jar_configs.json", results / "configuration/frozen_protocols.json")})
    validate_manifest(manifest)
    return manifest


def validate_manifest(manifest):
    if manifest.get("schema") != SCHEMA or not manifest.get("tasks"):
        raise ValueError("Require nonempty selection-value manifest")
    settings = checked_settings(manifest["selection_value"])
    if manifest["expected_task_count"] != len(manifest["tasks"]):
        raise ValueError("Task count mismatch")
    if manifest["expected_trajectory_count"] != len(manifest["tasks"])*len(settings["arms"])*len(settings["budget_fractions"]):
        raise ValueError("Trajectory count mismatch")
    seen = set()
    for task in manifest["tasks"]:
        key = task["dataset"], task["sample_id"], task["master_seed"]
        if key in seen:
            raise ValueError("Duplicate task")
        seen.add(key)
        panel = manifest["validation_panel"][task["dataset"]]
        source = task["provenance"]["development_source"]
        if (task["split"] not in ("val", "train_nested") or task["split"] != source["split"]
                or task["split"] != panel["split"] or task["split"] != task["config"]["split"]):
            raise ValueError("Test and unrestricted training splits are forbidden in development diagnosis")
        if task["sample_id"] not in source["ids"] or task["sample_id"] not in panel["ids"]:
            raise ValueError("Sample outside frozen development panel")
        if task["sample_id"] in task["provenance"]["checkpoint_training_records"]["jar"]:
            raise ValueError("Sample overlaps checkpoint training population")
        if task["master_seed"] not in manifest["selection_seeds"]:
            raise ValueError("Unregistered selection seed")
        if not isinstance(task.get("jar_metadata_hash"), str) or len(task["jar_metadata_hash"]) != 64:
            raise ValueError("Register frozen checkpoint metadata as well as weights")
    expected = {(d, sample, seed) for d, panel in manifest["validation_panel"].items()
                for sample in panel["ids"] for seed in manifest["selection_seeds"]}
    if seen != expected:
        raise ValueError("Incomplete registered sample-seed matrix")


def preflight(manifest, device="cuda"):
    import numpy as np
    import torch
    from collectbench.selection_value_diagnostics import runtime_identity
    from collectbench.data import SparseDataset, build_task
    from collectbench.development import partition_training
    from collectbench.oracle import ObservationOracle
    from methods.models import load_model
    validate_manifest(manifest)
    runtime = runtime_identity(device)
    if str(device).startswith("cuda"):
        torch.zeros(1, device=device).add_(1)
        torch.cuda.synchronize(device)
    sources, checkpoints, inference = {}, {}, set()
    for spec in manifest["tasks"]:
        key = spec["dataset"], spec["data_root"], spec["split"], spec["layout"]
        expected = spec["provenance"]["expected_data_identity"]
        if key not in sources:
            dataset = SparseDataset(spec["dataset"], "train" if spec["split"] == "train_nested" else "val",
                                    spec["data_root"], spec["layout"])
            if spec["split"] == "train_nested":
                _, dataset.records = partition_training(dataset.records)
                dataset.by_id = {r["sample_id"]: r for r in dataset.records}
            if expected.get("hash_scope") != "full" or dataset.identity(full_hashes=True)["data_hash"] != expected["data_hash"]:
                raise ValueError("Development data differs from frozen protocol")
            sources[key] = dataset
        dataset = sources[key]
        if spec["sample_id"] not in dataset.by_id:
            raise ValueError("Sample not present in actual held-out partition")
        if not set(spec["provenance"]["development_source"]["ids"]).issubset(dataset.by_id):
            raise ValueError("Frozen development population differs from actual partition")
        path = spec["jar_checkpoint"]
        if path not in checkpoints:
            if file_hash(path) != spec["jar_checkpoint_hash"]:
                raise ValueError("Checkpoint hash mismatch")
            meta = read_json(path + ".json")
            if digest({k: v for k, v in meta.items() if k != "checkpoint_hash"}) != spec["jar_metadata_hash"]:
                raise ValueError("Checkpoint metadata differs from frozen protocol")
            if (meta.get("data_hash") != expected["data_hash"]
                    or meta.get("normalization_hash") != expected["files"]["normalization.json"]
                    or meta.get("source_index_hash") != expected["files"]["index.jsonl"]
                    or meta.get("fit_split") != "train"):
                raise ValueError("Checkpoint data or training provenance mismatch")
            trained = checkpoint_training_ids(meta, "jar", spec["dataset"])
            if trained != set(spec["provenance"]["checkpoint_training_records"]["jar"]):
                raise ValueError("Checkpoint training population changed")
            if trained & set(manifest["validation_panel"][spec["dataset"]]["ids"]):
                raise ValueError("Checkpoint overlaps development panel")
            checkpoints[path] = load_model(path, device=device)
        model = checkpoints[path]
        if spec["dataset"] not in inference:
            cfg = copy.deepcopy(spec["config"])
            cfg["budget_fraction"] = max(manifest["selection_value"]["budget_fractions"])
            task, truth, _ = build_task(dataset, spec["sample_id"], spec["thresholds"], cfg, spec["master_seed"])
            oracle = ObservationOracle(task, truth)
            if task.initial_units:
                oracle.acquire(np.asarray(task.initial_units, int), "initial")
            pred = model.infer(task, oracle.state()).prediction
            if not np.isfinite(pred).all():
                raise ValueError("Frozen decoder produced nonfinite predictions")
            inference.add(spec["dataset"])
    return dict(status="passed", runtime=runtime, task_count=len(manifest["tasks"]),
        expected_trajectory_count=manifest["expected_trajectory_count"], actual_inference_datasets=sorted(inference),
        checkpoints_verified=True, actual_development_partitions_verified=True, data_hashes_verified=True,
        thresholds_changed=False, test_records_evaluated=0, manifest_hash=digest(manifest))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    build = commands.add_parser("build")
    build.add_argument("--results", default=str(ROOT / "results"))
    build.add_argument("--manifest", required=True)
    build.add_argument("--profile", choices=PROFILES, default="pilot")
    build.add_argument("--datasets", nargs="+")
    build.add_argument("--seeds", nargs="+", type=int)
    build.add_argument("--limit-per-dataset", type=int)
    build.add_argument("--budget-fractions", nargs="+", type=float)
    build.add_argument("--arms", nargs="+", choices=KNOWN_ARMS,
                       help="Explicit registered arms; defaults to the original nine v3 controls")
    build.add_argument("--path-map", action="append", default=[])
    build.add_argument("--data-root")
    build.add_argument("--without-probes", action="store_true")
    check = commands.add_parser("check")
    check.add_argument("--manifest", required=True)
    check.add_argument("--device", default="cuda")
    check.add_argument("--report", required=True)
    args = parser.parse_args(argv)
    if args.action == "build":
        mappings = [value.split("=", 1) for value in args.path_map]
        if any(len(value) != 2 or not all(value) for value in mappings):
            raise ValueError("Use --path-map OLD=NEW")
        manifest = build_manifest(args.results, profile=args.profile, datasets=args.datasets, seeds=args.seeds,
            limit=args.limit_per_dataset, budgets=args.budget_fractions, mappings=mappings, data_root=args.data_root,
            include_probes=not args.without_probes, arms=args.arms)
        atomic_json(args.manifest, manifest)
        print(json.dumps({k: manifest[k] for k in ("requested_profile", "expected_task_count", "expected_trajectory_count",
                                                   "selection_value", "matched_state_probes")}, indent=2))
    else:
        result = preflight(read_json(args.manifest), args.device)
        atomic_json(args.report, result)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
