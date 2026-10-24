"""Training-only layout feedback and matched decoder mask adaptation.

Layout fitting never updates JAR weights. Decoder adaptation creates NEW named
checkpoints; its random-mask control shares initialization, record/count schedule,
loss, optimizer, and update count with the mixed-mask model.
"""
from __future__ import annotations

import copy
from pathlib import Path
import time

import numpy as np
import torch

from .acquisition_diagnostics import asts_tiles
from .asts_jar import ASTSRankingPolicy, load_asts
from .contracts import ObservedState
from .data import SparseDataset, build_task
from .development import checkpoint_training_ids
from .legacy_runtime.data import allocate_budget, grid_coordinates
from .oracle import ObservationOracle
from .quality import deliver
from .utils import array_hash, atomic_json, digest, file_hash, read_json, seed_for, source_identity

ADAPTATION = dict(updates=256, learning_rate=1e-4, weight_decay=.01, gradient_clip=5.,
    training_seeds=[0, 1, 2], families=["random", "asts", "jar_feedback", "jar_full"],
    loss="unknown MAE + 0.1 Gaussian score; original reconstruction loss",
    changed_parameters="encoder/context/decoder; impact head and prior frozen",
    source="original JAR fit record population; full native tasks; budget .4; original thresholds and unit costs")


def training_source(spec, ids):
    source = SparseDataset(spec["dataset"], "train", spec["data_root"], spec.get("layout", "current"))
    if source.identity(full_hashes=True)["data_hash"] != spec["provenance"]["expected_data_identity"]["data_hash"]:
        raise ValueError("Training source differs from frozen prepared data")
    if not ids or not set(ids) <= set(source.by_id):
        raise ValueError("Every layout/adaptation record must be in the actual training split")
    if set(ids) & set(spec["provenance"]["development_source"]["ids"]):
        raise ValueError("Training and frozen development partitions overlap")
    source.records = [source.by_id[i] for i in sorted(ids)]
    source.by_id = {r["sample_id"]: r for r in source.records}
    return source


def training_task(spec, source, sample):
    config = copy.deepcopy(spec["config"])
    config.update(split="train", budget_fraction=.4, initial_fraction=0., mode="fixed_budget", verifier={"enabled": False})
    return build_task(source, sample, spec["thresholds"], config, 0)[:2]


