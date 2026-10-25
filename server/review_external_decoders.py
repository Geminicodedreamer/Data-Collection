"""Replay final paid masks through train-only external reconstruction baselines."""
from __future__ import annotations

import argparse
import copy
import csv
import json
from pathlib import Path
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np

from collectbench.contracts import ObservedState
from collectbench.data import build_task
from collectbench.quality import evaluate
from collectbench.review_artifacts import StudyArtifacts, selected_specs
from collectbench.review_decoders import DEFAULTS, METHODS, ExternalDecoder, TrainingRecord
from collectbench.review_deep_decoders import DEEP_METHODS, DEEP_DEFAULTS, DeepDecoder
from collectbench.utils import array_hash, atomic_json, digest, environment, file_hash, read_json, source_identity


def training_records(spec):
    from collectbench.asts_jar_training import training_source, training_task
    metadata = read_json(spec["jar_checkpoint"] + ".json")
    if digest({k: v for k, v in metadata.items() if k != "checkpoint_hash"}) != spec["jar_metadata_hash"]:
        raise ValueError("Adapted JAR metadata differs from frozen manifest")
    ids = sorted(set(spec["provenance"]["checkpoint_training_records"]["jar"]))
    if set(ids) != set(metadata["record_ids"]) | set(metadata["neural_record_ids"]):
        raise ValueError("External training population differs from the JAR checkpoint")
    source = training_source(spec, ids)
    records = []
    for sample in ids:
        values, valid, record = source.original(sample)
        mean, scale = source.column_normalization(record, values.shape[-1])
        task, _ = training_task(spec, source, sample)
        units = np.full(values.size, -1, dtype=int)
        units[task.target_ids] = task.unit_of_entry
        units = units.reshape(values.shape)
        normalized = np.where(valid & (units >= 0), (values - mean) / scale, np.nan)
        records.append(TrainingRecord(sample, normalized, record["split"], units))
    return records


def load_paid_case(artifacts, original_spec, selector, adaptation_seed):
    """Verify old evidence; give decoders only its final paid payload."""
    from collectbench.selection_value_diagnostics import _load_source, verify_trajectory
    spec = artifacts.relocate(original_spec, require_layout=False)
    trajectory = artifacts.trajectory(original_spec, selector, adaptation_seed)
    verified = verify_trajectory(trajectory)
    record = read_json(trajectory / "metrics.json")
    if (record["final"]["checkpoint_hash"] != spec["jar_checkpoint_hash"]
            or record["final"]["selector"] != selector
            or record["identity"]["master_seed"] != spec["master_seed"]):
        raise ValueError("Archived selector, decoder or selection seed differs from manifest")
    evidence_path = trajectory / record["evidence_file"]
    config = copy.deepcopy(spec["config"])
    config.update(mode="fixed_budget", budget_fraction=.4, verifier={"enabled": False})
    task, reference, provenance = build_task(_load_source(spec), spec["sample_id"],
        spec["thresholds"], config, spec["master_seed"])
    if task.hash != record["final"]["task_hash"]:
        raise ValueError("Rebuilt task differs from archived trajectory")
    with np.load(evidence_path, allow_pickle=False) as evidence:
        if not np.array_equal(reference, evidence["reference"]):
            raise ValueError("Rebuilt reference differs from archived trajectory")
        mask, purchased = evidence["masks"][-1].copy(), evidence["purchased"][-1].copy()
        paid_values = np.where(mask, evidence["predictions"][-1], np.nan)
        jar_prediction = evidence["predictions"][-1].copy()
    state = ObservedState(paid_values, purchased, record["final"]["cost_total"], len(record["steps"]) - 1)
    identity = dict(dataset=spec["dataset"], sample_id=spec["sample_id"],
        selection_seed=int(spec["master_seed"]), adaptation_seed=int(adaptation_seed),
        selector=selector, task_hash=task.hash, mask_hash=array_hash(purchased),
        paid_entry_mask_hash=array_hash(mask), reference_hash=array_hash(reference),
        checkpoint_hash=spec["jar_checkpoint_hash"],
        trajectory_evidence_hash=verified["evidence_hash"],
        trajectory_metrics_hash=file_hash(trajectory / "metrics.json"),
        independent_unit=provenance["independent_unit"],
        payments_hash=digest(record["payments"]), source_trajectory=str(trajectory))
    return spec, task, state, reference, jar_prediction, record, identity


