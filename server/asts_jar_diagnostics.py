"""Register native ASTS + frozen JAR and an explicitly separate adaptive hybrid."""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from collectbench.development import checkpoint_training_ids
from collectbench.utils import atomic_json, digest, read_json
from server import selection_value_diagnostics as selection
from server.acquisition_diagnostics import checked_protocol, remap

ARMS = ["random", "jar_full", "asts_jar", "asts_jar_planned"]


def build_manifest(results, *, profile="pilot", mappings=(), data_root=None):
    if profile not in ("smoke", "pilot"):
        raise ValueError("Use smoke or pilot")
    datasets = list(read_json(Path(results) / "configuration/jar_configs.json"))
    manifest = selection.build_manifest(results, profile="pilot", datasets=datasets,
        budgets=[.4], mappings=mappings, data_root=data_root, arms=ARMS)
    protocols = read_json(Path(results) / "configuration/frozen_protocols.json")
    registered_models = {}
    for spec in manifest["tasks"]:
        dataset = spec["dataset"]
        protocol = checked_protocol(protocols["baseline_" + dataset])
        candidates = [m for m in protocol["models"] if m["kind"] == "asts" and m["dataset"] == dataset
                      and m["master_seed"] == 0 and m["rate"] == .4]
        if len(candidates) != 1:
            raise ValueError(dataset + ": require exactly one frozen training-seed-0 rate-.4 ASTS checkpoint")
        model = candidates[0]
        trained = checkpoint_training_ids(model["metadata"], "asts", dataset)
        registered_models[dataset] = trained
        spec.update(asts_checkpoint=remap(model["checkpoint"], mappings),
            asts_checkpoint_hash=model["checkpoint_hash"], asts_metadata_hash=digest(model["metadata"]))
        spec["provenance"]["checkpoint_training_records"]["asts"] = sorted(trained)
        spec["provenance"].update(asts_protocol_hash=protocol["protocol_hash"],
            original_asts_checkpoint=model["checkpoint"])
    # Explicitly authorized new study registration after the original strict
    # smoke build stopped on a configured ASTS training-ID overlap. Never edit
    # or resume the failed registration. Ordering uses metadata only, not errors.
    tasks = []
    for dataset, panel in manifest["validation_panel"].items():
        template = next(s for s in manifest["tasks"] if s["dataset"] == dataset)
        excluded = registered_models[dataset] | set(template["provenance"]["checkpoint_training_records"]["jar"])
        eligible = set(template["provenance"]["development_source"]["ids"]) - excluded
        ids = sorted(eligible, key=lambda sample: digest(["jar-action-value-panel-v1", dataset, sample]))[:2]
        if len(ids) != 2:
            raise ValueError(dataset + ": fewer than two jointly held-out development records")
        panel.update(previous_v3_ids=panel["ids"], jointly_heldout_ids=ids,
            excluded_union_training_ids=sorted(excluded), common_panel_eligible=len(eligible),
            registration_reason="user-authorized common JAR/ASTS-held-out panel; original failed build preserved")
        panel["ids"] = ids[:1] if profile == "smoke" else ids
        for sample in panel["ids"]:
            for seed in ([0] if profile == "smoke" else [0, 1]):
                entry = copy.deepcopy(template)
                entry.update(sample_id=sample, master_seed=seed)
                entry["provenance"]["selection_seed"] = seed
                tasks.append(entry)
    manifest.update(tasks=tasks, selection_seeds=[0] if profile == "smoke" else [0, 1],
        requested_profile=profile, expected_task_count=len(tasks), expected_trajectory_count=len(tasks) * len(ARMS))
    manifest.update(experiment="native_asts_jar_and_adaptive_proposals_v1",
        purpose="Separate frozen ASTS selection + JAR reconstruction from ASTS proposals scored by JAR",
        budget_reason="existing fitted ASTS checkpoints were trained at rate 0.4",
        questions=["Does native ASTS selection improve frozen JAR reconstruction at equal count/cost?",
            "Does scoring ASTS proposals with the original JAR planner improve on the direct combination?",
            "At identical paid states, are gains direct purchase removal or unpurchased reconstruction changes?"],
        deployment_inla_calls=0, retraining=False)
    validate_manifest(manifest)
    return manifest


