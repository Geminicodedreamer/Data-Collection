"""Register held-out development JAR action diagnostics with frozen identities."""
from __future__ import annotations

import argparse
import copy
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from collectbench.threshold_audit import _validate_protocol, load_protocols
from collectbench.development import checkpoint_training_ids as training_ids
from collectbench.action_value_study import build_study, resolve_profile, validate_study
from collectbench.utils import atomic_json, digest, file_hash, read_json
from server.acquisition_diagnostics import remap


SCHEMA = "jar-action-value-diagnostics-v1"
PANEL_RULE = "sha256-of-panel-version-dataset-sample-id"
DEFAULT_DIAGNOSTIC = dict(state_fractions=[0., .1, .2, .3],
                          state_selectors=["random", "asts", "jar_full"],
                          random_batches=4, max_single_units=32)


def checked_validation_protocol(value):
    protocol = copy.deepcopy(value.get("data", value))
    _validate_protocol(protocol)
    if not protocol.get("selection_sources"):
        raise ValueError("Action diagnostics require an explicitly frozen development source")
    for source in protocol["selection_sources"].values():
        ids = source.get("ids", [])
        if source.get("split") not in ("val", "train_nested") or not ids or len(ids) != len(set(ids)):
            raise ValueError("Frozen development sources must contain unique held-out IDs")
    return protocol


def _revision_map(path):
    if path is None:
        return {}
    revisions = {}
    for raw in load_protocols(path).values():
        protocol = checked_validation_protocol(raw)
        for dataset in protocol["thresholds"]:
            if dataset in revisions:
                raise ValueError("More than one revised threshold protocol for " + dataset)
            revisions[dataset] = protocol
    return revisions


def validate_diagnostic(settings):
    if set(settings) != set(DEFAULT_DIAGNOSTIC):
        raise ValueError("Diagnostic settings must explicitly declare states, selectors and action limits")
    fractions = settings["state_fractions"]
    if not fractions or any(isinstance(x, bool) or not isinstance(x, (int, float))
            or not math.isfinite(x) or x < 0 or x >= 1 for x in fractions):
        raise ValueError("Use finite state fractions in [0,1)")
    if any(a >= b for a, b in zip(fractions, fractions[1:])):
        raise ValueError("State fractions must be strictly increasing and unique")
    selectors = settings["state_selectors"]
    if not selectors or len(set(selectors)) != len(selectors) or set(selectors) - {"random", "asts", "jar_full"}:
        raise ValueError("Use unique random, asts, or jar_full state selectors")
    for name in ("random_batches", "max_single_units"):
        if type(settings[name]) is not int or not 1 <= settings[name] <= 128:
            raise ValueError(f"{name} must be an integer in [1,128]")