def verify_saved(path):
    """Independently recompute stored external metrics and exact paid writeback."""
    row = read_json(path / "metrics.json")
    evidence_path = path / "prediction.npz"
    if file_hash(evidence_path) != row["evidence_hash"]:
        raise ValueError("External decoder evidence hash changed")
    with np.load(evidence_path, allow_pickle=False) as data:
        prediction, reference, mask = data["prediction"], data["reference"], data["mask"]
        if not np.array_equal(prediction[mask], reference[mask]):
            raise ValueError("External decoder changed paid values")
        if not np.array_equal(mask, data["purchased"][data["unit_of_entry"]]):
            raise ValueError("External decoder mask/payload mismatch")
        if sorted(p["unit"] for p in row["payments"])!=np.flatnonzero(data["purchased"]).tolist():
            raise ValueError("External payment ledger differs from the paid mask")
        if any(not np.isclose(p["cost"],data["unit_costs"][p["unit"]],atol=1e-10,rtol=0) for p in row["payments"]):
            raise ValueError("External ledger report price differs")
        if (array_hash(data["purchased"]) != row["identity"]["mask_hash"]
                or array_hash(mask) != row["identity"]["paid_entry_mask_hash"]):
            raise ValueError("External decoder changed purchase mask")
        error = np.abs(prediction - reference) / data["scales"]
        loss = (error > row["tolerance"]).astype(float) if row["loss"] == "exceedance" else error
        rho = max(float(loss[m].mean()) / epsilon
            for m, epsilon in zip(data["group_membership"], data["group_epsilons"]))
        checks = dict(fixed_nmae=float(error.mean()), rho=rho,
            mse=float(np.square(prediction - reference).mean()),
            cost_total=float(data["purchased"] @ data["unit_costs"]))
        if not np.isfinite(prediction).all() or not np.isfinite(data["jar_prediction"]).all():
            raise ValueError("Nonfinite reconstructed values")
        jar_error = np.abs(data["jar_prediction"] - reference) / data["scales"]
        if not np.array_equal(data["jar_prediction"][mask],reference[mask]):
            raise ValueError("Archived JAR paid values changed")
        if (not np.isclose(row["jar_reference"]["fixed_nmae"],jar_error.mean(),atol=1e-10,rtol=1e-9)
                or not np.isclose(row["delta_nmae_vs_jar"],error.mean()-jar_error.mean(),atol=1e-10,rtol=1e-9)):
            raise ValueError("Paired JAR reference or delta does not recompute")
        remaining = float(error[~mask].mean()) if (~mask).any() else None
        if (remaining is None) != (row["remaining_nmae"] is None) or (remaining is not None and not np.isclose(remaining,row["remaining_nmae"],atol=1e-10,rtol=1e-9)):
            raise ValueError("Remaining-entry metric does not recompute")
        for key, value in checks.items():
            if not np.isclose(row[key], value, atol=1e-10, rtol=1e-9):
                raise ValueError("External metric does not recompute: " + key)
        if array_hash(prediction) != row["prediction_hash"]:
            raise ValueError("External prediction identity changed")
    return row


def run_case(decoder, task, state, reference, jar_prediction, old, identity, directory, *, resume=False):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    identity = dict(identity, method=decoder.method, external_fit_identity=decoder.audit["fit_identity"])
    if (directory / "metrics.json").exists():
        if not resume:
            raise FileExistsError("Existing external prediction; use --resume")
        row = verify_saved(directory)
        if row["identity"] != identity:
            raise ValueError("Resume identity changed")
        return row
    mask_before = state.purchased.copy()
    if decoder.method in ("softimpute", *DEEP_METHODS) and decoder.device.startswith("cuda"):
        import torch
        torch.cuda.synchronize(decoder.device)
    started = time.perf_counter()
    prediction = decoder.predict(task, state)
    if decoder.method in ("softimpute", *DEEP_METHODS) and decoder.device.startswith("cuda"):
        torch.cuda.synchronize(decoder.device)
    seconds = time.perf_counter() - started
    if not np.array_equal(mask_before, state.purchased):
        raise ValueError("Decoder mutated the fixed mask")
    metrics = evaluate(prediction, reference, task, state)
    jar_metrics = evaluate(jar_prediction, reference, task, state)
    membership = np.zeros((len(task.quality_contract.groups), task.n_entries), bool)
    for index, group in enumerate(task.quality_contract.groups):
        membership[index, group.entries] = True
    evidence = directory / "prediction.npz"
    np.savez_compressed(evidence, prediction=prediction, jar_prediction=jar_prediction,
        reference=reference, mask=state.mask, purchased=state.purchased,
        unit_of_entry=task.unit_of_entry, unit_costs=task.unit_costs, scales=task.scales,
        group_membership=membership,
        group_epsilons=np.asarray([g.epsilon for g in task.quality_contract.groups]))
    row = dict(status="completed", identity=identity, **metrics, cost_total=state.cost_total,
        jar_reference=jar_metrics, delta_nmae_vs_jar=metrics["fixed_nmae"] - jar_metrics["fixed_nmae"],
        prediction_hash=array_hash(prediction), evidence_hash=file_hash(evidence),
        payments=old["payments"], loss=task.quality_contract.loss, tolerance=task.quality_contract.tolerance,
        inference_seconds=seconds, inference=decoder.last_inference,
        same_mask_verified=True, paid_writeback_verified=True,
        record_directory=str(directory.resolve()))
    atomic_json(directory / "metrics.json", row)
    return verify_saved(directory)


