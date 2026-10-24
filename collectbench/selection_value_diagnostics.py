"""Paired frozen-decoder acquisition trajectories, with complete offline evidence.

No evaluator truth is passed to selection. Every arm receives the same public
task, initial purchases, decoder and budget. Fresh conditioned predictive worlds
are used at each step; candidate-compatibility rejection and quality stopping
are disabled for this fixed-budget diagnostic. This is not a new leaderboard.
"""
from __future__ import annotations

import argparse
import copy
import csv
from pathlib import Path
import platform
import sys
import time
import traceback

import numpy as np

from .contracts import ObservedState
from .data import SparseDataset, build_task
from .development import checkpoint_training_ids, partition_training
from .oracle import ObservationOracle
from .quality import deliver, evaluate
from .utils import array_hash, atomic_json, digest, file_hash, read_json, seed_for, source_identity

SCHEMA = "selection-value-diagnostics-v1"
ARMS = ("random", "jar_full", "jar_myopic", "jar_global", "jar_global_myopic",
        "jar_variance", "jar_no_impact", "world_error_rho", "world_error_global")
EXPERIMENTAL_ARMS = ("jar_full_complementary", "asts_jar", "asts_jar_planned", "asts_jar_feedback",
                     "asts_jar_feedback_planned", "asts_jar_feedback_complementary")
KNOWN_ARMS = ARMS + EXPERIMENTAL_ARMS
CANDIDATE_PROTOCOL = "fresh_conditioned_worlds_no_rejection_gate"
_MODELS, _SOURCES, _DATA_IDENTITIES = {}, {}, {}


def runtime_identity(device):
    import torch
    target = torch.device(device)
    if target.type not in ("cpu", "cuda"):
        raise ValueError("Choose cpu or cuda explicitly")
    result = dict(python=sys.version, platform=platform.platform(), numpy=np.__version__,
        torch=str(torch.__version__), torch_cuda=torch.version.cuda, device=device,
        thread_settings_source="frozen JAR checkpoint training_config.torch_threads")
    if target.type == "cuda":
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA requested but unavailable; choose --device cpu explicitly")
        result.update(gpu_name=torch.cuda.get_device_name(target),
                      gpu_capability=list(torch.cuda.get_device_capability(target)))
    return result


def checked_settings(settings):
    result = copy.deepcopy(settings)
    if set(result) - {"arms", "budget_fractions"}:
        raise ValueError("Unknown selection-value setting")
    result.setdefault("arms", list(ARMS))
    result.setdefault("budget_fractions", [.1, .2, .4])
    arms, budgets = result["arms"], result["budget_fractions"]
    if not arms or len(set(arms)) != len(arms) or set(arms) - set(KNOWN_ARMS) or "random" not in arms:
        raise ValueError("Use unique known arms including random")
    if (not budgets or len(set(budgets)) != len(budgets)
            or any(not np.isfinite(b) or not 0 < b <= 1 for b in budgets)):
        raise ValueError("Use unique budget fractions in (0,1]")
    result["budget_fractions"] = sorted(map(float, budgets))
    return result


def arm_config(arm, policy_config):
    """Explicit factorial interventions; legacy JAR defaults remain untouched."""
    if arm not in KNOWN_ARMS:
        raise ValueError("Unknown selection arm: " + arm)
    config = copy.deepcopy(policy_config)
    if set(config) & {"planning_objective", "root_risk_mode", "batch_construction"}:
        raise ValueError("Specify objective/risk mode/batch construction through registered arms, not shared config")
    method = {"jar_full": "joint_acquisition", "jar_global_myopic": "jar_myopic",
              "world_error_rho": "jar_myopic", "world_error_global": "jar_myopic",
              "jar_full_complementary": "joint_acquisition"}.get(arm, arm)
    objective = "global_ratio" if arm == "jar_global" else "global_nmae" if arm in ("jar_global_myopic", "world_error_global") else "worst_group"
    risk_mode = "sampled_world" if arm.startswith("world_error_") else "learned_sigma"
    if arm in ("jar_global_myopic", "world_error_rho", "world_error_global"):
        config.update(planning_objective=objective, root_risk_mode=risk_mode)
    metadata = dict(objective=None if arm in ("random", "jar_variance") else objective,
        root_risk_mode=None if arm in ("random", "jar_variance") else risk_mode,
        selection_rule="uniform" if arm == "random" else "variance" if arm == "jar_variance" else "planned")
    if arm == "jar_full_complementary":
        config["batch_construction"] = "conditional_covariance"
        metadata["batch_construction"] = "conditional_covariance"
    if arm.startswith("asts_jar"):
        method = arm
        direct = arm in ("asts_jar", "asts_jar_feedback")
        metadata.update(selection_rule="fitted_residual_ranking" if direct else "asts_proposals_jar_planning",
                        objective=None if direct else objective, root_risk_mode=None if direct else risk_mode,
                        layout_feedback="frozen_JAR_train_residual" if arm.startswith("asts_jar_feedback") else "original_INLA_train_residual")
    return method, config, metadata


