"""Train-only ASTS/JAR feedback, mask adaptation, and fixed development panels."""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from collectbench.utils import atomic_json, digest, file_hash, read_json, source_identity
from server import asts_jar_diagnostics as base
from server import selection_value_diagnostics as selection

ARMS = ["random", "jar_full", "jar_full_complementary", "asts_jar", "asts_jar_planned",
        "asts_jar_feedback", "asts_jar_feedback_planned", "asts_jar_feedback_complementary"]


def registration(results, mappings=(), data_root=None):
    from collectbench.asts_jar_training import ADAPTATION
    panel = base.build_manifest(results, mappings=mappings, data_root=data_root)
    return dict(schema="asts-jar-synergy-v1", source=source_identity(), base_panel=panel,
        arms=ARMS, adaptation=ADAPTATION, evaluation_budget=.4,
        layout_fit="fixed ASTS initialization and geometry; frozen JAR training-only residual feedback",
        decoder_conditions=["frozen", "random_control", "mask_mixture"],
        evaluation="same fourteen development records, selection seeds 0/1; no test evaluation",
        expected_pilot_trajectories=28 * len(ARMS) * (1 + 2 * len(ADAPTATION["training_seeds"])),
        selection_rule="one global combo minimizing macro dataset NMAE/original frozen Random NMAE; tie by rho then name",
        candidate_scope="all eight selectors x frozen decoder or either adaptation condition averaged over three adaptation seeds",
        seeds="selection repeats and matched adaptation repeats of one pretrained checkpoint; not independent initial training",
        paper_status="development candidate selection; independent test confirmation remains a separate registration")


def prepare(registered, output, stage, device):
    from collectbench.selection_value_diagnostics import runtime_identity
    from collectbench.asts_jar_training import fit_layout, register_layout, mask_bank, adapt_decoder, ADAPTATION
    runtime = runtime_identity(device)
    if not device.startswith("cuda"):
        raise ValueError("The registered server study requires CUDA explicitly")
    if registered["source"] != source_identity():
        raise ValueError("Training registration code identity changed")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    environment = dict(runtime=runtime, source=source_identity(), registration_hash=digest(registered))
    if (output / "environment.json").exists() and read_json(output / "environment.json") != environment:
        raise ValueError("Training resume code, registration or runtime changed")
    atomic_json(output / "environment.json", environment)
    specifications = {s["dataset"]: s for s in registered["base_panel"]["tasks"]}
    rows = []
    for dataset, spec in specifications.items():
        jobs = [(None, None)] if stage != "adapt" else [(c, s) for s in ADAPTATION["training_seeds"]
            for c in ("random_control", "mask_mixture")]
        for condition, seed in jobs:
            started = time.perf_counter()
            label = f"{dataset}/{stage}" + (f"/{condition}/s{seed}" if condition else "")
            print("START " + label, flush=True)
            try:
                layout = output / "layouts" / dataset / "jar_feedback.checkpoint"
                if stage == "layouts":
                    path = fit_layout(spec, layout.parent, device)
                else:
                    spec_with_layout = register_layout(spec, layout)
                    if stage == "bank":
                        mask_bank(spec_with_layout, output / "mask_banks" / dataset, device)
                        path = output / "mask_banks" / dataset / "bank.json"
                    else:
                        path = adapt_decoder(spec_with_layout, output / "mask_banks" / dataset,
                            output / "adaptation" / dataset / condition / f"s{seed}", device, condition, seed)
                row = dict(label=label, status="completed", artifact=str(path), sha256=file_hash(path))
            except Exception as exc:
                row = dict(label=label, status="failed", error=f"{type(exc).__name__}: {exc}", traceback=traceback.format_exc())
            row["elapsed_seconds"] = time.perf_counter() - started
            rows.append(row)
            print("END " + label + ": " + row["status"] + (": " + row["error"] if "error" in row else ""), flush=True)
            atomic_json(output / f"{stage}-status.json", dict(runtime=runtime, rows=rows,
                completed=sum(r["status"] == "completed" for r in rows), failed=sum(r["status"] == "failed" for r in rows)))
    return not all(r["status"] == "completed" for r in rows)