def write_report(output, registration, rows):
    completed = [r for r in rows if r["status"] == "completed"]
    atomic_json(output / "results.json", dict(schema="review-external-decoders-v1",
        registration_hash=digest(registration), expected=registration["expected_rows"], rows=rows,
        completed=len(completed), failed=len(rows) - len(completed)))
    columns = ["dataset", "sample_id", "independent_unit", "selection_seed", "adaptation_seed", "selector", "method",
        "status", "fixed_nmae", "rho", "cost_total", "jar_nmae", "delta_nmae_vs_jar", "mask_hash", "error"]
    with (output / "records.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            flat = dict(row.get("identity", {}), **{k: v for k, v in row.items() if k != "identity"})
            flat["jar_nmae"] = row.get("jar_reference", {}).get("fixed_nmae")
            writer.writerow(flat)
    lines = ["# Same-mask external decoder comparison", "",
        "Development-panel diagnosis. External decoders are fitted once per dataset on original JAR fit records; "
        "fixed hyperparameters never see evaluation errors. Three JAR adaptation seeds reuse paired masks and "
        "are repeated measurements, not independent datasets or sources.", "",
        "The controls use train-normalized temporal lag windows (radius 2). Mean is a channel-mean baseline. "
        "MICE uses five posterior chained-regression imputations; optional IterativeImputer is deterministic. "
        "All are local adaptations; original-author implementations are not claimed.", "",
        f"Expected rows: {registration['expected_rows']}; completed: {len(completed)}; failed: {len(rows) - len(completed)}.", "",
        "| Dataset | Selector | Decoder | NMAE | JAR NMAE | Delta (external − JAR) | Paired rows |",
        "|---|---|---|---:|---:|---:|---:|"]
    groups = {}
    for row in completed:
        i = row["identity"]
        groups.setdefault((i["dataset"], i["selector"], i["method"]), []).append(row)
    for key, group in sorted(groups.items()):
        lines.append("| " + " | ".join(key) + " | " + " | ".join([
            f"{np.mean([r['fixed_nmae'] for r in group]):.6f}",
            f"{np.mean([r['jar_reference']['fixed_nmae'] for r in group]):.6f}",
            f"{np.mean([r['delta_nmae_vs_jar'] for r in group]):+.6f}", str(len(group))]) + " |")
    lines += ["", "Do not compare unequal completion sets. Inspect failure rows before drawing rankings. "
        "GAIN/BRITS labels denote documented local adaptations of their core objectives, not author-release results. "
        "Smoke uses four deep updates and is solely a functionality check; full uses 256. "
        "Different JAR continuation checkpoints do not constitute independent external-decoder training repeats."]
    (output / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study-root", required=True)
    parser.add_argument("--data-root")
    parser.add_argument("--output", required=True)
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--profile", choices=["smoke", "full"], default="smoke")
    parser.add_argument("--methods", choices=(*METHODS,*DEEP_METHODS), nargs="+", default=["mean","knn","weighted_knn","mice","softimpute"])
    parser.add_argument("--fit-seed",type=int,default=0)
    parser.add_argument("--selectors", choices=["asts_jar", "random"], nargs="+", default=["asts_jar", "random"])
    parser.add_argument("--adaptation-seeds", type=int, nargs="+", choices=[0, 1, 2])
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args(argv)
    output = Path(args.output).resolve()
    if args.verify_only:
        saved = read_json(output / "results.json")
        count = 0
        for row in saved["rows"]:
            if row["status"] == "completed":
                case_id = {k: row["identity"][k] for k in ("dataset", "sample_id", "selection_seed",
                    "adaptation_seed", "selector", "method")}
                checked=verify_saved(output / "predictions" / case_id["dataset"] / digest(case_id)[:24])
                if digest(checked)!=digest(row):raise ValueError("Results index differs from the verified case")
                count += 1
        atomic_json(output / "verification.json", dict(status="verified" if count == saved["expected"] and not saved["failed"] else "incomplete", verified_rows=count,
            failed_rows=saved["failed"], expected_rows=saved["expected"]))
        return int(bool(saved["failed"]) or count != saved["expected"])
    output.mkdir(parents=True, exist_ok=True)
    artifacts = StudyArtifacts(args.study_root, args.data_root)
    seeds = args.adaptation_seeds if args.adaptation_seeds is not None else ([0] if args.profile == "smoke" else [0, 1, 2])
    manifests = {seed: artifacts.manifest(seed) for seed in seeds}
    specifications = {seed: selected_specs(manifest, args.profile) for seed, manifest in manifests.items()}
    registration = dict(schema="review-external-decoders-v1", source=source_identity(),
        runner_hash=file_hash(Path(__file__)), profile=args.profile, methods=args.methods,
        selectors=args.selectors, adaptation_seeds=seeds, external_fit_seed=args.fit_seed, settings=DEFAULTS,
        deep_settings=dict(DEEP_DEFAULTS,updates=4 if args.profile=="smoke" else DEEP_DEFAULTS["updates"]),
        archived_manifest_hashes={str(seed): digest(manifest) for seed, manifest in manifests.items()},
        expected_rows=sum(len(s) for s in specifications.values()) * len(args.methods) * len(args.selectors),
        requested_device=args.device, study_root=str(artifacts.root), data_root=str(artifacts.data_root),
        purpose="same purchased masks and decoder-only comparison; paired Random is secondary selection factor",
        cohort="existing development panel; no independent-test generalization claim",
        attribution="documented local adaptations, not original-author code", runtime=environment())
    if (output / "registration.json").exists():
        if not args.resume or digest(read_json(output / "registration.json")) != digest(registration):
            raise ValueError("Existing output: use --resume only with identical registration/runtime")
    atomic_json(output / "registration.json", registration)
    cache, training_cache, failures, rows = {}, {}, {}, []
    for adaptation_seed in seeds:
        for spec in specifications[adaptation_seed]:
            dataset = spec["dataset"]
            for method in args.methods:
                key = dataset, method
                if key not in cache and key not in failures:
                    try:
                        relocated = artifacts.relocate(spec, require_layout=False)
                        population_key = dataset, tuple(sorted(relocated["provenance"]["checkpoint_training_records"]["jar"]))
                        if population_key not in training_cache:
                            training_cache[population_key] = training_records(relocated)
                        records = training_cache[population_key]
                        forbidden = relocated["provenance"]["development_source"]["ids"]
                        tick = time.perf_counter()
                        if method in DEEP_METHODS:
                            decoder=DeepDecoder(method,seed=args.fit_seed,device=args.device,
                                settings=registration["deep_settings"]).fit(records,forbidden_ids=forbidden)
                        else:
                            decoder = ExternalDecoder(method, seed=args.fit_seed, device=args.device).fit(records, forbidden_ids=forbidden)
                        directory = output / "fitted" / dataset / method
                        directory.mkdir(parents=True, exist_ok=True)
                        np.savez_compressed(directory / "training.npz", normalized=decoder.training)
                        if method in DEEP_METHODS:decoder.save(directory/"model.npz")
                        atomic_json(directory / "fit.json", dict(decoder.audit, fit_seconds=time.perf_counter() - tick,
                            training_artifact_hash=file_hash(directory / "training.npz")))
                        cache[key] = decoder
                    except Exception as exc:
                        failures[key] = dict(error=f"{type(exc).__name__}: {exc}", traceback=traceback.format_exc())
                for selector in args.selectors:
                    case_id = dict(dataset=dataset, sample_id=spec["sample_id"], selection_seed=spec["master_seed"],
                        adaptation_seed=adaptation_seed, selector=selector, method=method)
                    print("START " + json.dumps(case_id), flush=True)
                    try:
                        if key in failures:
                            raise RuntimeError("Fitting failed: " + failures[key]["error"])
                        _, task, state, reference, jar_prediction, old, identity = load_paid_case(
                            artifacts, spec, selector, adaptation_seed)
                        directory = output / "predictions" / dataset / digest(case_id)[:24]
                        row = run_case(cache[key], task, state, reference, jar_prediction, old, identity,
                            directory, resume=args.resume)
                    except Exception as exc:
                        row = dict(status="failed", identity=case_id, error=f"{type(exc).__name__}: {exc}",
                            traceback=traceback.format_exc(), fit_failure=failures.get(key))
                    rows.append(row)
                    print("END " + json.dumps(case_id) + " " + row["status"], flush=True)
                    write_report(output, registration, rows)
    completed = sum(r["status"] == "completed" for r in rows)
    atomic_json(output / "verification.json", dict(status="verified" if completed == registration["expected_rows"] else "incomplete",
        verified_rows=completed, expected_rows=registration["expected_rows"], failed_rows=len(rows) - completed))
    return int(completed != registration["expected_rows"])


if __name__ == "__main__":
    raise SystemExit(main())
