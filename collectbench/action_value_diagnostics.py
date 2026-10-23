"""Validation-only action replay: screening, value estimation, and calibration.

Root proposals and predicted scores are saved before counterfactual evaluation.
True returns enter only the evaluation branch or an explicitly paid state.
This is a diagnostic of a frozen planner, not an oracle-assisted selector.
"""
from __future__ import annotations

import argparse
import copy
import csv
from dataclasses import replace
from pathlib import Path
import time
import traceback

import numpy as np
from scipy.stats import rankdata

from .acquisition_diagnostics import (
    _load_models, acquire_asts, acquire_random, asts_tiles, runtime_identity,
)
from .checkpoint import save_checkpoint
from .data import SparseDataset, build_task
from .development import checkpoint_training_ids, partition_training
from .legacy_runtime.data import allocate_budget
from .oracle import ObservationOracle
from .quality import deliver, evaluate
from .utils import array_hash, atomic_json, digest, file_hash, read_json, seed_for, source_identity
from methods.joint_acquisition.model import group_losses, reveal_batch
from methods.joint_acquisition.policy import JointPolicy
from methods.quality_acquisition.candidates import CandidateGenerator

SCHEMA = "jar-action-value-diagnostics-v1"
DEFAULTS = dict(state_fractions=[0., .1, .2, .3],
                state_selectors=["random", "asts", "jar_full"],
                random_batches=4, max_single_units=32)
_SOURCES = {}
_SOURCE_IDENTITIES = {}


def checked_settings(settings):
    result = dict(DEFAULTS, **settings)
    fractions = result["state_fractions"]
    if (not fractions or any(isinstance(f, bool) or not isinstance(f, (int, float))
                            or not np.isfinite(f) or not 0 <= f < 1 for f in fractions)
            or sorted(set(fractions)) != list(fractions)):
        raise ValueError("State fractions must be unique, increasing, finite, and in [0,1)")
    selectors = result["state_selectors"]
    if (not selectors or len(set(selectors)) != len(selectors)
            or set(selectors) - {"random", "asts", "jar_full"}):
        raise ValueError("Invalid state selectors")
    for key in ("random_batches", "max_single_units"):
        value = result[key]
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 128:
            raise ValueError(f"{key} must be an integer in [1,128]")
    return result


def _policy(model, task, state, config, seed):
    policy = JointPolicy(model, "joint_acquisition", config, np.random.default_rng(seed))
    policy.reset(task.public_view(), state)
    fraction = float(config.get("batch_fraction", 0.))
    policy.batch_size = max(int(config.get("batch_size", 1)), int(np.ceil(fraction * task.n_units)))
    if not 0 <= fraction <= 1 or policy.batch_size < 1:
        raise ValueError("Invalid planner batch size")
    policy.evaluations = 0
    return policy


class _RootPoolPolicy(JointPolicy):
    """Change only the diagnostic root pool; retain the existing child planner."""
    def _shortlist(self, state, field, available, remaining):
        if state.hash == self.replay_root_hash:
            return self.replay_batches
        return super()._shortlist(state, field, available, remaining)


def _score_pool(model, task, state, config, seed, batches, field, tables, depth):
    width, outcomes = int(config.get("action_limit", 4)), int(config.get("outcome_samples", 3))
    bound = len(batches) * outcomes * sum((width * outcomes)**level for level in range(depth))
    if bound > int(config.get("max_replay_evaluations", 4096)):
        raise ValueError("Expanded root pool exceeds max_replay_evaluations")
    scores = {}
    for batch in batches:
        # An extra probe must not alter the random continuation of an existing
        # root action. This controlled diagnostic uses action-specific streams;
        # production's shared traversal RNG remains unchanged.
        units = tuple(sorted(batch))
        policy = _RootPoolPolicy(model, "joint_acquisition", config,
                                 np.random.default_rng(seed_for(seed, "root_action", units)))
        policy.reset(task.public_view(), state)
        policy.batch_size = _policy(model, task, state, config, seed).batch_size
        policy.evaluations = 0
        policy.replay_root_hash, policy.replay_batches = state.hash, [units]
        _, _, rows = policy._search(state, field, task.budget_cap - state.cost_total,
                                    depth, "fixed_budget", tables)
        scores[units] = rows[0]["expected_objective"]
    return scores