def fit_layout(spec, output, device):
    """ASTS residual-greedy layout with fixed ASTS initialization/spacing and JAR feedback.

    Evaluate each prefix on full native TRAIN records. Native per-tile quotas cap
    each mask at 40%, including incomplete edge tiles. The local rank contribution
    is its still-missing absolute normalized error / full-record entry count,
    summed across training records/tiles. Values of unpurchased entries appear
    ONLY in this offline training target, never as decoder input.
    """
    from methods.models import load_model
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    asts_meta = read_json(spec["asts_checkpoint"] + ".collection.json")
    ids = asts_meta["training_record_ids"]
    ids = ids[spec["dataset"]] if isinstance(ids, dict) else ids
    source = training_source(spec, ids)
    model = load_model(spec["jar_checkpoint"], device=device)
    if file_hash(spec["jar_checkpoint"]) != spec["jar_checkpoint_hash"]:
        raise ValueError("Frozen JAR checkpoint changed before layout fit")
    tasks = [training_task(spec, source, sample) for sample in sorted(ids)]
    asts, _ = load_asts(spec, tasks[0][0])
    identity = dict(source=source_identity(), jar_hash=spec["jar_checkpoint_hash"],
        asts_hash=spec["asts_checkpoint_hash"], asts_metadata_hash=spec["asts_metadata_hash"],
        records=sorted(ids), data_hash=spec["provenance"]["expected_data_identity"]["data_hash"], device=device,
        rule="fixed ASTS initialization/geometry; prefix-wise frozen-JAR missing NMAE residual")
    path = output / "jar_feedback.checkpoint"
    if (output / "fit.json").exists():
        prior = read_json(output / "fit.json")
        if prior["identity"] != identity or file_hash(path) != prior["checkpoint_hash"]:
            raise ValueError("Layout fit resume identity changed")
        return path
    atomic_json(output / "identity.json", identity)
    initial = min(int(asts.config["initial_sensors"]), int(asts.residual_rank_length))
    chosen = asts.ranking[:initial].tolist()
    goal = int(asts.residual_rank_length)
    coordinates = grid_coordinates(asts.layout.grid_shape)
    active = np.ptp(coordinates, axis=0) > 1e-12
    separation = float(asts.selected_config["minimum_distance"])
    boundary = float(asts.selected_config["boundary_distance"])
    eligible = np.zeros(asts.layout.units, bool)
    for task, _ in tasks:
        for _, mapping in asts_tiles(task, asts):
            eligible |= mapping >= 0
    if not np.all(eligible[chosen]):
        raise ValueError("Shared ASTS initialization is ineligible on registered training records")
    histories, score_history = [], []
    evidence = [{"predictions": [], "purchased": []} for _ in tasks]
    started = time.perf_counter()
    checkpoint_before = file_hash(spec["jar_checkpoint"])
    while True:
        scores = np.zeros(asts.layout.units)
        nmaes, paid_counts = [], []
        for index, (task, reference) in enumerate(tasks):
            mappings = [mapping for _, mapping in asts_tiles(task, asts)]
            total = int(np.floor((task.budget_cap + 1e-9) / task.unit_costs[0]))
            quotas = allocate_budget([int((m >= 0).sum()) for m in mappings], total)
            purchased = np.zeros(task.n_units, bool)
            for mapping, quota in zip(mappings, quotas):
                valid = mapping[chosen]
                valid = valid[valid >= 0][:quota]
                purchased[valid] = True
            mask = purchased[task.unit_of_entry]
            state = ObservedState(np.where(mask, reference, np.nan), purchased,
                float(task.unit_costs[purchased].sum()), len(chosen))
            if state.cost_total > task.budget_cap + 1e-9:
                raise ValueError("Training layout prefix exceeded the fixed deployment budget")
            prediction = deliver(model.infer(task, state).prediction, state, task)
            errors = np.abs(prediction - reference) / task.scales
            unit_error = np.bincount(task.unit_of_entry, weights=errors / task.n_entries, minlength=task.n_units)
            for mapping in mappings:
                valid = mapping >= 0
                scores[np.flatnonzero(valid)] += unit_error[mapping[valid]]
            nmaes.append(float(errors.mean()))
            paid_counts.append(int(purchased.sum()))
            evidence[index]["predictions"].append(prediction)
            evidence[index]["purchased"].append(purchased)
        scores /= len(tasks)
        score_history.append(scores.copy())
        row = dict(prefix=chosen.copy(), mean_training_nmae=float(np.mean(nmaes)), purchased_counts=paid_counts)
        if len(chosen) >= goal:
            histories.append(row)
            break
        remaining = np.setdiff1d(np.flatnonzero(eligible), chosen)
        distances = np.min(np.linalg.norm(coordinates[remaining, None] - coordinates[chosen], axis=-1), axis=1)
        interior = coordinates[remaining][:, active]
        valid = (distances >= separation) & np.all((interior >= boundary) & (interior <= 1 - boundary), axis=1)
        remaining = remaining[valid]
        if not len(remaining):
            raise ValueError("Fixed ASTS geometry became infeasible; do not relax it")
        unit = int(remaining[np.lexsort((remaining, -scores[remaining]))[0]])
        row.update(next_unit=unit, next_score=float(scores[unit]))
        histories.append(row)
        chosen.append(unit)
        atomic_json(output / "fit-prefix.json", dict(identity=identity, history=histories))
    state = read_json(spec["asts_checkpoint"])
    state["ranking"] = chosen + [i for i in range(asts.layout.units) if i not in set(chosen)]
    atomic_json(path, state)
    meta = copy.deepcopy(asts_meta)
    historical = {k: meta.pop(k) for k in ("history", "field_visits", "training_seconds",
        "training_environment_id", "fidelity", "capabilities") if k in meta}
    meta.update(checkpoint_hash=file_hash(path), training_record_ids=sorted(ids),
        parent_asts=dict(checkpoint_hash=spec["asts_checkpoint_hash"], original_fitting_metadata=historical),
        history=histories, training_seconds=time.perf_counter() - started,
        field_visits=len(tasks) * len(histories),
        fidelity="ASTS-style residual layout with frozen JAR feedback; no new INLA fit",
        feedback=dict(kind="frozen_JAR", checkpoint_hash=spec["jar_checkpoint_hash"],
            initialization="original fitted ASTS first initial_sensors; same chosen spacing/boundary",
            objective="sum of missing normalized absolute error / full-record size; equal record weights",
            prior_INLA_fitting_repeated=False), training_source=source_identity())
    atomic_json(str(path) + ".collection.json", meta)
    for index, (task, reference) in enumerate(tasks):
        np.savez_compressed(output / f"training-{index:03d}.npz", reference=reference, scales=task.scales,
            predictions=np.asarray(evidence[index]["predictions"]), purchased=np.asarray(evidence[index]["purchased"]),
            unit_of_entry=task.unit_of_entry, unit_costs=task.unit_costs,
            mappings=np.asarray([mapping for _, mapping in asts_tiles(task, asts)]))
    np.savez_compressed(output / "scores.npz", scores=np.asarray(score_history))
    if file_hash(spec["jar_checkpoint"]) != checkpoint_before:
        raise ValueError("Layout fit changed frozen JAR weights")
    atomic_json(output / "fit.json", dict(identity=identity, checkpoint_hash=file_hash(path),
        training_records=sorted(ids), history=histories, training_seconds=time.perf_counter() - started,
        frozen_JAR_unchanged=True, selected_config=asts.selected_config))
    return path


