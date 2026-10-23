"""Paid-mask crossover and online-decision diagnostics, not a new leaderboard.

Run ``python -m collectbench.acquisition_diagnostics --manifest tasks.json
--output diagnostics --device cuda --resume``. A manifest contains ``tasks``;
each task supplies dataset, sample_id, data_root, thresholds, config,
jar_checkpoint, asts_checkpoint, and master_seed. Checkpoint hash fields are
mandatory. The three online controls reuse one frozen JAR checkpoint. Decoder
crossovers do not retrain its decoder-dependent effect head and are diagnostic.
"""
from __future__ import annotations

import argparse
import csv
import importlib
import json
from pathlib import Path
import platform
import sys
import time
import traceback

import numpy as np

from .checkpoint import load_checkpoint, save_checkpoint
from .contracts import ObservedState, StopStatus
from .data import SparseDataset, build_task
from .legacy_runtime.data import allocate_budget, grid_coordinates
from .oracle import ObservationOracle
from .quality import deliver, evaluate
from .utils import array_hash, atomic_json, digest, file_hash, read_json, seed_for, source_identity

SCHEMA = "acquisition-diagnostics-v1"
SELECTORS = {"jar_full": "joint_acquisition",
             "jar_myopic": "jar_myopic", "jar_frozen_order": "jar_frozen_order"}
_MODELS = {}
_SOURCES = {}
_DATA_IDENTITIES = {}


def runtime_identity(device):
    import torch
    result = dict(python=sys.version, platform=platform.platform(), numpy=np.__version__,
        torch=str(torch.__version__), torch_cuda=torch.version.cuda, device=device,
        thread_settings_source="JAR checkpoint training_config.torch_threads; INLA manifest config")
    if str(device).startswith("cuda"):
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA requested but unavailable; choose --device cpu explicitly")
        target = torch.device(device)
        result.update(gpu_name=torch.cuda.get_device_name(target),
                      gpu_capability=list(torch.cuda.get_device_capability(target)))
    return result


def _checked_artifact(path, expected):
    actual = file_hash(path)
    if not expected or actual != expected:
        raise ValueError(f"Missing or mismatched registered checkpoint hash: {path}")
    return actual


def asts_tiles(task, model):
    """The native adapter's public tile mapping, without access to a reference."""
    if task.public_metadata.get("simulated_bundle_size", 1) != 1:
        raise ValueError("ASTS crossover requires original purchase units, not simulated bundles")
    raw = np.asarray(task.public_metadata["raw_unit_ids"], int)
    grouped = bool(task.public_metadata["grouped_channels"])
    shape = tuple(task.public_metadata["unit_shape"])
    h, w = shape if len(shape) == 2 else (shape[0], 1)
    th, tw = model.layout.grid_shape
    if bool(model.layout.grouped) != grouped or model.layout.features != (task.shape[-1] if grouped else 1):
        raise ValueError("ASTS checkpoint feature grouping differs from the task")
    covered = []
    for row in range(0, h, th):
        for col in range(0, w, tw):
            yy, xx = np.meshgrid(np.arange(row, row + th), np.arange(col, col + tw), indexing="ij")
            valid = (yy < h) & (xx < w)
            mapping = np.full(th * tw, -1, int)
            for pos in np.flatnonzero(valid):
                native = int((yy * w + xx).ravel()[pos])
                index = int(np.searchsorted(raw, native))
                if index < len(raw) and raw[index] == native:
                    mapping[pos] = index
            covered.extend(mapping[mapping >= 0].tolist())
            yield grid_coordinates((th, tw)), mapping
    if sorted(covered) != list(range(task.n_units)):
        raise ValueError("ASTS tile mapping does not cover every purchase unit exactly once")


