"""Frozen fitted ASTS selection with a JAR decoder, with no deployment INLA call.

The direct arm preserves the native adapter's final mask. The optional hybrid
uses ASTS-ranked proposals inside the existing JAR outcome-conditioned search.
Neither selector accepts an evaluator reference or deployment residuals.
"""
from __future__ import annotations

import numpy as np

from .acquisition_diagnostics import asts_tiles
from .contracts import Action
from .development import checkpoint_training_ids
from .legacy_runtime.data import allocate_budget
from .utils import array_hash, digest, file_hash, read_json
from methods.joint_acquisition.policy import JointPolicy

ARMS = ("asts_jar", "asts_jar_planned", "asts_jar_feedback",
        "asts_jar_feedback_planned", "asts_jar_feedback_complementary")
_MODELS = {}


def load_asts(spec, task, prefix="asts"):
    """Check weights, sidecar, prepared data and both actual/configured fit IDs."""
    path = spec[prefix + "_checkpoint"]
    actual = file_hash(path)
    if actual != spec.get(prefix + "_checkpoint_hash"):
        raise ValueError("ASTS checkpoint hash differs from frozen protocol")
    sidecar = str(path) + ".collection.json"
    metadata = read_json(sidecar)
    if digest(metadata) != spec.get(prefix + "_metadata_hash"):
        raise ValueError("ASTS metadata differs from frozen protocol")
    if (metadata.get("checkpoint_hash") != actual or metadata.get("method") != "asts"
            or metadata.get("dataset") != task.dataset or metadata.get("split") != "train"):
        raise ValueError("ASTS checkpoint dataset or training provenance mismatch")
    expected = spec["provenance"]["expected_data_identity"]
    if (metadata.get("data_hash") != expected["data_hash"]
            or metadata.get("normalization_hash") != task.public_metadata["normalization_hash"]):
        raise ValueError("ASTS prepared data or normalization mismatch")
    trained = checkpoint_training_ids(metadata, "asts", task.dataset)
    if trained != set(spec["provenance"]["checkpoint_training_records"][prefix]):
        raise ValueError("ASTS training records differ from registered provenance")
    if spec["sample_id"] in trained:
        raise ValueError("Development record overlaps ASTS training records")
    key = actual, file_hash(sidecar)
    if key not in _MODELS:
        from baselines.asts.baseline import ASTS
        _MODELS.clear()
        _MODELS[key] = ASTS.load(path)
    model = _MODELS[key]
    if model.config != metadata["config"] or model.layout.as_dict() != metadata["layout"]:
        raise ValueError("ASTS checkpoint config/layout differs from frozen sidecar")
    if not np.isclose(float(model.config["rate"]), task.budget_cap / task.cost_full, atol=1e-10, rtol=0):
        raise ValueError("ASTS checkpoint rate must match the registered budget")
    # Exhaust mapping validation even when the current state has no purchases.
    list(asts_tiles(task, model))
    return model, {prefix + "_checkpoint_hash": actual, prefix + "_sidecar_hash": key[1]}


def load_selectors(spec, task, arms):
    models, hashes = {}, {}
    for prefix, needed in (("asts", any(a in ("asts_jar", "asts_jar_planned") for a in arms)),
                           ("jar_layout", any(a.startswith("asts_jar_feedback") for a in arms))):
        if needed:
            models[prefix], checked = load_asts(spec, task, prefix)
            hashes.update(checked)
    return models, hashes


def ranked_completion(task, state, asts, remaining):
    """Native per-tile largest-remainder quota, then geometry-completed suffix.

    First `total` units reproduce acquire_asts from THIS paid state. Concatenation
    follows the native tile scan order; batching has no effect on the final mask.
    All remaining units are appended so the hybrid can propose alternatives.
    """
    if not np.all(task.unit_costs == task.unit_costs[0]):
        raise ValueError("ASTS hybrid requires equal unit prices")
    ranked = []
    for _, mapping in asts_tiles(task, asts):
        order = np.asarray(asts.ranking, int)
        if sorted(order.tolist()) != list(range(len(mapping))):
            raise ValueError("ASTS ranking is not a permutation of its tile units")
        ids = mapping[order]
        ids = ids[ids >= 0]
        ranked.append(ids[~state.purchased[ids]])
    total = min(sum(map(len, ranked)), int(np.floor((remaining + 1e-9) / task.unit_costs[0])))
    quotas = allocate_budget([len(ids) for ids in ranked], total)
    chosen = [int(u) for ids, quota in zip(ranked, quotas) for u in ids[:quota]]
    suffix = [int(u) for ids, quota in zip(ranked, quotas) for u in ids[quota:]]
    return np.asarray(chosen + suffix, int), total, quotas