def build_manifest(results, *, datasets=None, seeds=(0, 1, 2), mappings=(), data_root=None,
                   limit=8, threshold_protocol=None, diagnostic=None, study_profile=None,
                   study_overrides=()):
    results = Path(results)
    configs = read_json(results / "configuration/jar_configs.json")
    protocols = read_json(results / "configuration/frozen_protocols.json")
    datasets = list(configs if datasets is None else datasets)
    if not datasets or len(set(datasets)) != len(datasets) or set(datasets) - set(configs):
        raise ValueError("Use unique datasets present in the published JAR configuration")
    if not seeds or len(set(seeds)) != len(seeds) or any(type(s) is not int or s < 0 for s in seeds):
        raise ValueError("Use unique nonnegative selection seeds")
    if type(limit) is not int or limit < 1:
        raise ValueError("Validation record limit must be a positive integer")
    settings = copy.deepcopy(DEFAULT_DIAGNOSTIC if diagnostic is None else diagnostic)
    validate_diagnostic(settings)
    revisions = _revision_map(threshold_protocol)
    tasks, panels, changed = [], {}, False
    for dataset in datasets:
        config = copy.deepcopy(configs[dataset])
        jar = checked_validation_protocol(protocols["jar_" + dataset])
        baseline = checked_validation_protocol(protocols["baseline_" + dataset])
        if jar["thresholds"][dataset]["medium"] != baseline["thresholds"][dataset]["medium"]:
            raise ValueError(dataset + ": original JAR and ASTS thresholds differ")
        for protocol in (baseline,):
            if protocol["quality_groups"] != jar["quality_groups"]:
                raise ValueError(dataset + ": frozen quality groups differ")
            if protocol["data_identities"][dataset] != jar["data_identities"][dataset]:
                raise ValueError(dataset + ": frozen data identities differ")
            for key, default in (("loss", "nmae"), ("tolerance", 1.)):
                if protocol.get(key, default) != jar.get(key, default):
                    raise ValueError(dataset + ": frozen " + key + " differs")
        if config.get("groups", {}) != jar["quality_groups"]:
            raise ValueError(dataset + ": config quality groups differ from frozen protocol")
        for key, default in (("loss", "nmae"), ("tolerance", 1.)):
            if config.get(key, default) != jar.get(key, default):
                raise ValueError(dataset + ": config " + key + " differs from frozen protocol")
        if config.get("policy", {}) != jar.get("policy", {}):
            raise ValueError(dataset + ": search settings differ from frozen protocol")
        selected_protocol = revisions.get(dataset, jar)
        if dataset in revisions:
            from collectbench.threshold_revision import revise_thresholds
            revision = selected_protocol.get("threshold_revision", {})
            parent = revision.get("parent_protocol_hash")
            if parent != jar["protocol_hash"]:
                raise ValueError(dataset + ": revised thresholds must name the original JAR parent protocol")
            for key in ("quality_groups", "loss", "tolerance"):
                if selected_protocol.get(key) != jar.get(key):
                    raise ValueError(dataset + ": revised " + key + " differs from the original contract")
            if selected_protocol.get("data_identities", {}).get(dataset) != jar["data_identities"][dataset]:
                raise ValueError(dataset + ": revised protocol data identity differs")
            if selected_protocol.get("selection_sources", {}).get(dataset) != jar["selection_sources"][dataset]:
                raise ValueError(dataset + ": revised thresholds must preserve the validation source")
            if "declaration" not in revision or selected_protocol != revise_thresholds(
                    jar, revision["declaration"], source_provenance=revision.get("provenance")):
                raise ValueError(dataset + ": threshold revision differs from its declared provenance")
        thresholds = copy.deepcopy(selected_protocol["thresholds"][dataset]["medium"])
        if not thresholds or any(not math.isfinite(float(x)) or float(x) <= 0 for x in thresholds.values()):
            raise ValueError(dataset + ": positive finite thresholds required")
        changed |= thresholds != jar["thresholds"][dataset]["medium"]
        budget = float(config["budget_fraction"])
        if any(x >= budget for x in settings["state_fractions"]):
            raise ValueError(dataset + ": diagnostic states must leave some acquisition budget")
        models = [m for m in jar["models"] if m["dataset"] == dataset and m["kind"] == "joint" and m["master_seed"] == 0]
        asts_models = [m for m in baseline["models"] if m["dataset"] == dataset and m["kind"] == "asts"
                       and m["master_seed"] == 0 and abs(float(m["rate"]) - budget) < 1e-12]
        if len(models) != 1 or len(asts_models) != 1:
            raise ValueError(dataset + ": expected one frozen training-seed-0 JAR and ASTS checkpoint")
        model, asts = models[0], asts_models[0]
        development = jar["selection_sources"][dataset]
        jar_train = training_ids(model["metadata"], "jar", dataset)
        asts_train = training_ids(asts["metadata"], "asts", dataset)
        excluded = sorted(set(development["ids"]) & (jar_train | asts_train))
        eligible = set(development["ids"]) - jar_train - asts_train
        ids = sorted(eligible, key=lambda value: digest(["jar-action-value-panel-v1", dataset, value]))[:limit]
        if not ids:
            raise ValueError(dataset + ": no development records disjoint from both checkpoint training populations")
        panels[dataset] = dict(split=development["split"], ids=ids, available=len(development["ids"]),
                               eligible=len(eligible), excluded_training_overlap_ids=excluded,
                               selection_source_hash=digest(jar["selection_sources"][dataset]))
        # Remove the historical test-panel pointer so it cannot be reused accidentally.
        config.pop("sample_manifest", None)
        config.update(mode="fixed_budget", split=development["split"], quality_level="medium", initial_fraction=0.,
                      evaluation_scope="validation_action_diagnostics",
                      verifier=dict(config.get("verifier", {}), enabled=False))
        for sample_id in ids:
            for seed in seeds:
                tasks.append(dict(dataset=dataset, sample_id=sample_id, split=development["split"],
                    data_root=str(data_root) if data_root else remap(config["data_root"], mappings),
                    layout=config.get("data_layout", "current"), thresholds=copy.deepcopy(thresholds),
                    config=copy.deepcopy(config), diagnostic=copy.deepcopy(settings),
                    jar_checkpoint=remap(model["checkpoint"], mappings), jar_checkpoint_hash=model["checkpoint_hash"],
                    asts_checkpoint=remap(asts["checkpoint"], mappings), asts_checkpoint_hash=asts["checkpoint_hash"],
                    master_seed=seed, provenance=dict(jar_protocol_hash=jar["protocol_hash"],
                        asts_protocol_hash=baseline["protocol_hash"], threshold_protocol_hash=selected_protocol["protocol_hash"],
                        threshold_parent_protocol_hash=jar["protocol_hash"] if dataset in revisions else None,
                        expected_data_identity=copy.deepcopy(jar["data_identities"][dataset]),
                        development_source=copy.deepcopy(development),
                        checkpoint_training_records=dict(jar=sorted(jar_train), asts=sorted(asts_train)),
                        validation_selection_source_hash=panels[dataset]["selection_source_hash"],
                        source_config_hash=digest(configs[dataset]),
                        original_jar_checkpoint=model["checkpoint"], original_asts_checkpoint=asts["checkpoint"],
                        checkpoint_training_master_seed=0, selection_seed=seed,
                        seed_interpretation="selection repetitions with the SAME trained checkpoint; not retraining seeds",
                        original_result_source_commit="9e1afebc60e2ee3c5deee31e5a1953d729cc834f")))
    source_files = {p.relative_to(results).as_posix(): file_hash(p) for p in
                    (results / "configuration/jar_configs.json", results / "configuration/frozen_protocols.json")}
    manifest = dict(schema=SCHEMA, tasks=tasks, diagnostic=settings, expected_task_count=len(tasks),
                purpose="held-out development action-value diagnosis; not final test performance or improvement evidence",
                validation_panel=panels, panel_rule=PANEL_RULE, limit_per_dataset=limit,
                selection_seeds=list(seeds), checkpoint_training_master_seed=0,
                source_files=source_files, thresholds_changed=changed, test_records_evaluated=0,
                threshold_revision=None if threshold_protocol is None else
                    dict(path=str(threshold_protocol), sha256=file_hash(threshold_protocol)),
                inla_required=False)
    # Preserve the historical Python API's explicit limit/seeds behavior, while the CLI
    # defaults to a much smaller purposeful pilot. API calls are honestly labeled custom.
    overrides = list(study_overrides) if study_profile is not None else ["direct_build_manifest_api"]
    study = build_study(requested_profile=study_profile or "expanded", explicit_overrides=overrides,
        diagnostic=settings, validation_panel=panels, selection_seeds=seeds,
        limit_per_dataset=limit, tasks=tasks, thresholds_changed=changed)
    manifest.update(study=study, study_hash=digest(study))
    for task in tasks:
        task["config"]["action_value_study_hash"] = manifest["study_hash"]
        task["provenance"]["action_value_study_hash"] = manifest["study_hash"]
    validate_study(manifest)
    return manifest