def build_manifest(registered, training_root, profile, condition="frozen", seed=0):
    from collectbench.asts_jar_training import register_layout, ADAPTATION
    if profile not in ("smoke", "pilot") or condition not in registered["decoder_conditions"]:
        raise ValueError("Unregistered profile/decoder condition")
    if condition != "frozen" and seed not in ADAPTATION["training_seeds"]:
        raise ValueError("Unregistered adaptation seed")
    manifest = copy.deepcopy(registered["base_panel"])
    if profile == "smoke":
        for panel in manifest["validation_panel"].values():
            panel["ids"] = panel["ids"][:1]
        manifest["tasks"] = [s for s in manifest["tasks"] if s["master_seed"] == 0
            and s["sample_id"] in manifest["validation_panel"][s["dataset"]]["ids"]]
        manifest["selection_seeds"] = [0]
    training_root = Path(training_root)
    for index, spec in enumerate(manifest["tasks"]):
        spec = register_layout(spec, training_root / "layouts" / spec["dataset"] / "jar_feedback.checkpoint")
        if condition != "frozen":
            path = training_root / "adaptation" / spec["dataset"] / condition / f"s{seed}" / "model.npz"
            metadata = read_json(str(path) + ".json")
            adaptation = metadata["adaptation"]
            if (adaptation["identity"]["condition"] != condition or adaptation["identity"]["adaptation_seed"] != seed
                    or adaptation["identity"]["parent_checkpoint_hash"] != spec["jar_checkpoint_hash"]):
                raise ValueError("Adaptation checkpoint has wrong condition, seed, or parent model")
            spec["provenance"]["parent_frozen_jar_checkpoint_hash"] = spec["jar_checkpoint_hash"]
            spec.update(jar_checkpoint=str(path), jar_checkpoint_hash=file_hash(path),
                jar_metadata_hash=digest({k: v for k, v in metadata.items() if k != "checkpoint_hash"}))
            spec["provenance"]["checkpoint_training_records"]["jar"] = sorted(set(metadata["record_ids"]) | set(metadata["neural_record_ids"]))
        spec["decoder_registration"] = dict(condition=condition, adaptation_seed=None if condition == "frozen" else seed,
            registration_hash=digest(registered), layout_fitted_with="original frozen JAR, never refit after adaptation")
        manifest["tasks"][index] = spec
    manifest.update(requested_profile=profile, experiment="asts_jar_synergy_v1", retraining=condition != "frozen",
        decoder_condition=condition, adaptation_seed=None if condition == "frozen" else seed,
        selection_value=dict(arms=ARMS, budget_fractions=[.4]),
        expected_task_count=len(manifest["tasks"]), expected_trajectory_count=len(manifest["tasks"]) * len(ARMS),
        registration_hash=digest(registered),
        questions=["JAR-feedback layout versus original INLA-feedback layout with the same decoder?",
            "Conditional batch complementarity at fixed JAR scorer, budget and count?",
            "Mixed deployment-mask adaptation versus matched random-mask continuation?"],
        frozen_protocol="original data, thresholds, policy and pretrained parent; explicit newly registered layouts/decoder adaptation")
    selection.validate_manifest(manifest)
    return manifest


def preflight(manifest, device):
    from collectbench.asts_jar import load_selectors
    from collectbench.selection_value_diagnostics import _load_source
    from collectbench.data import build_task
    report = selection.preflight(manifest, device)
    audits = []
    for spec in manifest["tasks"]:
        task, _, _ = build_task(_load_source(spec), spec["sample_id"], spec["thresholds"],
            dict(spec["config"], budget_fraction=.4), spec["master_seed"])
        _, hashes = load_selectors(spec, task, ARMS)
        for prefix in ("asts", "jar_layout"):
            if set(spec["provenance"]["checkpoint_training_records"][prefix]) & set(manifest["validation_panel"][spec["dataset"]]["ids"]):
                raise ValueError("Layout fit overlaps development panel")
        audits.append(dict(dataset=spec["dataset"], sample_id=spec["sample_id"], **hashes))
    report.update(layouts_and_training_isolation_verified=True, selector_models=audits,
        decoder_condition=manifest["decoder_condition"], adaptation_seed=manifest["adaptation_seed"], deployment_inla_calls=0)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    register = sub.add_parser("register")
    register.add_argument("--results", default=str(ROOT / "results"))
    register.add_argument("--output", required=True)
    register.add_argument("--path-map", action="append", default=[])
    register.add_argument("--data-root")
    train = sub.add_parser("prepare")
    train.add_argument("--registration", required=True)
    train.add_argument("--output", required=True)
    train.add_argument("--stage", choices=["layouts", "bank", "adapt"], required=True)
    train.add_argument("--device", default="cuda:0")
    build = sub.add_parser("build")
    build.add_argument("--registration", required=True)
    build.add_argument("--training-root", required=True)
    build.add_argument("--profile", choices=["smoke", "pilot"], required=True)
    build.add_argument("--condition", choices=["frozen", "random_control", "mask_mixture"], default="frozen")
    build.add_argument("--adaptation-seed", type=int, default=0)
    build.add_argument("--manifest", required=True)
    check = sub.add_parser("check")
    check.add_argument("--manifest", required=True)
    check.add_argument("--device", default="cuda:0")
    check.add_argument("--report", required=True)
    args = parser.parse_args(argv)
    if args.command == "register":
        mappings = [v.split("=", 1) for v in args.path_map]
        if any(len(p) != 2 or not all(p) for p in mappings):
            raise ValueError("Use --path-map OLD=NEW")
        result = registration(args.results, mappings, args.data_root)
        atomic_json(args.output, result)
        print(json.dumps({k: result[k] for k in ("schema", "source", "expected_pilot_trajectories", "selection_rule")}, indent=2))
    elif args.command == "prepare":
        return int(prepare(read_json(args.registration), args.output, args.stage, args.device))
    elif args.command == "build":
        result = build_manifest(read_json(args.registration), args.training_root, args.profile, args.condition, args.adaptation_seed)
        atomic_json(args.manifest, result)
        print(json.dumps({k: result[k] for k in ("expected_task_count", "expected_trajectory_count", "decoder_condition", "adaptation_seed")}, indent=2))
    else:
        try:
            result = preflight(read_json(args.manifest), args.device)
        except Exception as exc:
            atomic_json(args.report, dict(status="failed", error=f"{type(exc).__name__}: {exc}", traceback=traceback.format_exc()))
            raise
        atomic_json(args.report, result)
        print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