class ASTSRankingPolicy:
    """Original frozen ASTS mask, exposed in JAR-sized batches for evaluation."""
    def __init__(self, asts, config):
        self.asts, self.config, self.metadata = asts, dict(config), {}

    def reset(self, task, observed_state):
        self.task = task
        order, total, self.quotas = ranked_completion(task, observed_state, self.asts,
            task.budget_cap - observed_state.cost_total)
        self.order = order[:total]
        self.initial_purchased = observed_state.purchased.copy()

    def next_action(self, state, remaining_budget, tables, mode="fixed_budget"):
        if mode != "fixed_budget":
            raise ValueError("Frozen ASTS hybrid is a fixed-budget diagnostic")
        fraction = float(self.config.get("batch_fraction", 0.))
        size = max(int(self.config.get("batch_size", 1)), int(np.ceil(fraction * self.task.n_units)))
        if size < 1 or not 0 <= fraction <= 1:
            raise ValueError("Invalid ASTS batch size/fraction")
        available = self.order[~state.purchased[self.order]]
        cap = int(np.floor((remaining_budget + 1e-9) / self.task.unit_costs[0]))
        chosen = tuple(map(int, available[:min(size, cap)]))
        expected = self.initial_purchased.copy()
        expected[self.order] = True
        self.metadata = dict(selection_rule="fitted_asts_ranking_native_tile_quotas",
            tile_quotas=self.quotas, complete_purchase_order=self.order.tolist(),
            expected_final_mask_hash=array_hash(expected), batch_size=size,
            batching="native_tile_scan_concatenation_then_JAR_batch_cap",
            actual_returns_affect_purchase_order=False, deployment_inla_calls=0)
        return Action("acquire", chosen, reason="asts_frozen_ranking") if chosen else Action("stop", reason="no_affordable_asts_unit")


class ASTSProposalPolicy(JointPolicy):
    """Change only Full-JAR's proposal order to ASTS; retain its search/scoring."""
    def __init__(self, model, asts, config, rng, complementary=False):
        super().__init__(model, "joint_acquisition", config, rng)
        self.asts = asts
        self.complementary = complementary

    def _shortlist(self, state, field, available, remaining):
        ordered, _, _ = ranked_completion(self.task, state, self.asts, remaining)
        ordered = ordered[np.isin(ordered, available)]
        builder, scores = None, None
        if self.complementary:
            from methods.joint_acquisition.batches import ConditionalBatchBuilder
            builder = ConditionalBatchBuilder(self.task, state, field, self.model.prior.residual_std)
            # Positive ordinal ASTS priorities; no learned effect or hidden value.
            scores = np.zeros(self.task.n_units)
            scores[ordered] = np.arange(len(ordered), 0, -1, dtype=float)
        selected = []
        while len(ordered) and len(selected) < self.width:
            batch = (self._batch(ordered, remaining) if builder is None else
                     builder.batch(ordered, scores, remaining, self.batch_size))
            if not batch:
                break
            selected.append(batch)
            ordered = ordered[~np.isin(ordered, batch)]
        # Match original Full-JAR's exploration rule and RNG consumption.
        if len(ordered) and len(selected) > 1 and self.config.get("exploration_slot", True):
            excluded = [unit for batch in selected[:-1] for unit in batch]
            other = np.setdiff1d(available, excluded, assume_unique=False)
            selected[-1] = self._batch(self.rng.permutation(other), remaining)
        return selected

    def next_action(self, *args, **kwargs):
        action = super().next_action(*args, **kwargs)
        self.metadata.update(selection_rule="asts_proposals_with_original_jar_planning",
            proposal_order="native_remaining_tile_quota_prefix_then_asts_suffix",
            exploration_slot=self.config.get("exploration_slot", True),
            batch_construction="conditional_covariance_on_asts_priority" if self.complementary else "ranked",
            deployment_inla_calls=0, actual_returns_affect_purchase_order=True,
            intervention="candidate_order_only; original_JAR_objective_depth_outcomes_decoder")
        return action