def register_layout(spec, path):
    spec = copy.deepcopy(spec)
    meta = read_json(str(path) + ".collection.json")
    spec.update(jar_layout_checkpoint=str(path), jar_layout_checkpoint_hash=file_hash(path), jar_layout_metadata_hash=digest(meta))
    spec["provenance"]["checkpoint_training_records"]["jar_layout"] = sorted(checkpoint_training_ids(meta, "asts", spec["dataset"]))
    return spec


def mask_bank(spec, output, device):
    """Collect fixed full native training trajectories, never development masks."""
    from .asts_jar import load_selectors
    from .selection_value_diagnostics import make_policy, _select_paid_only
    from methods.models import load_model
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    metadata = read_json(spec["jar_checkpoint"] + ".json")
    ids = sorted(checkpoint_training_ids(metadata, "jar", spec["dataset"]))
    source = training_source(spec, ids)
    identity = dict(source=source_identity(), spec=digest(spec), device=device, records=ids, protocol=ADAPTATION)
    if (output / "bank.json").exists():
        old = read_json(output / "bank.json")
        if old["identity"] != identity or any(file_hash(output / p) != h for p, h in old["evidence_hashes"].items()):
            raise ValueError("Training mask bank resume identity changed")
        return old
    model = load_model(spec["jar_checkpoint"], device=device)
    records, hashes = [], {}
    arms = ["random", "asts_jar", "asts_jar_feedback", "jar_full"]
    for index, sample in enumerate(ids):
        task, reference = training_task(spec, source, sample)
        # The loader's development-record overlap guard is inappropriate for a
        # TRAIN bank; keep it applied to the original held-out registration.
        selectors, _ = load_selectors(spec, task, arms)
        prefixes = []
        for arm in arms:
            oracle = ObservationOracle(task, reference)
            rng_seed = seed_for(0, "training_mask_bank", sample)
            policy = make_policy(task, oracle.state(), model, arm, spec["config"], np.random.default_rng(rng_seed), selectors)
            random_rng, candidate_rng = np.random.default_rng(rng_seed), np.random.default_rng(seed_for(rng_seed, "worlds"))
            masks = [oracle.state().purchased.copy()]
            decisions = []
            while np.any(~oracle.state().purchased & (task.unit_costs <= oracle.remaining_budget + 1e-9)):
                units, decision = _select_paid_only(task, oracle.state(), model, policy, random_rng, candidate_rng, spec["config"])
                if not units:
                    raise ValueError("Empty training bank action")
                oracle.acquire(np.asarray(units, int))
                masks.append(oracle.state().purchased.copy())
                decisions.append(dict(units=units, policy=decision))
            prefixes.append(np.asarray(masks))
            atomic_json(output / f"record-{index:03d}-{arm}.json", dict(sample_id=sample, arm=arm,
                decisions=decisions, ledger=oracle.ledger, task_hash=task.hash))
        masks = np.asarray(prefixes)
        if np.any(masks.sum(axis=2) != masks[0].sum(axis=1)):
            raise ValueError("Training mask families have unequal prefix purchase counts")
        path = output / f"record-{index:03d}.npz"
        np.savez_compressed(path, reference=reference, purchased=masks,
            counts=masks[0].sum(axis=1), unit_of_entry=task.unit_of_entry, scales=task.scales)
        hashes[path.name] = file_hash(path)
        records.append(dict(sample_id=sample, file=path.name, task_hash=task.hash, n_units=task.n_units,
            counts=masks[0].sum(axis=1).tolist()))
    bank = dict(identity=identity, records=records, evidence_hashes=hashes, arms=arms,
                all_families_equal_count=True, training_only=True)
    atomic_json(output / "bank.json", bank)
    return bank