def make_policy(task, state, model, arm, config, rng, asts=None):
    """Shared paid-state selector factory for trajectories and sealed probes."""
    method, policy_config, _ = arm_config(arm, config.get("policy", {}))
    if arm == "random":
        return None
    if arm.startswith("asts_jar"):
        from .asts_jar import ASTSRankingPolicy, ASTSProposalPolicy
        if asts is None:
            raise ValueError("Registered frozen ASTS checkpoint required for ASTS arms")
        layout = asts["jar_layout" if arm.startswith("asts_jar_feedback") else "asts"]
        policy = (ASTSRankingPolicy(layout, policy_config) if arm in ("asts_jar", "asts_jar_feedback") else
                  ASTSProposalPolicy(model, layout, policy_config, rng,
                      complementary=arm == "asts_jar_feedback_complementary"))
    else:
        from methods.joint_acquisition.policy import JointPolicy
        policy = JointPolicy(model, method, policy_config, rng)
    policy.reset(task.public_view(), state)
    return policy


def error_decomposition(task, reference, before, after, previous_mask, current_mask):
    """Positive means improvement; both terms use the SAME fixed denominator.

    L_before - L_after = removed error on new purchases + signed error change
    on still-unpurchased entries. Repeated paid entries contribute zero.
    """
    previous_mask, current_mask = np.asarray(previous_mask, bool), np.asarray(current_mask, bool)
    if np.any(previous_mask & ~current_mask):
        raise ValueError("Paid mask cannot shrink")
    old = np.abs(before - reference) / task.scales
    new = np.abs(after - reference) / task.scales
    purchased = current_mask & ~previous_mask
    direct = float(old[purchased].sum() / task.n_entries)
    remaining = float((old[~current_mask] - new[~current_mask]).sum() / task.n_entries)
    delta = float(old.mean() - new.mean())
    if not np.isclose(delta, direct + remaining, atol=1e-10, rtol=1e-9):
        raise ValueError("Paid writeback or fixed-denominator decomposition failed")
    return dict(direct_removal=direct, remaining_change=remaining, nmae_improvement=delta,
                newly_observed_entries=int(purchased.sum()))


def coverage(task, state):
    column_rates = [float(state.mask[task.columns == c].mean()) for c in np.unique(task.columns)]
    coords = task.coordinates
    scaled = (coords - coords.min(axis=0)) / np.maximum(np.ptp(coords, axis=0), 1e-12)
    bins = np.minimum((scaled * 4).astype(int), 3)
    bin_id = bins[:, 0] * 4 + bins[:, 1]
    counts = np.bincount(bin_id[state.purchased], minlength=16)
    shares = counts / counts.sum() if counts.sum() else counts.astype(float)
    return dict(purchased_entry_fraction=float(state.mask.mean()),
        unit_purchased_fraction=float(state.purchased.mean()),
        group_observed_fractions={g.name: float(state.mask[g.entries].mean()) for g in task.quality_contract.groups},
        column_coverage_range=float(max(column_rates) - min(column_rates)),
        spatial_bin_hhi=float(np.square(shares).sum()),
        spatial_bin_hhi_definition="sum of squared purchased-unit shares in 4x4 normalized coordinate bins; zero if empty")


def _load_model(spec, task, device):
    checkpoint = spec["jar_checkpoint"]
    actual = file_hash(checkpoint)
    if not spec.get("jar_checkpoint_hash") or actual != spec["jar_checkpoint_hash"]:
        raise ValueError("Missing or mismatched registered JAR checkpoint hash")
    metadata_hash = file_hash(str(checkpoint) + ".json")
    if spec.get("jar_metadata_hash"):
        current_metadata = read_json(str(checkpoint) + ".json")
        if digest({k: v for k, v in current_metadata.items() if k != "checkpoint_hash"}) != spec["jar_metadata_hash"]:
            raise ValueError("Checkpoint metadata differs from frozen protocol")
    key = actual, metadata_hash, device
    if key not in _MODELS:
        from methods.models import load_model
        _MODELS.clear()
        _MODELS[key] = load_model(checkpoint, device=device)
    model = _MODELS[key]
    if (model.metadata.get("format_version") != "jar-v1"
            or model.metadata["dataset"] != task.dataset
            or model.metadata["normalization_hash"] != task.public_metadata["normalization_hash"]):
        raise ValueError("Frozen JAR checkpoint dataset, format or normalization mismatch")
    if model.metadata.get("fit_split") != "train":
        raise ValueError("Frozen checkpoint must have training-only fit provenance")
    training_ids = checkpoint_training_ids(model.metadata, "jar", task.dataset)
    registered = spec.get("provenance", {}).get("checkpoint_training_records", {}).get("jar")
    if registered is not None and set(registered) != training_ids:
        raise ValueError("JAR training records differ from registered provenance")
    if spec["sample_id"] in training_ids:
        raise ValueError("Development record overlaps checkpoint training records")
    return model, dict(checkpoint_hash=actual, checkpoint_metadata_hash=metadata_hash)


