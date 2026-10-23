"""Matched-paid-state, equal-cost root-action probes with real-return replay.

All plans are sealed before any hidden evaluator response is read. Probe output
never controls an online trajectory. Random batches estimate a finite random
reference, not an optimal-action oracle or a population expectation.
"""
from __future__ import annotations

import copy
from pathlib import Path
from types import SimpleNamespace
import traceback

import numpy as np

from .contracts import ObservedState, QualityContract, QualityGroup
from .data import build_task
from .quality import deliver, evaluate
from .utils import array_hash, atomic_json, digest, file_hash, read_json, seed_for

SCHEMA = "selection-value-probes-v1"


def checked_probe_settings(settings, trajectory_settings):
    result = dict(enabled=False, source_budget_fraction=.4, state_selectors=["random", "jar_full"],
                  state_fractions=[0., .2], random_probes=4)
    if set(settings) - set(result):
        raise ValueError("Unknown matched-state probe setting")
    result.update(copy.deepcopy(settings))
    if type(result["enabled"]) is not bool:
        raise ValueError("Probe enabled must be a boolean")
    if not result["enabled"]:
        return result
    budget, fractions, selectors = result["source_budget_fraction"], result["state_fractions"], result["state_selectors"]
    if budget not in trajectory_settings["budget_fractions"]:
        raise ValueError("Probe source budget must have a registered trajectory")
    if (not selectors or len(set(selectors)) != len(selectors)
            or set(selectors) - set(trajectory_settings["arms"])):
        raise ValueError("Probe state selectors must be unique registered trajectory arms")
    if (not fractions or len(set(fractions)) != len(fractions)
            or any(not np.isfinite(f) or not 0 <= f < budget for f in fractions)):
        raise ValueError("Probe state fractions must be unique and below their source cap")
    if type(result["random_probes"]) is not int or not 1 <= result["random_probes"] <= 32:
        raise ValueError("Probe random_probes must be in [1,32]")
    result["state_fractions"] = sorted(fractions)
    return result


def choose_prefix(costs, full_cost, target_fraction):
    """Last real prefix at or below target cost; never fabricate an intermediate mask."""
    eligible = np.flatnonzero(np.asarray(costs) / full_cost <= target_fraction + 1e-10)
    if not len(eligible):
        raise ValueError("Initial observations exceed the requested probe fraction")
    return int(eligible[-1])


def plan_actions(task, state, model, config, arms, random_probes, seed):
    """This paid-only planning function has no hidden-reference argument."""
    from .selection_value_diagnostics import _select_paid_only, arm_config
    from methods.joint_acquisition.policy import JointPolicy
    actions = []
    remaining = task.budget_cap - state.cost_total
    available = np.flatnonzero(~state.purchased & (task.unit_costs <= remaining + 1e-9))
    if not len(available):
        raise ValueError("No affordable root action at the matched state")
    if not np.all(task.unit_costs == task.unit_costs[0]):
        raise ValueError("Matched probes require equal-price units")
    policy_config = config.get("policy", {})
    batch_size = max(int(policy_config.get("batch_size", 1)),
                     int(np.ceil(float(policy_config.get("batch_fraction", 0.)) * task.n_units)))
    expected_count = min(batch_size, len(available), int(np.floor((remaining + 1e-9) / task.unit_costs[0])))
    labels = [(arm, arm) for arm in arms if arm != "random"] + [(f"random_{i}", "random") for i in range(random_probes)]
    for label, arm in labels:
        try:
            method, pconfig, metadata = arm_config(arm, policy_config)
            policy = None
            if arm != "random":
                policy = JointPolicy(model, method, pconfig,
                    np.random.default_rng(seed_for(seed, "matched_policy")))
                policy.reset(task.public_view(), state)
            units, decision = _select_paid_only(task, state, model, policy,
                np.random.default_rng(seed_for(seed, "matched_random", label)),
                np.random.default_rng(seed_for(seed, "matched_worlds")), config)
            if (len(units) != expected_count or len(set(units)) != expected_count
                    or not set(units) <= set(available)):
                raise ValueError("Matched root actions must buy equal numbers of fresh affordable units")
            actions.append(dict(selector=label, arm=arm, status="planned", units=units,
                action_id=digest(sorted(units))[:20], cost=float(task.unit_costs[units].sum()),
                policy_metadata=decision, **metadata))
        except Exception as exc:
            actions.append(dict(selector=label, arm=arm, status="failed",
                error=f"{type(exc).__name__}: {exc}", traceback=traceback.format_exc()))
    return dict(state_hash=state.hash, mask_hash=array_hash(state.purchased),
        observed_values_hash=array_hash(state.values), cost_before=state.cost_total,
        expected_batch_count=expected_count, expected_batch_cost=float(expected_count * task.unit_costs[0]),
        candidate_seed=seed_for(seed, "matched_worlds"), policy_seed=seed_for(seed, "matched_policy"),
        actions=actions, selection_boundary="paid_state_only; all choices sealed before reference replay")