def acquire_asts(task, oracle, model):
    """Replay the fitted ASTS ranking; no INLA fits are needed to select it."""
    if not np.all(task.unit_costs == task.unit_costs[0]):
        raise ValueError("ASTS diagnostic selector requires equal unit prices")
    tiles = list(asts_tiles(task, model))
    state = oracle.state()
    ranked = []
    for _, mapping in tiles:
        order = np.asarray(model.ranking, int)
        if sorted(order.tolist()) != list(range(len(mapping))):
            raise ValueError("ASTS ranking is not a permutation of its tile units")
        ids = mapping[order]
        ids = ids[ids >= 0]
        ranked.append(ids[~state.purchased[ids]])
    # A price cap is a floor. Rounding rate*N can purchase an unaffordable unit.
    total = min(sum(map(len, ranked)), int(np.floor((oracle.remaining_budget + 1e-9) / task.unit_costs[0])))
    quotas = allocate_budget([len(ids) for ids in ranked], total)
    for ids, quota in zip(ranked, quotas):
        if quota:
            oracle.acquire(np.asarray(ids[:quota], int), "acquisition")
    return oracle.state()


def acquire_random(task, oracle, policy_config, seed):
    """A decoder-independent random selector; only prices/masks enter choices."""
    fraction = float(policy_config.get("batch_fraction", 0.))
    batch_size = max(int(policy_config.get("batch_size", 1)), int(np.ceil(fraction * task.n_units)))
    if batch_size < 1 or not 0 <= fraction <= 1:
        raise ValueError("Invalid random diagnostic batch size/fraction")
    rng = np.random.default_rng(seed)
    while True:
        state = oracle.state()
        remaining = oracle.remaining_budget
        available = np.flatnonzero(~state.purchased & (task.unit_costs <= remaining + 1e-9))
        if not len(available):
            return state
        chosen = []
        for unit in rng.permutation(available):
            price = task.unit_costs[unit]
            if price <= remaining + 1e-9:
                chosen.append(int(unit))
                remaining -= price
                if len(chosen) == batch_size:
                    break
        oracle.acquire(np.asarray(chosen, int), "acquisition")


def decode_inla(task, state, model):
    """Reconstruct arbitrary saved paid masks using the fitted ASTS INLA prior."""
    result = np.full(task.n_entries, np.nan)
    for coordinates, mapping in asts_tiles(task, model):
        eligible = np.flatnonzero(mapping >= 0)
        ids = eligible[state.purchased[mapping[eligible]]]
        readings = []
        for local in ids:
            entries = task.entries_for(int(mapping[local]))
            values = state.values[entries]
            if not np.isfinite(values).all():
                raise ValueError("Paid unit has missing cached values")
            readings.append((values - task.means[entries]) / task.scales[entries])
        readings = np.asarray(readings, np.float32).reshape(len(ids), model.layout.features)
        output, _ = model.backend(model.selected_config).predict(coordinates, ids, readings)
        output = np.asarray(output, float)
        if output.shape != (len(mapping), model.layout.features) or not np.isfinite(output).all():
            raise FloatingPointError("INLA returned an incomplete or nonfinite tile")
        for local in eligible:
            entries = task.entries_for(int(mapping[local]))
            result[entries] = task.means[entries] + task.scales[entries] * output[local]
    return deliver(result, state, task)


def _new_attempt(directory):
    directory.mkdir(parents=True, exist_ok=True)
    number = len(list(directory.glob("attempt-*"))) + 1
    attempt = directory / f"attempt-{number:04d}"
    attempt.mkdir(exist_ok=False)
    return attempt


def save_selection(directory, task, oracle, selector, identity, metadata):
    directory = Path(directory)
    snapshot = directory / "paid_state.npz"
    save_checkpoint(snapshot, oracle.snapshot())
    state = oracle.state()
    ordered = [int(row["unit"]) for row in oracle.ledger]
    result = dict(schema=SCHEMA, selector=selector, identity=identity,
        task_hash=task.hash, status="completed", cost_total=state.cost_total,
        cost_full=task.cost_full, budget_cap=task.budget_cap,
        purchased_units=np.flatnonzero(state.purchased).tolist(),
        purchase_order=ordered, purchased_target_ids=task.target_ids[state.mask].tolist(),
        batches=oracle.uses, payments=oracle.ledger, paid_state_hash=state.hash,
        mask_hash=array_hash(state.purchased), observed_entries=int(state.mask.sum()),
        paid_state_file_hash=file_hash(snapshot), **metadata)
    atomic_json(directory / "selection.json", result)
    return result