def _select_paid_only(task, state, model, policy, random_rng, candidate_rng, config):
    """The decision boundary deliberately has no reference or evaluator argument."""
    remaining = max(0., task.budget_cap - state.cost_total)
    if policy is None:
        available = np.flatnonzero(~state.purchased & (task.unit_costs <= remaining + 1e-9))
        fraction = float(config.get("policy", {}).get("batch_fraction", 0.))
        count = max(int(config.get("policy", {}).get("batch_size", 1)), int(np.ceil(fraction * task.n_units)))
        if count < 1 or not 0 <= fraction <= 1:
            raise ValueError("Invalid batch size/fraction")
        units = []
        for unit in random_rng.permutation(available):
            if task.unit_costs[unit] <= remaining + 1e-9:
                units.append(int(unit))
                remaining -= task.unit_costs[unit]
                if len(units) == count:
                    break
        return units, dict(selection_rule="uniform")
    field = model.infer(task, state)
    count = int(config.get("candidates", {}).get("count", 32))
    if count < 1:
        raise ValueError("Positive candidate count required")
    tables = model.sample(task, state, field, count, candidate_rng)
    action = policy.next_action(state, remaining, tables, "fixed_budget")
    if action.kind != "acquire":
        raise ValueError("Fixed-budget policy stopped while purchases remain affordable")
    return list(action.units), copy.deepcopy(policy.metadata)