def evaluate_actions(task, state, reference, model, plan):
    """Evaluator-only real-return replay after the complete action plan is sealed."""
    from .selection_value_diagnostics import error_decomposition
    from methods.joint_acquisition.model import reveal_batch
    if state.hash != plan["state_hash"]:
        raise ValueError("Frozen probe state changed after planning")
    before_prediction = deliver(model.infer(task, state).prediction, state, task)
    before = evaluate(before_prediction, reference, task, state)
    actions, predictions, purchased = [], [], []
    cache = {}
    for action in plan["actions"]:
        if action["status"] == "failed":
            actions.append(copy.deepcopy(action))
            continue
        try:
            action_id = action["action_id"]
            if action_id not in cache:
                # Only the purchased batch payload is copied into this state.
                child = reveal_batch(task, state, action["units"], reference)
                prediction = deliver(model.infer(task, child).prediction, child, task)
                metrics = evaluate(prediction, reference, task, child)
                parts = error_decomposition(task, reference, before_prediction, prediction, state.mask, child.mask)
                cache[action_id] = child, prediction, metrics, parts
            child, prediction, metrics, parts = cache[action_id]
            row = dict(action, status="completed", metrics=metrics, **parts,
                rho_improvement=before["rho"] - metrics["rho"],
                max_group_loss=max(metrics["group_losses"].values()),
                prediction_hash=array_hash(prediction), mask_hash=array_hash(child.purchased),
                evidence_index=len(predictions), evaluation="offline_real_return_only")
            predictions.append(prediction.copy())
            purchased.append(child.purchased.copy())
            actions.append(row)
        except Exception as exc:
            actions.append(dict(action, status="failed", error=f"{type(exc).__name__}: {exc}",
                traceback=traceback.format_exc()))
    return dict(before=before, actions=actions), dict(before_prediction=before_prediction,
        predictions=np.asarray(predictions).reshape(-1, task.n_entries),
        purchased=np.asarray(purchased, bool).reshape(-1, task.n_units))


def _save_state(directory, task, state, reference, model, config, arms, settings, seed, identity, memberships, resume):
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "result.json"
    if path.exists():
        if not resume:
            raise FileExistsError("Existing probe; use --resume")
        old = read_json(path)
        if old["identity"] != identity or old["memberships"] != memberships:
            raise ValueError("Matched-state probe identity or membership changed")
        if old["status"] == "completed":
            verify_probe(directory)
            return old
    attempt = directory / f"attempt-{len(list(directory.glob('attempt-*'))) + 1:04d}"
    attempt.mkdir()
    plan = plan_actions(task, state, model, config, arms, settings["random_probes"], seed)
    atomic_json(attempt / "plan.json", plan)  # Durable boundary BEFORE evaluator truth access.
    plan_hash = file_hash(attempt / "plan.json")
    evaluated, evidence = evaluate_actions(task, state, reference, model, plan)
    membership = np.zeros((len(task.quality_contract.groups), task.n_entries), bool)
    for i, group in enumerate(task.quality_contract.groups):
        membership[i, group.entries] = True
    evidence_path = attempt / "evidence.npz"
    np.savez_compressed(evidence_path, **evidence, state_values=state.values, state_purchased=state.purchased,
        reference=reference, scales=task.scales, unit_costs=task.unit_costs, unit_of_entry=task.unit_of_entry,
        columns=task.columns, group_membership=membership,
        group_epsilons=[g.epsilon for g in task.quality_contract.groups])
    result = dict(schema=SCHEMA, identity=identity, state_id=directory.name, memberships=memberships,
        state_hash=state.hash, cost_before=state.cost_total,
        actual_fraction=state.cost_total / task.cost_full, state_directory=str(directory.resolve()),
        status="completed" if all(a["status"] == "completed" for a in evaluated["actions"]) else "failed",
        before=evaluated["before"], actions=evaluated["actions"],
        group_names=[g.name for g in task.quality_contract.groups], loss=task.quality_contract.loss,
        tolerance=task.quality_contract.tolerance, bounds=task.bounds,
        budget_cap=task.budget_cap, initial_state_version=state.version,
        plan_file=str((attempt / "plan.json").relative_to(directory)), plan_hash=plan_hash,
        evidence_file=str(evidence_path.relative_to(directory)), evidence_hash=file_hash(evidence_path))
    result["interpretation"] = "Fresh paired root choices at a frozen paid state; one real batch, not historical-root replay or long-horizon value"
    atomic_json(path, result)
    verify_probe(directory)
    return result