def load_selection(directory, task, reference, identity):
    directory = Path(directory)
    result = read_json(directory / "selection.json")
    if result["identity"] != identity or result["task_hash"] != task.hash:
        raise ValueError("Selection resume refused: identity or task changed")
    if result["paid_state_file_hash"] != file_hash(directory / "paid_state.npz"):
        raise ValueError("Selection resume refused: paid-state artifact changed")
    oracle = ObservationOracle(task, reference)
    oracle.restore(load_checkpoint(directory / "paid_state.npz"))
    if result["mask_hash"] != array_hash(oracle.state().purchased):
        raise ValueError("Selection resume refused: purchased mask changed")
    return result, oracle.state()


def _select(task, reference, selector, model, asts, config, identity, directory, resume):
    directory.mkdir(parents=True, exist_ok=True)
    if (directory / "selection.json").exists():
        if not resume:
            raise FileExistsError(f"Existing selection; use --resume: {directory}")
        return load_selection(directory, task, reference, identity)
    attempt = _new_attempt(directory)
    started = time.perf_counter()
    if selector in ("asts", "random"):
        oracle = ObservationOracle(task, reference)
        if task.initial_units:
            oracle.acquire(np.asarray(task.initial_units, int), "initial")
        if selector == "asts":
            acquire_asts(task, oracle, asts)
            implementation = "fitted_asts_ranking_without_redundant_inla_fits"
        else:
            acquire_random(task, oracle, config.get("policy", {}),
                seed_for(int(identity["master_seed"]), task.task_id, "diagnostic_policy"))
            implementation = "decoder_independent_uniform_random_affordable_batches"
        metadata = dict(stop_status="fully_observed" if oracle.fully_observed else "budget_exhausted",
            selector_implementation=implementation)
    else:
        from .runner import AcquisitionRunner
        from methods.joint_acquisition.policy import JointPolicy
        seed = int(identity["master_seed"])
        # Shared seeds across the three JAR controls; their subsequent call
        # counts may differ, so this is pairing, not identical random streams.
        run_identity = dict(identity, run_id=digest([identity, selector]),
            config_hash=digest(config), policy_seed=seed_for(seed, task.task_id, "diagnostic_policy"),
            candidate_seed=seed_for(seed, task.task_id, "diagnostic_candidates"),
            audit_seed=seed_for(seed, task.task_id, "diagnostic_audit"))
        policy = JointPolicy(model, SELECTORS[selector], config.get("policy", {}),
            np.random.default_rng(run_identity["policy_seed"]))
        # Reset is explicit because policy_override bypasses the generic reset.
        policy.reset(task.public_view(), ObservationOracle(task, reference).state())
        runner = AcquisitionRunner(task, reference, attempt, SELECTORS[selector],
            dict(config, resume=False), run_identity, model=model, policy_override=policy)
        row = runner.run()
        if row["failure_phase"] is not None or row["stop_status"] not in (
                StopStatus.BUDGET_EXHAUSTED.value, StopStatus.FULLY_OBSERVED.value):
            raise RuntimeError(f"{selector}: {row['stop_status']}: {row['stop_reason']}; see {attempt}")
        oracle = runner.oracle
        metadata = dict(stop_status=row["stop_status"], selector_implementation=SELECTORS[selector],
            planner_seconds=row["planner_seconds"], reconstruction_seconds=row["reconstruction_seconds"],
            root_diagnostics=row["root_diagnostics"])
    state = oracle.state()
    if np.any(~state.purchased & (task.unit_costs <= task.budget_cap - state.cost_total + 1e-9)):
        raise ValueError("Fixed-budget diagnostic ended while an unpurchased unit remained affordable")
    metadata.update(selection_seconds=time.perf_counter() - started, attempt=str(attempt))
    result = save_selection(directory, task, oracle, selector, identity, metadata)
    return result, state