def validate_manifest(manifest):
    if manifest.get("schema") != SCHEMA or not manifest.get("tasks"):
        raise ValueError("A nonempty JAR validation action-diagnostic manifest is required")
    validate_diagnostic(manifest["diagnostic"])
    if manifest.get("expected_task_count") != len(manifest["tasks"]):
        raise ValueError("Manifest task count mismatch")
    validate_study(manifest)
    seen = set()
    for task in manifest["tasks"]:
        key = (task["dataset"], task["sample_id"], task["master_seed"])
        if key in seen:
            raise ValueError("Duplicate diagnostic task")
        seen.add(key)
        panel = manifest["validation_panel"].get(task["dataset"], {})
        split = task.get("split")
        if split not in ("val", "train_nested") or task["config"].get("split") != split or panel.get("split") != split:
            raise ValueError("Action diagnostics forbid test or unrestricted train records")
        development = task["provenance"]["development_source"]
        if development["split"] != split or task["sample_id"] not in development["ids"]:
            raise ValueError("Task is outside the frozen development source")
        if any(task["sample_id"] in ids for ids in task["provenance"]["checkpoint_training_records"].values()):
            raise ValueError("Task overlaps a frozen checkpoint's training population")
        if task["sample_id"] not in panel.get("ids", []):
            raise ValueError("Task is outside the registered validation panel")
        if task.get("diagnostic") != manifest["diagnostic"]:
            raise ValueError("Per-task diagnostic settings differ from registered settings")
        if task["master_seed"] not in manifest["selection_seeds"]:
            raise ValueError("Unregistered selection seed")
        if task["provenance"]["checkpoint_training_master_seed"] != 0:
            raise ValueError("This diagnostic must reuse the frozen training-seed-0 checkpoints")