def verify_probe(directory):
    """Recompute real-return changes and ensure actions were frozen and equally priced."""
    from .selection_value_diagnostics import error_decomposition
    directory = Path(directory)
    result = read_json(directory / "result.json")
    evidence_path, plan_path = directory / result["evidence_file"], directory / result["plan_file"]
    if file_hash(evidence_path) != result["evidence_hash"] or file_hash(plan_path) != result["plan_hash"]:
        raise ValueError("Matched-state evidence or sealed plan hash mismatch")
    plan = read_json(plan_path)
    with np.load(evidence_path, allow_pickle=False) as evidence:
        reference = evidence["reference"]
        contract = QualityContract(tuple(QualityGroup(name, np.flatnonzero(ids), epsilon)
            for name, ids, epsilon in zip(result["group_names"], evidence["group_membership"], evidence["group_epsilons"])),
            loss=result["loss"], tolerance=result["tolerance"])
        task = SimpleNamespace(n_entries=len(reference), scales=evidence["scales"],
            columns=evidence["columns"], quality_contract=contract, bounds=result["bounds"])
        state = ObservedState(evidence["state_values"], evidence["state_purchased"], result["cost_before"],
            result["initial_state_version"])
        if (state.hash != result["state_hash"] or state.hash != plan["state_hash"]
                or array_hash(state.purchased) != plan["mask_hash"]
                or array_hash(state.values) != plan["observed_values_hash"]):
            raise ValueError("Matched state identity mismatch")
        if not np.array_equal(state.mask, state.purchased[evidence["unit_of_entry"]]):
            raise ValueError("Initial paid-state payload mismatch")
        if not np.array_equal(state.values[state.mask], reference[state.mask]):
            raise ValueError("Paid-state values differ from purchased reference values")
        if not np.isclose(state.cost_total, state.purchased @ evidence["unit_costs"], atol=1e-8):
            raise ValueError("Initial paid-state cost mismatch")
        before_p = evidence["before_prediction"]
        if not np.array_equal(before_p[state.mask], reference[state.mask]):
            raise ValueError("Initial paid writeback mismatch")
        before = evaluate(before_p, reference, task, state)
        if before != result["before"]:
            raise ValueError("Matched-state initial metrics mismatch")
        if len(result["actions"]) != len(plan["actions"]):
            raise ValueError("Actions dropped after planning")
        indices = []
        for action, planned in zip(result["actions"], plan["actions"]):
            if action["selector"] != planned["selector"]:
                raise ValueError("Action order changed after planning")
            if action["status"] != "completed":
                continue
            if any(action[k] != planned[k] for k in ("units", "action_id", "cost", "policy_metadata")):
                raise ValueError("Action changed after real returns were revealed")
            units = action["units"]
            if (len(set(units)) != plan["expected_batch_count"] or state.purchased[units].any()
                    or not np.isclose(action["cost"], plan["expected_batch_cost"], atol=1e-8)
                    or not np.isclose(action["cost"], evidence["unit_costs"][units].sum(), atol=1e-8)):
                raise ValueError("Unmatched root purchase size or cost")
            index = action["evidence_index"]
            indices.append(index)
            bought = state.purchased.copy()
            bought[units] = True
            if not np.array_equal(bought, evidence["purchased"][index]):
                raise ValueError("Returned purchase differs from frozen root batch")
            mask = bought[evidence["unit_of_entry"]]
            child = ObservedState(np.where(mask, reference, np.nan), bought,
                state.cost_total + action["cost"], state.version + 1)
            prediction = evidence["predictions"][index]
            if child.cost_total > result["budget_cap"] + 1e-8:
                raise ValueError("Probe exceeded source trajectory cap")
            if not np.array_equal(prediction[mask], reference[mask]):
                raise ValueError("Probe paid writeback mismatch")
            metrics = evaluate(prediction, reference, task, child)
            if metrics != action["metrics"]:
                raise ValueError("Probe metrics mismatch")
            parts = error_decomposition(task, reference, before_p, prediction, state.mask, child.mask)
            if any(not np.isclose(action[k], v, atol=1e-10, rtol=1e-9) for k, v in parts.items()):
                raise ValueError("Probe error decomposition mismatch")
            if (not np.isclose(action["rho_improvement"], before["rho"] - metrics["rho"], atol=1e-10, rtol=1e-9)
                    or action["prediction_hash"] != array_hash(prediction)
                    or action["mask_hash"] != array_hash(bought)):
                raise ValueError("Probe improvement or prediction hash mismatch")
        if sorted(indices) != list(range(len(evidence["predictions"]))):
            raise ValueError("Probe evidence predictions omitted or reused")
    return dict(status="verified", actions=len(indices), failed_actions=len(result["actions"]) - len(indices))