def _decode(task, reference, state, selection, decoder, model, asts, directory, identity, resume, cache_directory=None):
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "metrics.json"
    if path.exists():
        if not resume:
            raise FileExistsError(f"Existing decoder output; use --resume: {directory}")
        result = read_json(path)
        if result["identity"] != identity or result["mask_hash"] != selection["mask_hash"]:
            raise ValueError("Decoder resume refused: identity or paid mask changed")
        if result["prediction_file_hash"] != file_hash(directory / "prediction.npz"):
            raise ValueError("Decoder resume refused: prediction artifact changed")
        return result
    started = time.perf_counter()
    cached = None
    cache = None
    if decoder == "inla" and cache_directory is not None:
        cache_key = digest(dict(task=task.hash, paid_values=array_hash(state.values),
            mask=array_hash(state.purchased), checkpoint=identity["checkpoint_hashes"]["asts"],
            config=asts.config, source=identity["source"]))
        cache = Path(cache_directory) / cache_key
        if (cache / "metadata.json").exists():
            cache_metadata = read_json(cache / "metadata.json")
            if cache_metadata["file_hash"] != file_hash(cache / "prediction.npz"):
                raise ValueError("INLA cache integrity check failed")
            prediction = load_checkpoint(cache / "prediction.npz")["prediction"]
            cached = str(cache)
    if cached is None:
        prediction = (deliver(model.infer(task, state).prediction, state, task) if decoder == "jar"
                      else decode_inla(task, state, asts))
        if cache is not None:
            save_checkpoint(cache / "prediction.npz", dict(prediction=prediction))
            atomic_json(cache / "metadata.json", dict(file_hash=file_hash(cache / "prediction.npz")))
    seconds = time.perf_counter() - started
    save_checkpoint(directory / "prediction.npz", dict(prediction=prediction))
    # Full-reference evaluation occurs only after acquisition has terminated.
    metrics = evaluate(prediction, reference, task, state)
    result = dict(schema=SCHEMA, status="completed", identity=identity,
        selector=selection["selector"], decoder=decoder, mask_hash=selection["mask_hash"],
        paid_state_hash=state.hash, cost_total=state.cost_total,
        prediction_hash=array_hash(prediction), prediction_file_hash=file_hash(directory / "prediction.npz"),
        decoding_seconds=seconds if cached is None else None, cache_read_seconds=seconds if cached else None,
        reused_from=cached, runtime_scope="diagnostic_only_not_a_runtime_benchmark", metrics=metrics, evaluation="offline_only",
        experimental_scope="diagnostic_decoder_crossover_not_retrained_effect_model")
    atomic_json(path, result)
    return result


def _load_models(spec, task, device):
    jar_hash = _checked_artifact(spec["jar_checkpoint"], spec.get("jar_checkpoint_hash"))
    jar_sidecar = file_hash(str(spec["jar_checkpoint"]) + ".json")
    key = (jar_hash, jar_sidecar, device)
    if key not in _MODELS:
        from methods.models import load_model
        _MODELS.clear()  # Bound GPU memory; the manifest groups tasks by dataset.
        _MODELS[key] = load_model(spec["jar_checkpoint"], device=device)
    model = _MODELS[key]
    if model.metadata.get("format_version") != "jar-v1":
        raise ValueError("The JAR diagnostic needs a frozen joint-model checkpoint")
    asts_hash = _checked_artifact(spec["asts_checkpoint"], spec.get("asts_checkpoint_hash"))
    manifest = read_json(str(spec["asts_checkpoint"]) + ".collection.json")
    if manifest.get("checkpoint_hash") != asts_hash or manifest.get("method") != "asts":
        raise ValueError("ASTS checkpoint training manifest differs")
    if manifest["dataset"] != task.dataset or manifest["normalization_hash"] != task.public_metadata["normalization_hash"]:
        raise ValueError("ASTS training dataset/normalization differs from task")
    asts = importlib.import_module("baselines.asts.baseline").ASTS.load(spec["asts_checkpoint"])
    if abs(float(asts.config["rate"]) - task.budget_cap / task.cost_full) > 1e-10:
        raise ValueError("ASTS checkpoint was fitted for a different declared budget rate")
    overrides = spec.get("diagnostic_inla", spec["config"].get("diagnostic_inla", {}))
    if set(overrides) - {"rscript", "inla_threads", "inla_timeout"}:
        raise ValueError("Only INLA execution settings may override the frozen decoder")
    asts.config.update(overrides)
    return model, asts, dict(jar=jar_hash, jar_metadata=jar_sidecar, asts=asts_hash,
        asts_manifest=file_hash(str(spec["asts_checkpoint"]) + ".collection.json"))