def validate_manifest(manifest):
    selection.validate_manifest(manifest)
    if manifest["selection_value"] != dict(arms=ARMS, budget_fractions=[.4]):
        raise ValueError("Use the registered four-arm, rate-.4 comparison")
    for spec in manifest["tasks"]:
        if not spec.get("asts_checkpoint_hash") or not spec.get("asts_metadata_hash"):
            raise ValueError("Register ASTS checkpoint and sidecar identities")
        if spec["sample_id"] in spec["provenance"]["checkpoint_training_records"]["asts"]:
            raise ValueError("ASTS training and development overlap")


def preflight(manifest, device="cuda:0"):
    import numpy as np
    from collectbench.asts_jar import load_asts, ranked_completion
    from collectbench.acquisition_diagnostics import acquire_asts, asts_tiles
    from collectbench.data import build_task
    from collectbench.oracle import ObservationOracle
    from collectbench.selection_value_diagnostics import _load_source
    validate_manifest(manifest)
    report = selection.preflight(manifest, device)
    audits = []
    for spec in manifest["tasks"]:
        config = copy.deepcopy(spec["config"])
        config["budget_fraction"] = .4
        task, truth, _ = build_task(_load_source(spec), spec["sample_id"], spec["thresholds"], config, spec["master_seed"])
        model, hashes = load_asts(spec, task)
        oracle = ObservationOracle(task, truth)
        if task.initial_units:
            oracle.acquire(np.asarray(task.initial_units, int), "initial")
        order, total, quotas = ranked_completion(task, oracle.state(), model, oracle.remaining_budget)
        expected = oracle.state().purchased.copy()
        expected[order[:total]] = True
        acquire_asts(task, oracle, model)
        if not np.array_equal(expected, oracle.state().purchased):
            raise ValueError("Batched ASTS completion differs from native acquire_asts")
        audits.append(dict(dataset=task.dataset, sample_id=spec["sample_id"], seed=spec["master_seed"],
            tile_count=len(list(asts_tiles(task, model))), unit_count=task.n_units, purchase_count=total,
            native_final_mask_equal=True, tile_quotas=quotas, **hashes))
    report.update(asts_models_and_training_isolation_verified=True, native_asts_mapping_verified=True,
                  asts_audits=audits, deployment_inla_calls=0)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--results", default=str(ROOT / "results"))
    build.add_argument("--profile", choices=["smoke", "pilot"], default="pilot")
    build.add_argument("--manifest", required=True)
    build.add_argument("--path-map", action="append", default=[])
    build.add_argument("--data-root")
    check = sub.add_parser("check")
    check.add_argument("--manifest", required=True)
    check.add_argument("--device", default="cuda:0")
    check.add_argument("--report", required=True)
    args = parser.parse_args(argv)
    if args.command == "build":
        mappings = [value.split("=", 1) for value in args.path_map]
        if any(len(pair) != 2 or not all(pair) for pair in mappings):
            raise ValueError("Use --path-map OLD=NEW")
        manifest = build_manifest(args.results, profile=args.profile, mappings=mappings, data_root=args.data_root)
        atomic_json(args.manifest, manifest)
        print(json.dumps({k: manifest[k] for k in ("expected_task_count", "expected_trajectory_count", "selection_value")}, indent=2))
    else:
        try:
            report = preflight(read_json(args.manifest), args.device)
        except Exception as exc:
            atomic_json(args.report, dict(status="failed", error=f"{type(exc).__name__}: {exc}", traceback=traceback.format_exc()))
            raise
        atomic_json(args.report, report)
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