def run_probes_for_task(spec, trajectory_result, output, settings, trajectory_settings, *, device="cpu", source=None, resume=False):
    from .selection_value_diagnostics import _SOURCES, _load_model, verify_trajectory
    settings = checked_probe_settings(settings, trajectory_settings)
    if not settings["enabled"]:
        return None
    budget = settings["source_budget_fraction"]
    seed = int(spec.get("master_seed", 0))
    task_id = digest([spec["sample_id"], seed])[:24]
    root = Path(output) / "matched_state_probes" / spec["dataset"] / task_id
    config = copy.deepcopy(spec["config"])
    config.update(mode="fixed_budget", budget_fraction=budget, verifier={"enabled": False})
    split = spec.get("split", config.get("split"))
    key = str(spec["data_root"]), spec["dataset"], split, spec.get("layout", "current")
    if key not in _SOURCES:
        raise ValueError("Probes must run immediately after their registered trajectory task")
    task, reference, provenance = build_task(_SOURCES[key], spec["sample_id"], spec["thresholds"], config, seed)
    model, hashes = _load_model(spec, task, device)
    state_map, missing = {}, []
    for selector in settings["state_selectors"]:
        matches = [r for r in trajectory_result["rows"] if r["selector"] == selector and r["budget_fraction"] == budget]
        if len(matches) != 1 or matches[0]["status"] != "completed":
            missing.append(dict(selector=selector, status="failed", error="Registered source trajectory unavailable"))
            continue
        directory = Path(output) / spec["dataset"] / task_id / ("budget-" + format(budget, ".8g")) / selector
        verify_trajectory(directory)
        saved = read_json(directory / "metrics.json")
        if saved["identity"]["task_hash"] != task.hash:
            raise ValueError("Source trajectory task differs from matched-state replay")
        with np.load(directory / saved["evidence_file"], allow_pickle=False) as evidence:
            for fraction in settings["state_fractions"]:
                prefix = choose_prefix(evidence["costs"], task.cost_full, fraction)
                state = ObservedState(np.where(evidence["masks"][prefix], evidence["predictions"][prefix], np.nan),
                    evidence["purchased"][prefix], float(evidence["costs"][prefix]), prefix)
                membership = dict(selector=selector, requested_fraction=fraction,
                    actual_fraction=state.cost_total / task.cost_full, step=prefix)
                # The physical paid state, independent of selector or state-token history.
                state_id = digest([array_hash(state.values), array_hash(state.purchased), state.cost_total])[:24]
                if state_id not in state_map:
                    state_map[state_id] = dict(state=state, memberships=[])
                state_map[state_id]["memberships"].append(membership)
    states = []
    for state_id, item in state_map.items():
        identity = dict(schema=SCHEMA, spec_hash=digest(spec), task_hash=task.hash, **hashes,
            settings=settings, arms=trajectory_settings["arms"], source=source, device=device,
            state_id=state_id, reference_hash=array_hash(reference))
        try:
            row = _save_state(root / state_id, task, item["state"], reference, model, config,
                trajectory_settings["arms"], settings, seed_for(seed, spec["sample_id"], state_id), identity,
                item["memberships"], resume)
        except Exception as exc:
            row = dict(state_id=state_id, memberships=item["memberships"], status="failed",
                error=f"{type(exc).__name__}: {exc}", traceback=traceback.format_exc())
            atomic_json(root / state_id / "failure.json", row)
        states.append(row)
    result = dict(schema=SCHEMA, dataset=spec["dataset"], sample_id=spec["sample_id"], master_seed=seed,
        independent_unit=provenance["independent_unit"], states=states, missing_sources=missing,
        prefix_rule="last achieved prefix at or below requested paid fraction; identical paid states deduplicated",
        status="completed" if states and not missing and all(s["status"] == "completed" for s in states) else "failed")
    atomic_json(root / "result.json", result)
    return result