def adapt_decoder(spec, bank_directory, output, device, condition, seed, *, updates=None):
    """Matched continuation, with fixed acquisition-head weights and prior.

    These are adaptation seeds of one pretrained model, NOT independent training
    from scratch. Only mask families differ across each random/mixed pair.
    """
    from methods.models import load_model
    if condition not in ("random_control", "mask_mixture") or seed not in ADAPTATION["training_seeds"]:
        raise ValueError("Unregistered adaptation condition/seed")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    bank_directory = Path(bank_directory)
    bank = read_json(bank_directory / "bank.json")
    if any(file_hash(bank_directory / p) != h for p, h in bank["evidence_hashes"].items()):
        raise ValueError("Training mask bank evidence changed")
    ids = [r["sample_id"] for r in bank["records"]]
    source = training_source(spec, ids)
    model = load_model(spec["jar_checkpoint"], device=device)
    original_prior = digest([model.prior.mean, model.prior.basis, model.prior.latent_std, model.prior.residual_std])
    original_head = {k: p.detach().clone() for k, p in model.network.impact.named_parameters()}
    protocol = dict(ADAPTATION, updates=ADAPTATION["updates"] if updates is None else updates)
    identity = dict(source=source_identity(), bank_hash=file_hash(bank_directory / "bank.json"), condition=condition,
        adaptation_seed=seed, parent_checkpoint_hash=file_hash(spec["jar_checkpoint"]), device=device, protocol=protocol)
    if identity["parent_checkpoint_hash"] != spec["jar_checkpoint_hash"]:
        raise ValueError("Frozen parent JAR changed before adaptation")
    path = output / "model.npz"
    if (output / "adaptation.json").exists():
        old = read_json(output / "adaptation.json")
        if old["identity"] != identity or file_hash(path) != old["checkpoint_hash"]:
            raise ValueError("Decoder adaptation resume identity changed")
        return path
    atomic_json(output / "identity.json", identity)
    tasks = [training_task(spec, source, sample) for sample in ids]
    data = [np.load(bank_directory / r["file"], allow_pickle=False) for r in bank["records"]]
    for parameter in model.network.impact.parameters():
        parameter.requires_grad_(False)
    model.network.train()
    optimizer = torch.optim.AdamW([p for p in model.network.parameters() if p.requires_grad],
        lr=protocol["learning_rate"], weight_decay=protocol["weight_decay"])
    rng = np.random.default_rng(seed_for(seed, "matched_decoder_schedule"))
    record_order = np.tile(np.arange(len(tasks)), int(np.ceil(protocol["updates"] / len(tasks))))
    for start in range(0, len(record_order), len(tasks)):
        rng.shuffle(record_order[start:start + len(tasks)])
    history, schedule = [], []
    started = time.perf_counter()
    try:
        for step, index in enumerate(record_order[:protocol["updates"]]):
            index = int(index)
            task, reference = tasks[index]
            prefix = int(rng.integers(data[index]["purchased"].shape[1]))
            family = step % len(ADAPTATION["families"])
            count = int(data[index]["counts"][prefix])
            # Equal record, cost and count even when mixture selects a layout prefix.
            random_units = np.random.default_rng(seed_for(seed, "matched_mask", step)).choice(task.n_units, count, replace=False)
            random_mask = np.zeros(task.n_units, bool)
            random_mask[random_units] = True
            purchased = (data[index]["purchased"][family, prefix].copy()
                         if condition == "mask_mixture" and family else random_mask)
            if purchased.sum() != count:
                raise ValueError("Mask mixture changed observed count")
            mask = purchased[task.unit_of_entry]
            state = ObservedState(np.where(mask, reference, np.nan), purchased,
                float(task.unit_costs[purchased].sum()), prefix)
            _, prediction, sigma, _ = model._forward(task, state)
            target = torch.tensor((reference - task.means) / task.scales, dtype=torch.float32, device=model.device)
            missing = torch.tensor(~mask, device=model.device)
            error = prediction[missing] - target[missing]
            loss = (error.abs() + .1 * (torch.log(sigma[missing]) + .5 * (error / sigma[missing])**2)).mean()
            if not torch.isfinite(loss):
                raise FloatingPointError("Nonfinite decoder adaptation loss")
            optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.network.parameters(), protocol["gradient_clip"])
            optimizer.step()
            model._cache_key, model._cache = None, None
            row = dict(step=step, sample_id=ids[index], family=ADAPTATION["families"][family] if condition == "mask_mixture" else "random",
                matched_family=ADAPTATION["families"][family], prefix=prefix, purchase_count=count,
                cost_total=state.cost_total, mask_hash=array_hash(purchased), loss=float(loss.detach()))
            history.append(row)
            schedule.append(dict(step=step, sample_id=ids[index], prefix=prefix, family=family, count=count))
            if (step + 1) % 16 == 0:
                atomic_json(output / "training-prefix.json", dict(identity=identity, history=history))
    finally:
        for handle in data:
            handle.close()
    if any(not torch.equal(p, original_head[k]) for k, p in model.network.impact.named_parameters()):
        raise ValueError("Decoder adaptation altered frozen impact-head parameters")
    if digest([model.prior.mean, model.prior.basis, model.prior.latent_std, model.prior.residual_std]) != original_prior:
        raise ValueError("Decoder adaptation altered prior")
    model.metadata.update(neural_record_ids=sorted(set(model.metadata["neural_record_ids"]) | set(ids)),
        adaptation=dict(identity=identity, schedule_hash=digest(schedule), training_record_ids=ids,
            impact_head_weights_frozen=True, prior_frozen=True, full_native_tasks=True,
            seed_interpretation="adaptation repeats of one pretrained checkpoint; not independent training from scratch"))
    model.network.eval()
    model.save(path)
    atomic_json(output / "adaptation.json", dict(identity=identity, checkpoint_hash=file_hash(path),
        schedule=schedule, schedule_hash=digest(schedule), history=history,
        adaptation_seconds=time.perf_counter() - started, prior_unchanged=True, impact_head_weights_unchanged=True))
    return path