def run_task(spec, output, *, device="cpu", groups=("crossover", "online"), resume=False, source=None):
    """Execute one paired task. Failures remain explicit rows and are resumable."""
    config = dict(spec["config"])
    if config.get("mode", "fixed_budget") != "fixed_budget":
        raise ValueError("These diagnostics require a declared fixed-budget protocol")
    config.update(mode="fixed_budget", verifier=dict(config.get("verifier", {}), enabled=False))
    key = (str(spec["data_root"]), spec["dataset"], spec.get("split", "test"), spec.get("layout", "current"))
    if key not in _SOURCES:
        _SOURCES.clear()
        _SOURCES[key] = SparseDataset(spec["dataset"], spec.get("split", "test"), spec["data_root"], spec.get("layout", "current"))
    expected_data = spec.get("provenance", {}).get("expected_data_identity")
    if expected_data is not None:
        data_key = (key[0], key[1], key[3])
        if data_key not in _DATA_IDENTITIES:
            _DATA_IDENTITIES[data_key] = _SOURCES[key].identity(full_hashes=True)
        if expected_data.get("hash_scope") != "full" or _DATA_IDENTITIES[data_key]["data_hash"] != expected_data.get("data_hash"):
            raise ValueError("Current dataset differs from the registered full frozen-data identity")
    seed = int(spec.get("master_seed", 0))
    task, reference, provenance = build_task(_SOURCES[key], spec["sample_id"], spec["thresholds"], config, seed)
    if not np.all(task.unit_costs == task.unit_costs[0]):
        raise ValueError("The 3x2 crossover currently requires a common unit price")
    model, asts, hashes = _load_models(spec, task, device)
    identity = dict(schema=SCHEMA, task_hash=task.hash, reference_hash=array_hash(reference),
        config_hash=digest(config), checkpoint_hashes=hashes, master_seed=seed,
        source=source or source_identity(), device=device, independent_unit=provenance["independent_unit"],
        task_spec_hash=digest(spec), groups=sorted(groups))
    task_id = digest([task.dataset, task.task_id, seed, task.hash])[:24]
    directory = Path(output) / task.dataset / task_id
    directory.mkdir(parents=True, exist_ok=True)
    identity_path = directory / "identity.json"
    if identity_path.exists() and read_json(identity_path) != identity:
        raise ValueError(f"Resume refused: diagnostic identity changed in {directory}")
    atomic_json(identity_path, identity)
    atomic_json(directory / "task.json", dict(spec=spec, source_record=provenance,
        warnings=dict(decoder_crossover_is_diagnostic=True, unchanged_effect_model=True,
            no_retraining_across_selection_seeds=True,
            thresholds_at_or_below_1e_6=[g.name for g in task.quality_contract.groups if g.epsilon <= 1e-6])))
    selectors = (["random", "asts", "jar_full"] if "crossover" in groups else ["jar_full"])
    if "online" in groups:
        selectors += ["jar_myopic", "jar_frozen_order"]
    rows = []
    costs = []
    for selector in selectors:
        target = directory / selector
        try:
            selection, state = _select(task, reference, selector, model, asts, config, identity, target, resume)
            costs.append(state.cost_total)
        except Exception as exc:
            failure = dict(selector=selector, stage="selection", status="failed", error=f"{type(exc).__name__}: {exc}")
            atomic_json(target / "failure.json", dict(failure, traceback=traceback.format_exc()))
            rows.append(failure)
            continue
        decoders = ["jar", "inla"] if "crossover" in groups and selector in ("random", "asts", "jar_full") else ["jar"]
        for decoder in decoders:
            try:
                row = _decode(task, reference, state, selection, decoder, model, asts,
                    target / decoder, identity, resume, Path(output) / "_inla_cache")
                membership = (["crossover"] if selector in ("random", "asts", "jar_full") and "crossover" in groups else [])
                if selector in ("jar_full", "jar_myopic", "jar_frozen_order") and decoder == "jar" and "online" in groups:
                    membership.append("online")
                rows.append(dict(row, diagnostic_groups=membership))
            except Exception as exc:
                failure = dict(selector=selector, decoder=decoder, stage="decoding", status="failed", error=f"{type(exc).__name__}: {exc}")
                atomic_json(target / decoder / "failure.json", dict(failure, traceback=traceback.format_exc()))
                rows.append(failure)
    if costs and not np.allclose(costs, costs[0], rtol=0, atol=1e-8):
        rows.append(dict(status="failed", stage="pairing", error="Selectors did not spend an identical collection budget"))
    complete = [row for row in rows if row["status"] == "completed"]
    contrasts = []
    for first_index, left in enumerate(complete):
        for right in complete[first_index + 1:]:
            shared = sorted(set(left["diagnostic_groups"]) & set(right["diagnostic_groups"]))
            if not shared:
                continue
            contrasts.append(dict(left=[left["selector"], left["decoder"]], right=[right["selector"], right["decoder"]],
                diagnostic_groups=shared, left_minus_right={metric: left["metrics"][metric] - right["metrics"][metric]
                for metric in ("fixed_nmae", "rho", "mse")}, identical_cost=abs(left["cost_total"] - right["cost_total"]) < 1e-8,
                identical_paid_mask=left["mask_hash"] == right["mask_hash"]))
    result = dict(schema=SCHEMA, dataset=task.dataset, sample_id=spec["sample_id"], master_seed=seed,
        independent_unit=provenance["independent_unit"], task_directory=str(directory),
        status="failed" if any(row["status"] == "failed" for row in rows) else "completed",
        rows=rows, paired_contrasts=contrasts)
    atomic_json(directory / "result.json", result)
    return result