def run_trajectory(task, reference, model, arm, config, seed, directory, identity, *, resume=False, asts=None):
    """Save every completed prefix, and replay completed runs only after verification."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    complete_path = directory / "metrics.json"
    if complete_path.exists():
        if not resume:
            raise FileExistsError("Existing trajectory; use --resume")
        old = read_json(complete_path)
        if old["identity"] != identity:
            raise ValueError("Resume refused: trajectory identity changed")
        verify_trajectory(directory)
        return old["final"]
    existing = directory / "identity.json"
    if existing.exists() and read_json(existing) != identity:
        raise ValueError("Resume refused: failed-attempt identity changed")
    if existing.exists() and not resume:
        raise FileExistsError("Existing attempt; use --resume")
    atomic_json(existing, identity)
    # Failed attempts are retained; retry the whole deterministic trajectory.
    attempt = directory / f"attempt-{len(list(directory.glob('attempt-*'))) + 1:04d}"
    attempt.mkdir()
    method, policy_config, arm_metadata = arm_config(arm, config.get("policy", {}))
    oracle = ObservationOracle(task, reference)
    if task.initial_units:
        oracle.acquire(np.asarray(task.initial_units, int), "initial")
    policy = make_policy(task, oracle.state(), model, arm, config,
        np.random.default_rng(seed_for(seed, task.task_id, "selection_value_policy")), asts)
    random_rng = np.random.default_rng(seed_for(seed, task.task_id, "selection_value_random"))
    candidate_rng = np.random.default_rng(seed_for(seed, task.task_id, "selection_value_worlds"))
    steps, predictions, masks, bought, costs = [], [], [], [], []
    started = time.perf_counter()
    timeout = float(config.get("execution", {}).get("task_seconds", 3600.))

    def record(decision=None):
        state = oracle.state()
        prediction = deliver(model.infer(task, state).prediction, state, task)
        metrics = evaluate(prediction, reference, task, state)
        parts = error_decomposition(task, reference, predictions[-1], prediction, masks[-1], state.mask) if steps else dict(
            direct_removal=0., remaining_change=0., nmae_improvement=0., newly_observed_entries=0)
        row = dict(step=len(steps), cost_total=state.cost_total, metrics=metrics, **parts,
            mask_hash=array_hash(state.purchased), prediction_hash=array_hash(prediction), **coverage(task, state))
        if decision is not None:
            row["decision"] = decision
        steps.append(row)
        predictions.append(prediction.copy())
        masks.append(state.mask.copy())
        bought.append(state.purchased.copy())
        costs.append(state.cost_total)
        # Small JSON prefix survives a failed planner/decoder call.
        atomic_json(attempt / "prefix.json", dict(identity=identity, steps=steps, payments=oracle.ledger))

    try:
        record()
        while np.any(~oracle.state().purchased & (task.unit_costs <= oracle.remaining_budget + 1e-9)):
            if time.perf_counter() - started > timeout:
                raise TimeoutError("Trajectory exceeded registered task_seconds")
            state = oracle.state()
            units, decision = _select_paid_only(task, state, model, policy, random_rng, candidate_rng, config)
            if not units or len(set(units)) != len(units) or np.any(state.purchased[units]):
                raise ValueError("Selector returned empty, duplicate or previously purchased units")
            receipt = oracle.acquire(np.asarray(units, int), "acquisition")
            record(dict(units=units, receipt=receipt, policy=decision))
        final_metrics = steps[-1]["metrics"]
        if arm in ("asts_jar", "asts_jar_feedback") and array_hash(oracle.state().purchased) != policy.metadata["expected_final_mask_hash"]:
            raise ValueError("ASTS final mask differs from its registered native completion")
        final = dict(selector=arm, status="completed", cost_total=costs[-1],
            budget_cap=task.budget_cap, cost_full=task.cost_full,
            budget_fraction=float(identity.get("budget_fraction", task.budget_cap / task.cost_full)),
            checkpoint_hash=identity["checkpoint_hash"], task_hash=task.hash,
            initial_mask_hash=steps[0]["mask_hash"], initial_prediction_hash=steps[0]["prediction_hash"],
            initial_nmae=steps[0]["metrics"]["fixed_nmae"], **final_metrics, **coverage(task, oracle.state()),
            max_group_loss=max(final_metrics["group_losses"].values()),
            mask_hash=steps[-1]["mask_hash"], prediction_hash=steps[-1]["prediction_hash"],
            cumulative_direct_removal=sum(s["direct_removal"] for s in steps),
            cumulative_remaining_change=sum(s["remaining_change"] for s in steps),
            trajectory_dir=str(directory.resolve()), steps=len(steps) - 1,
            candidate_protocol=CANDIDATE_PROTOCOL, evaluation="offline_only", **arm_metadata,
            execution_seconds=time.perf_counter() - started)
        evidence = attempt / "evidence.npz"
        group_membership = np.zeros((len(task.quality_contract.groups), task.n_entries), bool)
        for i, group in enumerate(task.quality_contract.groups):
            group_membership[i, group.entries] = True
        np.savez_compressed(evidence, predictions=np.asarray(predictions), masks=np.asarray(masks),
            purchased=np.asarray(bought), costs=np.asarray(costs), reference=reference,
            scales=task.scales, unit_of_entry=task.unit_of_entry, unit_costs=task.unit_costs,
            columns=task.columns, coordinates=task.coordinates,
            group_membership=group_membership,
            group_epsilons=np.asarray([g.epsilon for g in task.quality_contract.groups]))
        metadata = dict(schema=SCHEMA, identity=identity, final=final, steps=steps,
            group_names=[g.name for g in task.quality_contract.groups],
            loss=task.quality_contract.loss, tolerance=task.quality_contract.tolerance,
            evidence_file=str(evidence.relative_to(directory)), evidence_hash=file_hash(evidence),
            payments=oracle.ledger, purchases=oracle.uses)
        atomic_json(complete_path, metadata)
        verify_trajectory(directory)
        return final
    except Exception as exc:
        if predictions:
            np.savez_compressed(attempt / "failed_prefix_evidence.npz", predictions=np.asarray(predictions),
                masks=np.asarray(masks), purchased=np.asarray(bought), costs=np.asarray(costs),
                reference=reference, scales=task.scales, unit_of_entry=task.unit_of_entry,
                unit_costs=task.unit_costs)
        failure = dict(status="failed", selector=arm, error=f"{type(exc).__name__}: {exc}",
            traceback=traceback.format_exc(), completed_prefixes=len(steps), identity=identity)
        atomic_json(attempt / "failure.json", failure)
        if complete_path.exists():
            complete_path.unlink()  # Invalid completion marker; evidence remains in attempt.
        raise


def verify_trajectory(directory):
    """Recompute all saved metrics, cost, paid writeback and telescoping gains."""
    directory = Path(directory)
    record = read_json(directory / "metrics.json")
    path = directory / record["evidence_file"]
    if file_hash(path) != record["evidence_hash"]:
        raise ValueError("Trajectory evidence hash mismatch")
    with np.load(path, allow_pickle=False) as data:
        p, masks, purchased = data["predictions"], data["masks"], data["purchased"]
        reference, scales, costs = data["reference"], data["scales"], data["costs"]
        membership, epsilon = data["group_membership"], data["group_epsilons"]
        if len(record["steps"]) != len(p) or not np.isfinite(p).all():
            raise ValueError("Invalid trajectory prediction evidence")
        if not np.array_equal(masks, purchased[:, data["unit_of_entry"]]):
            raise ValueError("Paid masks disagree with unit payloads")
        if not np.array_equal(p[masks], np.broadcast_to(reference, p.shape)[masks]):
            raise ValueError("Paid writeback failed")
        if not np.allclose(costs, purchased @ data["unit_costs"], rtol=0, atol=1e-8):
            raise ValueError("Paid cost disagrees with purchased mask")
        if np.any(costs > record["final"]["budget_cap"] + 1e-8):
            raise ValueError("Trajectory exceeded budget cap")
        if np.any(purchased[:-1] & ~purchased[1:]):
            raise ValueError("Purchased units disappeared")
        if record["final"]["selector"] in ("asts_jar", "asts_jar_feedback"):
            for step_index, step in enumerate(record["steps"][1:], 1):
                policy_metadata = step["decision"]["policy"]
                expected = purchased[0].copy()
                expected[policy_metadata["complete_purchase_order"]] = True
                if (array_hash(expected) != policy_metadata["expected_final_mask_hash"]
                        or not np.array_equal(expected, purchased[-1])):
                    raise ValueError("ASTS native final mask evidence mismatch")
                prefix_count = int(purchased[step_index].sum() - purchased[0].sum())
                expected_prefix = purchased[0].copy()
                expected_prefix[policy_metadata["complete_purchase_order"][:prefix_count]] = True
                if not np.array_equal(expected_prefix, purchased[step_index]):
                    raise ValueError("ASTS fixed purchase order evidence mismatch")
        if len(purchased) > 1 and np.any(np.diff(purchased.sum(axis=1)) <= 0):
            raise ValueError("An acquisition step failed to buy fresh units")
        ledger_units = [payment["unit"] for payment in record["payments"]]
        if sorted(ledger_units) != np.flatnonzero(purchased[-1]).tolist():
            raise ValueError("Payment ledger differs from final purchased units")
        if any(not np.isclose(payment["cost"], data["unit_costs"][payment["unit"]], atol=1e-8, rtol=0)
               for payment in record["payments"]):
            raise ValueError("Payment ledger price mismatch")
        if np.any(~purchased[-1] & (data["unit_costs"] <= record["final"]["budget_cap"] - costs[-1] + 1e-9)):
            raise ValueError("Trajectory did not exhaust affordable budget")
        direct_total, remaining_total = 0., 0.
        normalized = np.abs(p - reference[None]) / scales[None]
        loss = (normalized > record["tolerance"]).astype(float) if record["loss"] == "exceedance" else normalized
        for i, step in enumerate(record["steps"]):
            actual_groups = {name: float(loss[i, mask].mean()) for name, mask in zip(record["group_names"], membership)}
            absolute = np.abs(p[i] - reference)
            remaining = ~masks[i]
            actual = dict(fixed_nmae=float(normalized[i].mean()),
                rho=max(v / e for v, e in zip(actual_groups.values(), epsilon)),
                mse=float(np.square(p[i] - reference).mean()),
                remaining_nmae=float(normalized[i, remaining].mean()) if remaining.any() else None,
                remaining_mae=float(absolute[remaining].mean()) if remaining.any() else None)
            if step["prediction_hash"] != array_hash(p[i]) or step["mask_hash"] != array_hash(purchased[i]):
                raise ValueError("Prediction/mask identity mismatch")
            if not np.isclose(step["cost_total"], costs[i], atol=1e-8, rtol=0):
                raise ValueError("Step cost mismatch")
            for key, value in actual.items():
                saved = step["metrics"][key]
                if (value is None) != (saved is None) or (value is not None and not np.isclose(value, saved, atol=1e-10, rtol=1e-9)):
                    raise ValueError("Recomputed metric mismatch: " + key)
            if step["metrics"]["true_quality_pass"] != (actual["rho"] <= 1. + 1e-10):
                raise ValueError("True-quality flag mismatch")
            for column in np.unique(data["columns"]):
                actual_mae = float(absolute[data["columns"] == column].mean())
                if not np.isclose(actual_mae, step["metrics"]["column_mae"][str(column)], atol=1e-10, rtol=1e-9):
                    raise ValueError("Column MAE mismatch")
            for key, value in actual_groups.items():
                if not np.isclose(value, step["metrics"]["group_losses"][key], atol=1e-10, rtol=1e-9):
                    raise ValueError("Recomputed group metric mismatch")
            if (not np.isclose(step["purchased_entry_fraction"], masks[i].mean(), atol=1e-10)
                    or not np.isclose(step["unit_purchased_fraction"], purchased[i].mean(), atol=1e-10)):
                raise ValueError("Purchased coverage mismatch")
            for name, group in zip(record["group_names"], membership):
                if not np.isclose(step["group_observed_fractions"][name], masks[i, group].mean(), atol=1e-10):
                    raise ValueError("Group observed coverage mismatch")
            if i:
                new = masks[i] & ~masks[i - 1]
                direct = float(normalized[i - 1, new].sum() / len(reference))
                remaining = float((normalized[i - 1, ~masks[i]] - normalized[i, ~masks[i]]).sum() / len(reference))
                if (not np.isclose(direct, step["direct_removal"], atol=1e-10, rtol=1e-9)
                        or not np.isclose(remaining, step["remaining_change"], atol=1e-10, rtol=1e-9)):
                    raise ValueError("Recomputed purchase/reconstruction decomposition mismatch")
                direct_total += direct
                remaining_total += remaining
        final = record["final"]
        if (not np.isclose(final["cost_total"], costs[-1], atol=1e-8, rtol=0)
                or final["mask_hash"] != array_hash(purchased[-1])
                or final["prediction_hash"] != array_hash(p[-1])
                or final["initial_mask_hash"] != array_hash(purchased[0])
                or final["initial_prediction_hash"] != array_hash(p[0])
                or not np.isclose(final["max_group_loss"], max(actual_groups.values()), atol=1e-10)):
            raise ValueError("Final identities, cost or group loss mismatch")
        for key, value in record["steps"][-1]["metrics"].items():
            if final[key] != value:
                raise ValueError("Final metrics differ from last prefix")
        if (not np.isclose(direct_total, final["cumulative_direct_removal"], atol=1e-10)
                or not np.isclose(remaining_total, final["cumulative_remaining_change"], atol=1e-10)
                or not np.isclose(final["initial_nmae"] - final["fixed_nmae"], direct_total + remaining_total, atol=1e-10)):
            raise ValueError("Trajectory gains do not telescope")
    return dict(status="verified", steps=len(record["steps"]), evidence_hash=record["evidence_hash"])


def verify_output(output):
    """Verify the frozen run's complete rows and pairing, retaining failure counts."""
    output = Path(output)
    results = read_json(output / "results.json")
    if results.get("schema") != SCHEMA:
        raise ValueError("Wrong results schema")
    verified, failed = [], []
    manifest = read_json(output / "manifest.json")
    settings = checked_settings(manifest.get("selection_value", {}))
    expected = {(arm, budget) for arm in settings["arms"] for budget in settings["budget_fractions"]}
    expected_tasks = {(spec["dataset"], spec["sample_id"], spec.get("master_seed", 0)) for spec in manifest["tasks"]}
    observed_tasks = [(row["dataset"], row["sample_id"], row["master_seed"]) for row in results["results"]]
    if len(observed_tasks) != len(set(observed_tasks)) or set(observed_tasks) != expected_tasks:
        raise ValueError("Incomplete or duplicated task matrix")
    for result in results["results"]:
        keys = [(row["selector"], row["budget_fraction"]) for row in result["rows"]]
        if len(keys) != len(set(keys)) or set(keys) != expected:
            raise ValueError("Incomplete or duplicated arm-budget matrix")
        for row in result["rows"]:
            if row["status"] != "completed":
                failed.append(dict(dataset=result["dataset"], sample_id=result["sample_id"],
                    selector=row["selector"], budget_fraction=row["budget_fraction"], error=row.get("error")))
                continue
            # Resolve locally after moving a server result directory to another machine.
            relative = Path(result["dataset"]) / digest([result["sample_id"], result["master_seed"]])[:24] / (
                "budget-" + format(row["budget_fraction"], ".8g")) / row["selector"]
            directory = output / relative
            checked = verify_trajectory(directory)
            stored = read_json(directory / "metrics.json")["final"]
            if stored != row:
                raise ValueError("Results row differs from verified trajectory")
            verified.append(checked)
        for budget in settings["budget_fractions"]:
            rows = [r for r in result["rows"] if r["status"] == "completed" and r["budget_fraction"] == budget]
            for key in ("cost_total", "initial_mask_hash", "initial_prediction_hash", "task_hash", "checkpoint_hash"):
                if len({row[key] for row in rows}) > 1:
                    raise ValueError("Unpaired comparison: " + key)
    report = dict(schema=SCHEMA, status="verified" if not failed else "verified_with_failed_runs",
        verified_trajectories=len(verified), verified_prefixes=sum(row["steps"] for row in verified),
        failed_trajectories=len(failed), failures=failed)
    if manifest.get("matched_state_probes", {}).get("enabled", False):
        from .selection_value_probes import verify_probes
        report["matched_state_probes"] = verify_probes(output)
        if report["matched_state_probes"]["status"] != "verified":
            report["status"] = "verified_with_failed_runs"
    atomic_json(output / "verification.json", report)
    return report