def _asts_batch(task, state, asts, count):
    ranked = []
    for _, mapping in asts_tiles(task, asts):
        order = np.asarray(asts.ranking, int)
        if sorted(order.tolist()) != list(range(len(mapping))):
            raise ValueError("ASTS ranking is not a tile permutation")
        ids = mapping[order]
        ids = ids[ids >= 0]
        ranked.append(ids[~state.purchased[ids]])
    quotas = allocate_budget([len(ids) for ids in ranked], count)
    return tuple(int(u) for ids, quota in zip(ranked, quotas) for u in ids[:quota])


def plan_state(task, state, model, asts, policy_config, settings, seed):
    """Paid-state-only boundary. This function has no reference-data argument."""
    settings = checked_settings(settings)
    if not np.all(task.unit_costs == task.unit_costs[0]):
        raise ValueError("Action attribution requires equal-price units for matched costs")
    policy = _policy(model, task, state, policy_config, seed)
    remaining = task.budget_cap - state.cost_total
    available = policy._available(state, remaining)
    if not len(available):
        raise ValueError("No affordable candidate action at this state")
    field = model.infer(task, state)
    shortlisted = policy._shortlist(state, field, available, remaining)
    count = min(policy.batch_size, len(available),
                int(np.floor((remaining + 1e-9) / task.unit_costs[0])))
    proposals = {}

    def add(units, origin):
        units = tuple(sorted(map(int, units)))
        if len(units) != count or len(set(units)) != count or not set(units) <= set(available):
            raise ValueError("Candidate batches must contain equal numbers of affordable fresh units")
        proposals.setdefault(units, []).append(origin)

    for batch in shortlisted:
        add(batch, "jar_shortlist")
    add(_asts_batch(task, state, asts, count), "asts")
    variance = np.bincount(task.unit_of_entry, weights=field.std**2 * ~state.mask,
                           minlength=task.n_units)
    add(available[np.lexsort((available, -variance[available]))][:count], "variance")
    probe_rng = np.random.default_rng(seed_for(seed, "external_proposals"))
    for index in range(settings["random_batches"]):
        add(probe_rng.choice(available, count, replace=False), f"random_{index}")
    batches = list(proposals)
    n_probe = min(settings["max_single_units"], len(available))
    branch = policy.width * policy.outcomes
    scoring_calls = len(batches) * policy.outcomes * (1 + sum(branch**level for level in range(policy.depth)))
    continuation_calls = len(batches) * (policy.depth + sum(
        sum(branch**level for level in range(1, depth + 1)) for depth in range(1, policy.depth)))
    evaluation_bound = 1 + n_probe + scoring_calls + continuation_calls
    if evaluation_bound > int(policy_config.get("max_replay_evaluations", 4096)):
        raise ValueError("Action replay exceeds max_replay_evaluations; reduce probe count or depth")
    root_tables = model.sample(task, state, field, policy.outcomes,
                               np.random.default_rng(seed_for(seed, "shared_root_outcomes")))
    one_step = _score_pool(model, task, state, policy_config, seed_for(seed, "one_step"),
                           batches, field, root_tables, 1)
    horizon = _score_pool(model, task, state, policy_config, seed_for(seed, "horizon"),
                          batches, field, root_tables, policy.depth)
    # Probe a declared mixture of head-ranked and random single units, not all
    # combinations. All labels below are conditional on this finite probe set.
    impact_parts = []
    chunk = max(1, int(policy_config.get("impact_chunk_size", 512)))
    for start in range(0, len(available), chunk):
        impact_parts.append(model.impacts(task, state, field, available[start:start + chunk]))
    impacts = np.concatenate(impact_parts)
    head_gain = policy._rho(field.group_risks) - policy._rho(np.maximum(0., field.group_risks - impacts))
    top = available[np.lexsort((available, -head_gain))]
    chosen = list(map(int, top[:(n_probe + 1) // 2]))
    others = np.setdiff1d(available, chosen)
    chosen += list(map(int, probe_rng.choice(others, n_probe - len(chosen), replace=False)))
    index_of = {int(unit): index for index, unit in enumerate(available)}
    rows = [dict(action_id=digest(batch)[:16], units=list(batch), origins=proposals[batch],
                 cost=float(task.unit_costs[list(batch)].sum()),
                 predicted_one_step_rho=one_step[batch], predicted_horizon_rho=horizon[batch])
            for batch in batches]
    singles = [dict(unit=unit, predicted_group_gain=impacts[index_of[unit]].tolist(),
                    predicted_rho_gain=float(head_gain[index_of[unit]])) for unit in chosen]
    return dict(state_hash=state.hash, cost_total=state.cost_total,
                prediction=deliver(field.prediction, state, task).tolist(),
                group_names=[g.name for g in task.quality_contract.groups],
                group_epsilons=[g.epsilon for g in task.quality_contract.groups],
                predicted_rho=float(policy._rho(field.group_risks)),
                predicted_group_losses=field.group_risks.tolist(), actions=rows, single_units=singles,
                depth=policy.depth, outcome_samples=policy.outcomes, batch_size=count,
                reconstruction_evaluation_upper_bound=evaluation_bound,
                seed=seed, policy_config=policy_config,
                outcome_source="raw_frozen_model; shared root samples; compatibility gate excluded",
                search_rng="per-root-action streams; controlled replay, not production traversal RNG",
                scope="finite candidate pool; no global action optimality claim")


def _correlation(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 2 or np.ptp(x) == 0 or np.ptp(y) == 0:
        return None
    return float(np.corrcoef(rankdata(x), rankdata(y))[0, 1])


def summarize_state(plan, rows, single_rows, before):
    """Separate root screening regret from scoring regret at a matched horizon."""
    costs = np.asarray([row["final_cost"] for row in rows], float)
    if not np.isfinite(costs).all() or not np.allclose(costs, costs[0], rtol=0., atol=1e-8):
        raise ValueError("Root-choice comparison requires equal finite horizon costs")
    steps = [len(row["continuation"]) for row in rows]
    if len(set(steps)) != 1 or not steps[0]:
        raise ValueError("Root-choice comparison requires equal positive realized horizon lengths")
    shortlist = [row for row in rows if "jar_shortlist" in row["origins"]]
    ordered = lambda r: (r["predicted_horizon_rho"], r["cost"], r["units"])
    chosen = min(shortlist, key=ordered)
    best_pool = min(rows, key=lambda r: (r["true_horizon_rho"], r["units"]))
    best_shortlist = min(shortlist, key=lambda r: (r["true_horizon_rho"], r["units"]))
    # This identity holds for the SAME realized continuation protocol and costs.
    best = best_pool["true_horizon_rho"]
    screening = best_shortlist["true_horizon_rho"] - best
    scoring = chosen["true_horizon_rho"] - best_shortlist["true_horizon_rho"]
    one_step_choice = min(shortlist, key=lambda r: (r["predicted_one_step_rho"], r["cost"], r["units"]))
    predicted = np.asarray([r["predicted_group_gain"] for r in single_rows])
    actual = np.asarray([r["true_group_gain"] for r in single_rows])
    sign = lambda a: np.where(np.abs(a) <= 1e-12, 0., np.sign(a))
    predicted_risk = np.asarray(plan["predicted_group_losses"])
    true_risk = np.asarray([before["group_losses"][name] for name in plan["group_names"]])
    predicted_gain = float(plan["predicted_rho"]) - np.asarray([r["predicted_one_step_rho"] for r in rows])
    true_gain = float(before["rho"]) - np.asarray([r["true_one_step_rho"] for r in rows])
    # Numerical ties are distinct from improvements; these tolerances are not
    # tuned decision thresholds or a criterion for accepting a research claim.
    predicted_tolerance = 1e-12 + 1e-9 * abs(float(plan["predicted_rho"]))
    true_tolerance = 1e-12 + 1e-9 * abs(float(before["rho"]))
    optimistic = predicted_gain > predicted_tolerance
    false_optimism = optimistic & (true_gain <= true_tolerance)
    optimism_count = int(optimistic.sum())
    paired_delta = float(chosen["true_horizon_rho"] - one_step_choice["true_horizon_rho"])
    equal = np.isclose(chosen["true_horizon_rho"], one_step_choice["true_horizon_rho"], rtol=1e-9, atol=1e-12)
    best_ids = {r["action_id"] for r in rows if np.isclose(r["true_horizon_rho"], best, rtol=1e-9, atol=1e-12)}
    in_shortlist = {r["action_id"] for r in shortlist}
    return dict(pool_size=len(rows), shortlist_size=len(shortlist),
        chosen_action=chosen["action_id"], best_probed_action=best_pool["action_id"],
        shortlist_best_hit=bool(best_ids & in_shortlist),
        screening_regret=float(screening), scoring_regret=float(scoring),
        total_regret=float(chosen["true_horizon_rho"] - best),
        horizon_rank_correlation=_correlation([r["predicted_horizon_rho"] for r in rows],
                                             [r["true_horizon_rho"] for r in rows]),
        one_step_rank_correlation=_correlation([r["predicted_one_step_rho"] for r in rows],
                                              [r["true_one_step_rho"] for r in rows]),
        one_step_choice=one_step_choice["action_id"],
        one_step_scoring_regret=float(one_step_choice["true_one_step_rho"] - min(r["true_one_step_rho"] for r in shortlist)),
        full_choice_one_step_regret=float(chosen["true_one_step_rho"] - min(r["true_one_step_rho"] for r in rows)),
        # Signed bias and absolute calibration error are reported per group too.
        group_risk_bias=(predicted_risk - true_risk).tolist(),
        group_risk_absolute_error=np.abs(predicted_risk - true_risk).tolist(),
        risk_bias_mean=float(np.mean(predicted_risk - true_risk)),
        risk_mae_mean=float(np.mean(np.abs(predicted_risk - true_risk))),
        risk_underestimate_fraction=float(np.mean(predicted_risk < true_risk - (1e-12 + 1e-9 * np.abs(true_risk)))),
        predicted_one_step_gain_rank_correlation=_correlation(predicted_gain, true_gain),
        false_optimism_fraction=float(false_optimism.sum() / optimism_count) if optimism_count else None,
        false_optimism_count=int(false_optimism.sum()), optimistic_action_count=optimism_count,
        full_minus_myopic_horizon_rho=paired_delta,
        full_minus_myopic_horizon_nmae=float(chosen["true_horizon_nmae"] - one_step_choice["true_horizon_nmae"]),
        full_vs_myopic_choice_diff=chosen["action_id"] != one_step_choice["action_id"],
        full_myopic_horizon_outcome=0 if equal else -1 if paired_delta < 0 else 1,
        comparison_horizon_cost=float(costs[0]),
        comparison_horizon_steps=steps[0], multi_step_comparison_eligible=steps[0] > 1,
        effect_sign_agreement=float(np.mean(sign(predicted) == sign(actual))),
        effect_mae=float(np.mean(np.abs(predicted - actual))),
        effect_rho_rank_correlation=_correlation([r["predicted_rho_gain"] for r in single_rows],
                                                [r["true_rho_gain"] for r in single_rows]),
        full_choice_true_nmae=chosen["true_horizon_nmae"],
        full_choice_true_rho=chosen["true_horizon_rho"],
        regret_scope="best probed root; real returns; frozen policy with shrinking remaining horizon")


def evaluate_plan(task, state, model, plan, reference):
    """Offline evaluator. Root actions/scores are already frozen in ``plan``."""
    if state.hash != plan["state_hash"]:
        raise ValueError("Frozen action plan and paid state differ")
    before = evaluate(np.asarray(plan["prediction"]), reference, task, state)
    before_groups = np.asarray([before["group_losses"][g.name] for g in task.quality_contract.groups])
    rows, single_rows, arrays = [], [], {}
    for item in plan["single_units"]:
        future = reveal_batch(task, state, [item["unit"]], reference)
        field = model.infer(task, future)
        prediction = deliver(field.prediction, future, task)
        metrics = evaluate(prediction, reference, task, future)
        actual = before_groups - group_losses(task, prediction, reference)
        single_rows.append(dict(item, true_group_gain=actual.tolist(),
            true_rho_gain=before["rho"] - metrics["rho"], cost=float(task.unit_costs[item["unit"]])))
        arrays[f"unit_{item['unit']}"] = prediction
    for item in plan["actions"]:
        future = reveal_batch(task, state, item["units"], reference)
        field = model.infer(task, future)
        first_prediction = deliver(field.prediction, future, task)
        first = evaluate(first_prediction, reference, task, future)
        steps = [dict(units=item["units"], cost_total=future.cost_total)]
        # A fair horizon comparison must reveal REAL returns, then let the SAME
        # frozen policy choose its continuation using only that paid state.
        for depth in range(plan["depth"] - 1, 0, -1):
            policy = _policy(model, task, future, plan["policy_config"],
                             seed_for(plan["seed"], "actual_continuation", item["action_id"], depth))
            remaining = task.budget_cap - future.cost_total
            if not len(policy._available(future, remaining)):
                break
            _, batch, _ = policy._search(future, field, remaining, depth, "fixed_budget")
            if not batch:
                break
            future = reveal_batch(task, future, batch, reference)
            field = model.infer(task, future)
            steps.append(dict(units=list(batch), cost_total=future.cost_total))
        prediction = deliver(field.prediction, future, task)
        final = evaluate(prediction, reference, task, future)
        rows.append(dict(item, true_one_step_rho=first["rho"], true_one_step_nmae=first["fixed_nmae"],
            true_one_step_groups=first["group_losses"], true_horizon_rho=final["rho"],
            true_horizon_nmae=final["fixed_nmae"], true_horizon_groups=final["group_losses"],
            final_cost=future.cost_total, continuation=steps,
            final_paid_mask_hash=array_hash(future.purchased)))
        arrays[item["action_id"] + "_one_step"] = first_prediction
        arrays[item["action_id"] + "_horizon"] = prediction
    if not np.allclose([r["final_cost"] for r in rows], rows[0]["final_cost"], rtol=0, atol=1e-8):
        raise ValueError("Counterfactual horizon costs differ; regret attribution is invalid")
    return dict(before=before, actions=rows, single_units=single_rows,
                summary=summarize_state(plan, rows, single_rows, before)), arrays


def state_snapshots(task, reference, model, asts, config, settings, seed, selector):
    """Yield states and receipts; model mismatch remains an explicit failure."""
    rates = settings["state_fractions"]
    if selector in ("random", "asts"):
        for rate in rates:
            partial = replace(task, budget_cap=rate * task.cost_full, initial_units=())
            oracle = ObservationOracle(partial, reference)
            if selector == "random":
                acquire_random(partial, oracle, config.get("policy", {}), seed)
            else:
                acquire_asts(partial, oracle, asts)
            # Reissue the exact paid prefix against the registered FULL task.
            # Saved receipts must restore against task.json, including at 0%.
            full_oracle = ObservationOracle(task, reference)
            for transaction in oracle.uses:
                full_oracle.acquire(np.asarray(transaction["units"], int), transaction["purpose"])
            yield rate, full_oracle.state(), full_oracle.snapshot()
        return
    oracle = ObservationOracle(task, reference)
    policy = JointPolicy(model, "joint_acquisition", config.get("policy", {}), np.random.default_rng(seed))
    policy.reset(task.public_view(), oracle.state())
    generator = CandidateGenerator(model, task, np.random.default_rng(seed_for(seed, "candidates")),
                                   config.get("candidates", {}))
    for rate in rates:
        while oracle.cost_total + 1e-9 < rate * task.cost_full:
            state = oracle.state()
            if not np.any(~state.purchased & (task.unit_costs <= oracle.remaining_budget + 1e-9)):
                break
            _, tables, _ = generator.update(state)
            action = policy.next_action(state, oracle.remaining_budget, tables, "fixed_budget")
            if action.kind != "acquire":
                raise RuntimeError("JAR state trajectory stopped before the requested checkpoint")
            policy.observe(oracle.acquire(np.asarray(action.units, int), "acquisition"))
        yield rate, oracle.state(), oracle.snapshot()


def run_task(spec, output, *, device="cpu", diagnostic=None, resume=False, source=None):
    split = spec.get("split")
    if split not in ("val", "train_nested"):
        raise ValueError("Action-value diagnosis accepts held-out validation/development records only; test is forbidden")
    settings = checked_settings(diagnostic or spec.get("diagnostic", {}))
    if diagnostic is not None and spec.get("diagnostic", settings) != settings:
        raise ValueError("Task and manifest diagnostic settings differ")
    config = copy.deepcopy(spec["config"])
    if config.get("mode") != "fixed_budget" or config.get("initial_fraction", 0.) != 0:
        raise ValueError("Replay requires fixed_budget with no initial purchases")
    if max(settings["state_fractions"]) >= float(config["budget_fraction"]):
        raise ValueError("Every requested state fraction must be below the full acquisition cap")
    physical_split = "val" if split == "val" else "train"
    development = spec.get("provenance", {}).get("development_source", {})
    if development.get("split") != split or spec["sample_id"] not in development.get("ids", []):
        raise ValueError("Sample is outside the declared frozen development source")
    key = (spec["dataset"], spec["data_root"], spec.get("layout", "current"), split)
    if key not in _SOURCES:
        _SOURCES.clear()
        _SOURCE_IDENTITIES.clear()
        _SOURCES[key] = SparseDataset(spec["dataset"], physical_split, spec["data_root"], spec.get("layout", "current"))
        if split == "train_nested":
            _, records = partition_training(_SOURCES[key].records)
            _SOURCES[key].records = records
            _SOURCES[key].by_id = {r["sample_id"]: r for r in records}
        _SOURCE_IDENTITIES[key] = _SOURCES[key].identity(True)
    dataset = _SOURCES[key]
    expected = spec.get("provenance", {}).get("expected_data_identity")
    if not expected or expected.get("hash_scope") != "full" or _SOURCE_IDENTITIES[key]["data_hash"] != expected.get("data_hash"):
        raise ValueError("Full registered dataset identity is missing or differs")
    if (not set(development["ids"]) <= set(dataset.by_id)
            or dataset.record(spec["sample_id"])["split"] != physical_split):
        raise ValueError("Requested source is not in the held-out development partition")
    seed = int(spec.get("master_seed", 0))
    task, reference, provenance = build_task(dataset, spec["sample_id"], spec["thresholds"], config, seed)
    if task.initial_units or task.public_metadata["split"] != physical_split:
        raise ValueError("Invalid validation task state")
    model, asts, hashes = _load_models(spec, task, device)
    asts_metadata = read_json(str(spec["asts_checkpoint"]) + ".collection.json")
    if model.metadata.get("fit_split") != "train" or asts_metadata.get("split") != "train":
        raise ValueError("Frozen checkpoints must have training-only fit provenance")
    for kind, metadata in (("jar", model.metadata), ("asts", asts_metadata)):
        used = checkpoint_training_ids(metadata, kind, task.dataset)
        registered = spec["provenance"].get("checkpoint_training_records", {}).get(kind)
        if registered is None or set(registered) != used:
            raise ValueError(kind + ": actual training records differ from registered provenance")
        if spec["sample_id"] in used:
            raise ValueError(kind + ": development sample overlaps checkpoint training records")
    identity = dict(schema=SCHEMA, spec_hash=digest(spec), settings=settings, task_hash=task.hash,
        reference_hash=array_hash(reference), checkpoint_hashes=hashes,
        source=source or source_identity(), device=device)
    directory = Path(output) / task.dataset / digest([spec["sample_id"], seed, task.hash])[:24]
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "identity.json"
    if path.exists():
        if not resume:
            raise FileExistsError("Existing task; use --resume or a new output directory")
        if read_json(path) != identity:
            raise ValueError("Replay resume identity changed")
    atomic_json(path, identity)
    atomic_json(directory / "task.json", dict(spec=spec, provenance=provenance))
    rows, cache = [], {}
    for selector in settings["state_selectors"]:
        seen_states = {}
        try:
            for fraction, state, receipt in state_snapshots(task, reference, model, asts, config, settings,
                    seed_for(seed, task.task_id, selector, "state"), selector):
                folder = directory / selector / str(fraction)
                folder.mkdir(parents=True, exist_ok=True)
                prefix = dict(state_selector=selector, requested_fraction=fraction,
                    actual_fraction=state.cost_total / task.cost_full, state_hash=state.hash,
                    cost_total=state.cost_total)
                if state.hash in seen_states:
                    prefix["duplicate_of_fraction"] = seen_states[state.hash]
                else:
                    seen_states[state.hash] = fraction
                completed = folder / "result.json"
                if completed.exists() and resume:
                    saved = read_json(completed)
                    if saved["state_hash"] != state.hash or saved["identity_hash"] != digest(identity):
                        raise ValueError("Saved state result differs from the replay identity")
                    for name, checksum in saved["artifact_hashes"].items():
                        if file_hash(folder / name) != checksum:
                            raise ValueError("Saved replay evidence changed")
                    rows.append(saved)
                    continue
                save_checkpoint(folder / "paid_state.npz", receipt)
                if not np.any(~state.purchased & (task.unit_costs <= task.budget_cap - state.cost_total + 1e-9)):
                    field = model.infer(task, state)
                    atomic_json(folder / "terminal.json", dict(reason="no_affordable_action_after_batch_rounding",
                        metrics=evaluate(field.prediction, reference, task, state)))
                    result = dict(prefix, status="terminal_no_action", identity_hash=digest(identity),
                        reason="no_affordable_action_after_batch_rounding",
                        artifact_hashes={name: file_hash(folder / name) for name in ("paid_state.npz", "terminal.json")})
                    atomic_json(completed, result)
                    rows.append(result)
                    continue
                replay_seed = seed_for(seed, task.task_id, state.hash, "action_probe")
                if state.hash not in cache:
                    plan = plan_state(task, state, model, asts, config.get("policy", {}), settings, replay_seed)
                    atomic_json(folder / "plan.json", plan)  # Commit before evaluator reads truth.
                    frozen_plan_hash = digest(plan)
                    evaluated, arrays = evaluate_plan(task, state, model, plan, reference)
                    if digest(plan) != frozen_plan_hash:
                        raise ValueError("Action plan changed during true-return evaluation")
                    cache.clear()  # Bound memory to one state's prediction arrays.
                    cache[state.hash] = (plan, evaluated, arrays)
                else:
                    plan, evaluated, arrays = cache[state.hash]
                    atomic_json(folder / "plan.json", plan)
                np.savez_compressed(folder / "predictions.npz", before=np.asarray(plan["prediction"]), **arrays)
                atomic_json(folder / "evaluation.json", evaluated)
                result = dict(prefix, status="completed", identity_hash=digest(identity),
                    frozen_plan_hash=digest(plan),
                    summary=evaluated["summary"],
                    artifact_hashes={name: file_hash(folder / name) for name in
                        ("paid_state.npz", "plan.json", "predictions.npz", "evaluation.json")})
                atomic_json(completed, result)
                rows.append(result)
        except Exception as exc:
            failure = dict(state_selector=selector, status="failed", error=f"{type(exc).__name__}: {exc}",
                           traceback=traceback.format_exc(), completed_states=sum(r["status"] == "completed" and
                           r["state_selector"] == selector for r in rows))
            atomic_json(directory / selector / "failure.json", failure)
            rows.append(failure)
    result = dict(dataset=task.dataset, sample_id=spec["sample_id"], master_seed=seed,
        independent_unit=provenance["independent_unit"], task_directory=str(directory), rows=rows,
        status="failed" if any(row["status"] == "failed" for row in rows) else "completed")
    atomic_json(directory / "result.json", result)
    return result


def run_manifest(manifest, output, *, device="cpu", resume=False):
    if manifest.get("schema") != SCHEMA or not manifest.get("tasks"):
        raise ValueError(f"Expected nonempty {SCHEMA} manifest")
    settings = checked_settings(manifest.get("diagnostic", {}))
    if any(spec.get("split") not in ("val", "train_nested") for spec in manifest["tasks"]):
        raise ValueError("Held-out development action replay refuses test or unspecified splits")
    _SOURCES.clear()
    _SOURCE_IDENTITIES.clear()
    keys = [(s["dataset"], s["sample_id"], s.get("master_seed", 0)) for s in manifest["tasks"]]
    if len(set(keys)) != len(keys):
        raise ValueError("Duplicate replay tasks would reweight the diagnostic panel")
    if "study" in manifest:
        from .action_value_study import validate_study_manifest
        validate_study_manifest(manifest)
    output = Path(output)
    identity = dict(manifest_hash=digest(manifest), source=source_identity(),
                    environment=runtime_identity(device), device=device)
    path = output / "manifest_identity.json"
    if path.exists():
        if not resume:
            raise FileExistsError("Existing output; use --resume or a new directory")
        if read_json(path) != identity:
            raise ValueError("Replay manifest, code, or runtime identity changed")
    atomic_json(path, identity)
    atomic_json(output / "manifest.json", manifest)
    results = []
    for index, spec in enumerate(manifest["tasks"]):
        print(f"[{index + 1}/{len(keys)}] {spec['dataset']} {spec['sample_id']} seed={spec.get('master_seed', 0)}", flush=True)
        started = time.perf_counter()
        try:
            result = run_task(spec, output, device=device, diagnostic=settings, resume=resume, source=identity["source"])
        except Exception as exc:
            result = dict(dataset=spec.get("dataset"), sample_id=spec.get("sample_id"),
                master_seed=spec.get("master_seed", 0), status="failed", rows=[],
                error=f"{type(exc).__name__}: {exc}", traceback=traceback.format_exc())
        result["elapsed_seconds"] = time.perf_counter() - started
        results.append(result)
        atomic_json(output / "results.json", dict(schema=SCHEMA, results=results,
            manifest_hash=digest(manifest), study=manifest.get("study"), study_hash=manifest.get("study_hash"),
            completed=sum(r["status"] == "completed" for r in results),
            failed=sum(r["status"] == "failed" for r in results),
            interpretation="development diagnostics, not independent test performance or cost savings"))
        print(f"  {result['status']} ({result['elapsed_seconds']:.1f}s)", flush=True)
    fields = ["dataset", "sample_id", "master_seed", "independent_unit", "state_selector", "status",
        "requested_fraction", "actual_fraction", "state_hash", "cost_total", "pool_size", "shortlist_size",
        "shortlist_best_hit", "screening_regret", "scoring_regret", "total_regret", "horizon_rank_correlation",
        "one_step_rank_correlation", "effect_sign_agreement", "effect_mae", "effect_rho_rank_correlation",
        "risk_bias_mean", "risk_mae_mean", "risk_underestimate_fraction",
        "predicted_one_step_gain_rank_correlation", "false_optimism_fraction", "false_optimism_count",
        "optimistic_action_count", "full_minus_myopic_horizon_rho", "full_minus_myopic_horizon_nmae",
        "full_vs_myopic_choice_diff", "full_myopic_horizon_outcome", "comparison_horizon_cost",
        "comparison_horizon_steps", "multi_step_comparison_eligible", "duplicate_of_fraction", "error"]
    with (output / "records.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for result in results:
            for row in result["rows"] or [dict(status="failed", error=result.get("error"))]:
                flat = dict(result, **row)
                flat.update(row.get("summary", {}))
                writer.writerow({field: flat.get(field) for field in fields})
    from .action_value_report import write_report
    write_report(results, output, study=manifest.get("study"))
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args(argv)
    results = run_manifest(read_json(args.manifest), args.output, device=args.device, resume=args.resume)
    return int(any(row["status"] != "completed" for row in results))


if __name__ == "__main__":
    raise SystemExit(main())