def verify_probes(output):
    """Portable archive verification; output is the enclosing trajectory directory."""
    output = Path(output)
    saved = read_json(output / "matched_state_probes/results.json")
    if saved.get("schema") != SCHEMA:
        raise ValueError("Wrong matched-state probe schema")
    manifest = read_json(output / "manifest.json")
    from .selection_value_diagnostics import checked_settings
    trajectory = checked_settings(manifest.get("selection_value", {}))
    settings = checked_probe_settings(manifest.get("matched_state_probes", {}), trajectory)
    if not settings["enabled"]:
        raise ValueError("Probe output was not registered")
    expected_tasks = {(task["dataset"], task["sample_id"], task.get("master_seed", 0)) for task in manifest["tasks"]}
    observed_tasks = [(task["dataset"], task["sample_id"], task["master_seed"]) for task in saved["results"]]
    if len(observed_tasks) != len(set(observed_tasks)) or set(observed_tasks) != expected_tasks:
        raise ValueError("Probe output omitted or duplicated registered tasks")
    expected_actions = {arm for arm in trajectory["arms"] if arm != "random"} | {
        f"random_{i}" for i in range(settings["random_probes"])}
    counts = dict(verified_states=0, verified_actions=0, failed_actions=0, failed_states=0, missing_sources=0)
    for result in saved["results"]:
        counts["missing_sources"] += len(result.get("missing_sources", []))
        root = output / "matched_state_probes" / result["dataset"] / digest([result["sample_id"], result["master_seed"]])[:24]
        if not result.get("states"):
            counts["failed_states"] += 1
        memberships = [ (member["selector"], member["requested_fraction"])
            for state in result.get("states", []) for member in state["memberships"]]
        missing_selectors = [source["selector"] for source in result.get("missing_sources", [])]
        expected_memberships = {(selector, fraction) for selector in settings["state_selectors"]
            if selector not in missing_selectors for fraction in settings["state_fractions"]}
        if result.get("states") and (len(memberships) != len(set(memberships)) or set(memberships) != expected_memberships):
            raise ValueError("Probe source-state memberships omitted or duplicated")
        for state in result.get("states", []):
            if "actions" not in state:
                counts["failed_states"] += 1
                continue
            checked = verify_probe(root / state["state_id"])
            actions = [action["selector"] for action in state["actions"]]
            if len(actions) != len(set(actions)) or set(actions) != expected_actions:
                raise ValueError("Registered probe actions omitted or duplicated")
            if read_json(root / state["state_id"] / "result.json") != state:
                raise ValueError("Probe summary differs from verified state artifact")
            counts["verified_states"] += 1
            counts["verified_actions"] += checked["actions"]
            counts["failed_actions"] += checked["failed_actions"]
    report = dict(schema=SCHEMA, status="verified" if not any(counts[k] for k in
        ("failed_actions", "failed_states", "missing_sources")) else "verified_with_failures", **counts)
    atomic_json(output / "matched_state_probes/verification.json", report)
    return report