def _load_source(spec):
    """Load and validate a held-out source; a warm runner cache is not required.

    The documented ``python -m`` entry runs this file as ``__main__``. A replay
    importing its canonical module name can therefore have a different cache.
    Caching is an optimization only: either instance must validate and load the
    registered source independently, including nested-development isolation.
    """
    split = spec.get("split", spec["config"].get("split"))
    if split not in ("val", "train_nested"):
        raise ValueError("Selection-value development diagnosis requires val/train_nested, not test")
    if spec["config"].get("mode", "fixed_budget") != "fixed_budget":
        raise ValueError("Selection-value diagnosis requires fixed_budget")
    key = str(spec["data_root"]), spec["dataset"], split, spec.get("layout", "current")
    physical_split = "train" if split == "train_nested" else "val"
    development = spec.get("provenance", {}).get("development_source", {})
    if development and (development.get("split") != split or spec["sample_id"] not in development.get("ids", [])):
        raise ValueError("Sample is outside the frozen development panel")
    if key not in _SOURCES:
        _SOURCES.clear()
        _DATA_IDENTITIES.clear()
        dataset = SparseDataset(spec["dataset"], physical_split, spec["data_root"], spec.get("layout", "current"))
        if split == "train_nested":
            _, heldout = partition_training(dataset.records)
            dataset.records = heldout
            dataset.by_id = {record["sample_id"]: record for record in heldout}
        _SOURCES[key] = dataset
    if spec["sample_id"] not in _SOURCES[key].by_id:
        raise ValueError("Sample is outside the held-out development partition")
    expected = spec.get("provenance", {}).get("expected_data_identity")
    if expected is not None:
        if key not in _DATA_IDENTITIES:
            _DATA_IDENTITIES[key] = _SOURCES[key].identity(full_hashes=True)
        if expected.get("hash_scope") != "full" or _DATA_IDENTITIES[key]["data_hash"] != expected.get("data_hash"):
            raise ValueError("Frozen development data identity changed")
    return _SOURCES[key]