def preflight(manifest, device="cuda"):
    import torch
    from collectbench.data import SparseDataset
    from collectbench.development import partition_training
    from methods.models import load_model
    from baselines.asts.baseline import ASTS

    validate_manifest(manifest)
    report = dict(device=device, torch=torch.__version__, cuda_available=torch.cuda.is_available())
    if device.startswith("cuda"):
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA requested but unavailable; fix PyTorch or explicitly choose --device cpu")
        torch.zeros(1, device=device).add_(1)
        torch.cuda.synchronize(device)
        report["gpu"] = torch.cuda.get_device_name(device)
    sources, checked = {}, set()
    for task in manifest["tasks"]:
        expected = task["provenance"]["expected_data_identity"]
        key = (task["dataset"], task["data_root"], task.get("layout", "current"), task["split"])
        if key not in sources:
            source = SparseDataset(task["dataset"], "val" if task["split"] == "val" else "train",
                                   task["data_root"], task.get("layout", "current"))
            if task["split"] == "train_nested":
                _, records = partition_training(source.records)
                source.records = records
                source.by_id = {r["sample_id"]: r for r in records}
            sources[key] = (source, source.identity(full_hashes=True))
        source, identity = sources[key]
        if identity["data_hash"] != expected["data_hash"]:
            raise ValueError("Dataset differs from frozen experiment: " + task["dataset"])
        expected_split = "val" if task["split"] == "val" else "train"
        if task["sample_id"] not in source.by_id or source.by_id[task["sample_id"]].get("split") != expected_split:
            raise ValueError("Actual source record is not in the safe development partition: " + task["sample_id"])
        if not set(task["provenance"]["development_source"]["ids"]).issubset(source.by_id):
            raise ValueError("Frozen development IDs differ from the actual safe source partition")
        for kind in ("jar", "asts"):
            path, expected_hash = task[kind + "_checkpoint"], task[kind + "_checkpoint_hash"]
            checkpoint_key = (kind, path, expected_hash, task["dataset"], expected["data_hash"],
                              float(task["config"]["budget_fraction"]))
            if checkpoint_key in checked:
                continue
            if file_hash(path) != expected_hash:
                raise ValueError("Checkpoint hash mismatch: " + path)
            metadata = read_json(path + (".json" if kind == "jar" else ".collection.json"))
            if metadata.get("checkpoint_hash") != expected_hash or metadata.get("dataset") != task["dataset"]:
                raise ValueError(kind + ": checkpoint training metadata mismatch")
            if metadata.get("data_hash") != expected["data_hash"]:
                raise ValueError(kind + ": checkpoint training data identity mismatch")
            if metadata.get("normalization_hash") != expected["files"]["normalization.json"]:
                raise ValueError(kind + ": training normalization mismatch")
            actual_training_ids = training_ids(metadata, kind, task["dataset"])
            if actual_training_ids != set(task["provenance"]["checkpoint_training_records"][kind]):
                raise ValueError(kind + ": checkpoint training records differ from frozen provenance")
            panel_ids = set(manifest["validation_panel"][task["dataset"]]["ids"])
            if actual_training_ids & panel_ids:
                raise ValueError(kind + ": diagnostic records overlap actual checkpoint training records")
            if kind == "jar":
                if metadata.get("format_version") != "jar-v1" or metadata.get("fit_split") != "train":
                    raise ValueError("Expected a train-only frozen JAR checkpoint")
                if metadata.get("source_index_hash") != expected["files"]["index.jsonl"]:
                    raise ValueError("JAR source index mismatch")
                model = load_model(path, device=device)
                del model
            else:
                if metadata.get("method") != "asts" or metadata.get("split") != "train":
                    raise ValueError("Expected a train-only ASTS ranking checkpoint")
                model = ASTS.load(path)
                if abs(float(model.config["rate"]) - float(task["config"]["budget_fraction"])) > 1e-12:
                    raise ValueError("ASTS ranking was fitted for a different budget")
                del model
            checked.add(checkpoint_key)
    report.update(task_count=len(manifest["tasks"]), source_count=len(sources), checkpoints_verified=True,
                  data_hashes_verified=True, actual_development_partitions_verified=True,
                  thresholds_changed=manifest["thresholds_changed"], inla_required=False,
                  test_records_evaluated=0, study_hash=manifest["study_hash"],
                  profile=manifest["study"]["registered_profile"], purpose=manifest["study"]["purpose"])
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    build = sub.add_parser("build")
    build.add_argument("--results", default=str(ROOT / "results"))
    build.add_argument("--manifest", required=True)
    build.add_argument("--profile", choices=("smoke", "pilot", "expanded"), default="pilot",
                       help="pilot is the default; expanded must be explicitly requested after review")
    build.add_argument("--datasets", nargs="+")
    build.add_argument("--seeds", type=int, nargs="+")
    build.add_argument("--path-map", action="append", default=[], metavar="OLD=NEW")
    build.add_argument("--data-root")
    build.add_argument("--limit-per-dataset", type=int)
    build.add_argument("--threshold-protocol")
    build.add_argument("--state-fractions", type=float, nargs="+")
    build.add_argument("--state-selectors", nargs="+")
    build.add_argument("--random-batches", type=int)
    build.add_argument("--max-single-units", type=int)
    check = sub.add_parser("check")
    check.add_argument("--manifest", required=True)
    check.add_argument("--device", default="cuda")
    check.add_argument("--report")
    args = parser.parse_args(argv)
    if args.action == "build":
        mappings = []
        for value in args.path_map:
            if "=" not in value or any(not x for x in value.split("=", 1)):
                parser.error("--path-map requires nonempty OLD=NEW prefixes")
            mappings.append(tuple(value.split("=", 1)))
        profile = resolve_profile(args.profile, datasets=args.datasets, seeds=args.seeds,
            limit=args.limit_per_dataset, threshold_protocol=args.threshold_protocol,
            diagnostic_overrides=dict(state_fractions=args.state_fractions, state_selectors=args.state_selectors,
                                      random_batches=args.random_batches, max_single_units=args.max_single_units))
        manifest = build_manifest(args.results, datasets=profile["datasets"], seeds=profile["seeds"], mappings=mappings,
            data_root=args.data_root, limit=profile["limit"], threshold_protocol=args.threshold_protocol,
            diagnostic=profile["diagnostic"], study_profile=profile["requested_profile"],
            study_overrides=profile["explicit_overrides"])
        validate_manifest(manifest)
        path = Path(args.manifest)
        if path.exists() and read_json(path) != manifest:
            raise ValueError("Manifest already exists with different settings; use a new output path")
        atomic_json(path, manifest)
        print(json.dumps(dict(manifest=str(path), tasks=len(manifest["tasks"]), split="held_out_development",
            profile=manifest["study"]["registered_profile"], requested_profile=args.profile,
            study_hash=manifest["study_hash"], explicit_overrides=profile["explicit_overrides"],
            purpose=manifest["study"]["purpose"], next_step=manifest["study"]["next_step"],
            thresholds_changed=manifest["thresholds_changed"])))
    else:
        report = preflight(read_json(args.manifest), args.device)
        if args.report:
            atomic_json(args.report, report)
        print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