def run_manifest(manifest, output, *, device="cpu", groups=("crossover", "online"), resume=False):
    if manifest.get("schema") != SCHEMA or not manifest.get("tasks"):
        raise ValueError(f"Expected a nonempty {SCHEMA} manifest")
    if set(groups) - {"crossover", "online"} or not groups:
        raise ValueError("Diagnostic groups must be crossover and/or online")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    run_identity = dict(manifest_hash=digest(manifest), source=source_identity(),
        environment=runtime_identity(device), device=device, groups=sorted(groups))
    identity_path = output / "manifest_identity.json"
    if identity_path.exists():
        if not resume:
            raise FileExistsError("Existing diagnostic output; use --resume or a new output directory")
        if read_json(identity_path) != run_identity:
            raise ValueError("Resume refused: manifest, source, device, or diagnostic groups changed")
    atomic_json(identity_path, run_identity)
    atomic_json(output / "manifest.json", manifest)
    results = []
    for index, spec in enumerate(manifest["tasks"]):
        print(f"[{index + 1}/{len(manifest['tasks'])}] {spec['dataset']} {spec['sample_id']} seed={spec.get('master_seed', 0)}", flush=True)
        try:
            result = run_task(spec, output, device=device, groups=groups, resume=resume, source=run_identity["source"])
        except Exception as exc:
            result = dict(dataset=spec.get("dataset"), sample_id=spec.get("sample_id"), master_seed=spec.get("master_seed", 0),
                status="failed", error=f"{type(exc).__name__}: {exc}", traceback=traceback.format_exc(), rows=[])
        results.append(result)
        atomic_json(output / "results.json", dict(schema=SCHEMA, results=results,
            completed=sum(row["status"] == "completed" for row in results),
            failed=sum(row["status"] == "failed" for row in results)))
        print(f"  {result['status']}" + (": " + result["error"] if "error" in result else ""), flush=True)
    fields = ["dataset", "sample_id", "master_seed", "independent_unit", "selector", "decoder", "status",
              "cost_total", "fixed_nmae", "remaining_nmae", "rho", "true_quality_pass", "max_group_loss", "mask_hash", "prediction_hash", "error"]
    with (output / "records.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for result in results:
            for row in result["rows"] or [dict(status="failed", error=result.get("error"))]:
                flat = {key: result.get(key) for key in ("dataset", "sample_id", "master_seed", "independent_unit")}
                flat.update({key: row.get(key) for key in fields if key in row})
                metrics = row.get("metrics", {})
                flat.update({key: metrics[key] for key in fields if key in metrics})
                flat["max_group_loss"] = max(metrics["group_losses"].values()) if metrics else None
                writer.writerow(flat)
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--groups", nargs="+", choices=("crossover", "online"), default=["crossover", "online"])
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args(argv)
    results = run_manifest(read_json(args.manifest), args.output, device=args.device, groups=args.groups, resume=args.resume)
    return 1 if any(row["status"] != "completed" for row in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