def run_task(spec, output, *, settings=None, device="cpu", resume=False, source=None):
    settings = checked_settings(settings or {})
    dataset = _load_source(spec)
    seed = int(spec.get("master_seed", 0))
    directory = Path(output) / spec["dataset"] / digest([spec["sample_id"], seed])[:24]
    rows = []
    source = source or source_identity()
    independent = None
    for fraction in settings["budget_fractions"]:
        config = copy.deepcopy(spec["config"])
        config.update(mode="fixed_budget", budget_fraction=fraction, verifier={"enabled": False})
        task, reference, provenance = build_task(dataset, spec["sample_id"], spec["thresholds"], config, seed)
        independent = provenance["independent_unit"]
        if not np.all(task.unit_costs == task.unit_costs[0]):
            raise ValueError("Strict paired-cost diagnosis requires equal unit prices")
        model, hashes = _load_model(spec, task, device)
        asts = None
        if any(arm.startswith("asts_jar") for arm in settings["arms"]):
            from .asts_jar import load_selectors
            asts, asts_hashes = load_selectors(spec, task, settings["arms"])
            hashes.update(asts_hashes)
        base = dict(schema=SCHEMA, task_hash=task.hash, reference_hash=array_hash(reference),
            config_hash=digest(config), task_spec_hash=digest(spec), settings_hash=digest(settings),
            master_seed=seed, source=source, device=device, **hashes, candidate_protocol=CANDIDATE_PROTOCOL)
        group = []
        for arm in settings["arms"]:
            target = directory / ("budget-" + format(fraction, ".8g")) / arm
            identity = dict(base, arm=arm, budget_fraction=fraction)
            try:
                row = run_trajectory(task, reference, model, arm, config, seed, target, identity, resume=resume, asts=asts)
            except Exception as exc:
                row = dict(selector=arm, budget_fraction=fraction, status="failed", trajectory_dir=str(target),
                    error=f"{type(exc).__name__}: {exc}", **hashes)
                atomic_json(target / "failure.json", dict(row, traceback=traceback.format_exc()))
            rows.append(row)
            group.append(row)
        complete = [row for row in group if row["status"] == "completed"]
        pairing_ok = all(len({row[key] for row in complete}) <= 1 for key in
                         ("cost_total", "initial_mask_hash", "initial_prediction_hash", "task_hash", "checkpoint_hash"))
        if not pairing_ok:
            for row in group:
                row["status"], row["error"] = "failed", "Paired cost, initial state or checkpoint mismatch"
        atomic_json(directory / "partial_result.json", dict(rows=rows))
    result = dict(schema=SCHEMA, dataset=spec["dataset"], sample_id=spec["sample_id"], master_seed=seed,
        selection_seed=seed, independent_unit=independent, rows=rows, task_directory=str(directory),
        status="completed" if all(row["status"] == "completed" for row in rows) else "failed")
    atomic_json(directory / "result.json", result)
    return result


def _write_csv(results, output):
    fields = ["dataset", "sample_id", "master_seed", "selection_seed", "independent_unit", "selector", "budget_fraction",
        "status", "objective", "root_risk_mode", "checkpoint_hash", "cost_total", "fixed_nmae", "remaining_nmae",
        "rho", "max_group_loss", "true_quality_pass", "group_losses", "initial_nmae", "cumulative_direct_removal",
        "cumulative_remaining_change", "purchased_entry_fraction", "unit_purchased_fraction", "column_coverage_range",
        "spatial_bin_hhi", "mask_hash", "prediction_hash", "trajectory_dir", "error"]
    import json
    with (Path(output) / "records.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for result in results:
            for row in result["rows"]:
                flat = {key: row.get(key, result.get(key)) for key in fields}
                if flat["group_losses"] is not None:
                    flat["group_losses"] = json.dumps(flat["group_losses"], sort_keys=True)
                writer.writerow(flat)


def run_manifest(manifest, output, *, device="cpu", resume=False):
    if manifest.get("schema") != SCHEMA or not manifest.get("tasks"):
        raise ValueError("Expected a nonempty " + SCHEMA + " manifest")
    settings = checked_settings(manifest.get("selection_value", {}))
    from .selection_value_probes import checked_probe_settings, run_probes_for_task, SCHEMA as PROBE_SCHEMA
    probe_settings = checked_probe_settings(manifest.get("matched_state_probes", {}), settings)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    identity = dict(manifest_hash=digest(manifest), source=source_identity(), environment=runtime_identity(device), device=device)
    previous = output / "manifest_identity.json"
    if previous.exists():
        if not resume:
            raise FileExistsError("Existing study output; use --resume")
        if read_json(previous) != identity:
            raise ValueError("Resume refused: manifest, code or runtime changed")
    atomic_json(previous, identity)
    atomic_json(output / "manifest.json", manifest)
    results, probe_results = [], []
    for i, spec in enumerate(manifest["tasks"]):
        print(f"[{i + 1}/{len(manifest['tasks'])}] {spec['dataset']} {spec['sample_id']} seed={spec.get('master_seed', 0)}", flush=True)
        try:
            result = run_task(spec, output, settings=settings, device=device, resume=resume, source=identity["source"])
        except Exception as exc:
            # Preserve every expected arm-budget denominator, including load failures.
            error = f"{type(exc).__name__}: {exc}"
            result = dict(dataset=spec.get("dataset"), sample_id=spec.get("sample_id"), master_seed=spec.get("master_seed", 0),
                status="failed", error=error, traceback=traceback.format_exc(), rows=[dict(selector=arm,
                    budget_fraction=budget, status="failed", error=error) for budget in settings["budget_fractions"] for arm in settings["arms"]])
        if probe_settings["enabled"]:
            try:
                probe_result = run_probes_for_task(spec, result, output, probe_settings, settings,
                    device=device, source=identity["source"], resume=resume)
            except Exception as exc:
                probe_result = dict(schema=PROBE_SCHEMA, dataset=spec["dataset"], sample_id=spec["sample_id"],
                    master_seed=spec.get("master_seed", 0), states=[], missing_sources=[], status="failed",
                    error=f"{type(exc).__name__}: {exc}", traceback=traceback.format_exc())
            probe_results.append(probe_result)
            result["probe_status"] = probe_result["status"]
            atomic_json(output / "matched_state_probes/results.json", dict(schema=PROBE_SCHEMA, results=probe_results))
        results.append(result)
        atomic_json(output / "results.json", dict(schema=SCHEMA, results=results,
            completed=sum(row["status"] == "completed" for row in results),
            failed=sum(row["status"] == "failed" for row in results)))
        _write_csv(results, output)
        print("  " + result["status"] + (": " + result["error"] if "error" in result else ""), flush=True)
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args(argv)
    if args.verify_only:
        report = verify_output(args.output)
        print(report)
        return int(report["status"] != "verified")
    if args.manifest is None:
        parser.error("--manifest is required unless --verify-only")
    results = run_manifest(read_json(args.manifest), args.output, device=args.device, resume=args.resume)
    report = verify_output(args.output)
    return int(report["status"] != "verified")


if __name__ == "__main__":
    raise SystemExit(main())
