"""Outcome-conditioned, bounded-horizon acquisition planning on the learned field."""
from __future__ import annotations

import numpy as np

from collectbench.contracts import Action
from . import METHODS
from .model import group_losses, reveal_batch


class JointPolicy:
    supports_anytime = True
    supports_external_observations = True
    supports_heterogeneous_costs = True
    requires_training = True
    budget_dependent = True
    implementation_label = "joint_acquisition_reconstruction"

    def __init__(self, model, method, config, rng):
        if method not in METHODS:
            raise ValueError(f"Unknown joint policy {method}")
        self.model, self.method, self.config, self.rng = model, method, dict(config), rng
        self.depth = 1 if method == "jar_myopic" else int(config.get("lookahead_depth", 2))
        self.width = int(config.get("action_limit", 4))
        self.outcomes = int(config.get("outcome_samples", 3))
        self.planning_objective = config.get("planning_objective", "worst_group")
        self.root_risk_mode = config.get("root_risk_mode", "learned_sigma")
        self.batch_construction = config.get("batch_construction", "ranked")
        if self.batch_construction not in ("ranked", "conditional_covariance"):
            raise ValueError("Unknown JAR batch_construction")
        if self.planning_objective not in ("worst_group", "global_nmae"):
            raise ValueError("Unknown JAR planning_objective")
        if self.root_risk_mode not in ("learned_sigma", "sampled_world"):
            raise ValueError("Unknown JAR root_risk_mode")
        if self.root_risk_mode == "sampled_world" and self.depth != 1:
            raise ValueError("sampled_world requires lookahead depth=1; multistep world evaluation is not implemented")
        if min(self.depth, self.width, self.outcomes) < 1 or self.depth > 3:
            raise ValueError("JAR requires positive width/outcomes and depth in [1,3]")
        bound = sum((self.width * self.outcomes)**d for d in range(1, self.depth + 1))
        if bound > int(config.get("max_plan_evaluations", 4096)):
            raise ValueError("Declared JAR search exceeds max_plan_evaluations; reduce width/depth/outcomes")
        self.metadata, self.last_timings = {}, {}

    def reset(self, task, observed_state):
        self.task = task
        self.epsilon = np.array([g.epsilon for g in task.quality_contract.groups])
        self.plan_groups = np.arange(len(self.epsilon))
        self.global_group_index = None
        if self.method == "jar_global" or self.planning_objective == "global_nmae":
            names = [g.name for g in task.quality_contract.groups]
            if "global" not in names:
                raise ValueError("Global-only ablation requires the global group")
            self.plan_groups = np.array([names.index("global")])
            if self.planning_objective == "global_nmae":
                self.global_group_index = names.index("global")
                group = task.quality_contract.groups[self.global_group_index]
                if not np.array_equal(np.sort(group.entries), np.arange(task.n_entries)):
                    raise ValueError("global_nmae requires the global group to cover the full target table")
                if task.quality_contract.loss != "nmae":
                    raise ValueError("global_nmae requires an NMAE quality contract")
        self.prediction = None
        self.frozen_batches = None
        self.frozen_initial_state_hash = None
        self.frozen_budget = None
        self.frozen_plan_evaluations = 0

    def _rho(self, risks):
        return np.max((np.asarray(risks) / self.epsilon)[..., self.plan_groups], axis=-1)

    def _objective(self, risks):
        if self.planning_objective == "global_nmae":
            return np.asarray(risks)[..., self.global_group_index]
        return self._rho(risks)

    def _loss(self, risks, mode):
        if self.planning_objective == "global_nmae":
            error = float(self._objective(risks))
            threshold = self.epsilon[self.global_group_index]
            return error if mode == "fixed_budget" else max(error - threshold, 0.) + 1e-6 * error
        rho = float(self._rho(risks))
        # Finite-horizon penalty formulation, not a proof of minimum cost.
        return rho if mode == "fixed_budget" else max(rho - 1., 0.) + 1e-6 * rho

    def _available(self, state, remaining):
        return np.flatnonzero(~state.purchased & (self.task.unit_costs <= remaining + 1e-9))

    def _batch(self, order, remaining):
        result = []
        for unit in order:
            price = self.task.unit_costs[unit]
            if price <= remaining + 1e-9:
                result.append(int(unit))
                remaining -= price
                if len(result) == self.batch_size:
                    break
        return tuple(result)

    def _shortlist(self, state, field, available, remaining):
        task = self.task
        no_impact = self.method == "jar_no_impact" or self.model.metadata["model_kind"] == "joint_reconstruction_only"
        if no_impact:
            score = np.bincount(task.unit_of_entry, weights=field.std**2 * ~state.mask,
                                minlength=task.n_units)[available] / task.unit_costs[available]
        else:
            parts = []
            chunk = max(1, int(self.config.get("impact_chunk_size", 512)))
            for start in range(0, len(available), chunk):
                units = available[start:start + chunk]
                impact = self.model.impacts(task, state, field, units)
                after = np.maximum(0., field.group_risks[None] - impact)
                parts.append((self._objective(field.group_risks) - self._objective(after)) / task.unit_costs[units])
            score = np.concatenate(parts)
        order = np.lexsort((available, -score))
        ordered = available[order]
        builder = None
        if self.batch_construction == "conditional_covariance":
            from .batches import ConditionalBatchBuilder
            builder = ConditionalBatchBuilder(task, state, field, self.model.prior.residual_std)
            unit_scores = np.zeros(task.n_units)
            unit_scores[available] = score
        selected = []
        while len(ordered) and len(selected) < self.width:
            batch = (self._batch(ordered, remaining) if builder is None else
                     builder.batch(ordered, unit_scores, remaining, self.batch_size))
            if not batch:
                break
            selected.append(batch)
            ordered = ordered[~np.isin(ordered, batch)]
        # Keep an exploration candidate: an imperfect impact head must not rule
        # out all complementary measurements before outcome planning starts.
        if len(ordered) and len(selected) > 1 and self.config.get("exploration_slot", True):
            excluded = [unit for batch in selected[:-1] for unit in batch]
            other = np.setdiff1d(available, excluded, assume_unique=False)
            selected[-1] = self._batch(self.rng.permutation(other), remaining)
        return selected

    def _search(self, state, field, remaining, depth, mode, tables=None):
        available = self._available(state, remaining)
        if depth == 0 or not len(available) or (mode == "fixed_quality" and self._rho(field.group_risks) <= 1.):
            return self._loss(field.group_risks, mode), None, []
        batches = self._shortlist(state, field, available, remaining)
        if tables is None:
            tables = self.model.sample(self.task, state, field, self.outcomes, self.rng)
        elif len(tables) > self.outcomes:
            tables = tables[self.rng.choice(len(tables), self.outcomes, replace=False)]
        if self.root_risk_mode == "sampled_world":
            # The same prior-predictive worlds are used for every root action.
            # The decoder receives only each batch's hypothetical paid payload;
            # the unrevealed world is a scoring reference, never a decoder input.
            tables = np.asarray(tables)
            if tables.ndim != 2 or tables.shape[1] != self.task.n_entries or not len(tables):
                raise ValueError("sampled_world needs nonempty full-table predictive samples")
            if not np.isfinite(tables).all():
                raise ValueError("sampled_world predictive samples must be finite")
            if not np.all(tables[:, state.mask] == state.values[state.mask]):
                raise ValueError("sampled_world predictive samples must preserve paid observations")
        choices = []
        for batch in batches:
            cost = float(self.task.unit_costs[list(batch)].sum())
            values, continuations = [], []
            for table in tables:
                hypothetical = reveal_batch(self.task, state, batch, table)
                child = self.model.infer(self.task, hypothetical)
                self.evaluations += 1
                if self.root_risk_mode == "sampled_world":
                    # Deliberately one-step: no future action may depend on an
                    # unrevealed reference entry through a recursive policy call.
                    value = self._loss(group_losses(self.task, child.prediction, table), mode)
                    next_unit = None
                else:
                    value, next_unit, _ = self._search(hypothetical, child, max(0., remaining - cost), depth - 1, mode)
                if mode == "fixed_quality":
                    value += float(self.config.get("cost_weight", 1.)) * cost / self.task.cost_full
                values.append(value)
                continuations.append(next_unit)
            choices.append(dict(units=batch, expected_objective=float(np.mean(values)),
                                cost=cost, next_units=continuations))
        chosen = min(choices, key=lambda row: (row["expected_objective"], row["cost"], row["units"]))
        return chosen["expected_objective"], chosen["units"], choices

    def next_action(self, state, remaining_budget, tables, mode="fixed_quality"):
        if self.method == "jar_frozen_order" and mode != "fixed_budget":
            raise ValueError("Frozen-order diagnostic requires fixed-budget mode (no adaptive audits)")
        fraction = float(self.config.get("batch_fraction", 0.))
        self.batch_size = max(int(self.config.get("batch_size", 1)), int(np.ceil(fraction * self.task.n_units)))
        if self.batch_size < 1 or not 0. <= fraction <= 1.:
            raise ValueError("Invalid JAR batch size/fraction")
        field = self.model.infer(self.task, state)
        self.prediction = field.prediction.copy()
        errors = np.abs(tables - self.prediction[None]) / self.task.scales
        if self.task.quality_contract.loss == "exceedance":
            errors = (errors > self.task.quality_contract.tolerance).astype(float)
        # Every same-decoder selector uses this identical all-group stop trigger.
        gamma = max(float(errors[:, group.entries].mean(axis=1).max()) / group.epsilon
                    for group in self.task.quality_contract.groups)
        self.evaluations = 0
        self.metadata = dict(status="learned_finite_horizon_heuristic", method=self.method,
            estimated_group_losses=field.group_risks.tolist(), gamma=gamma,
            lookahead_depth=self.depth, outcome_samples=self.outcomes, batch_size=self.batch_size,
            uncertainty_is_certificate=False, simulated_observations_are_not_purchases=True)
        self.metadata.update(planning_objective=self.planning_objective,
            root_risk_mode=self.root_risk_mode,
            planning_group_names=[self.task.quality_contract.groups[i].name for i in self.plan_groups],
            planning_loss_units="full_table_nmae" if self.planning_objective == "global_nmae" else "threshold_ratio",
            global_group_index=self.global_group_index)
        if self.batch_construction != "ranked":
            self.metadata.update(batch_construction=self.batch_construction,
                batch_novelty="conditional_variance_fraction_with_fixed_neural_marginals",
                batch_returns_used=False)
        if self.root_risk_mode == "sampled_world":
            self.metadata.update(sampled_world_reference="current_prior_predictive_samples",
                sampled_world_common_roots=True,
                sampled_world_scope="one_step_within_screened_candidate_batches",
                sampled_world_count=min(len(tables), self.outcomes))
        if mode == "fixed_quality" and gamma <= 1.:
            return Action("freeze_for_audit", reason="joint_output_passes_common_candidate_trigger")
        available = self._available(state, remaining_budget)
        if not len(available):
            return Action("stop", reason="no_unpurchased_unit_fits_remaining_budget")
        if self.method == "jar_frozen_order":
            chosen = self._frozen_action(state, field, remaining_budget, tables)
            self.metadata.update(frozen_batches=[list(batch) for batch in self.frozen_batches],
                frozen_initial_state_hash=self.frozen_initial_state_hash,
                frozen_budget=self.frozen_budget, model_evaluations=self.evaluations,
                frozen_plan_evaluations=self.frozen_plan_evaluations,
                frozen_values="decoder_mean_pseudo_observations",
                actual_returns_affect_purchase_order=False)
        elif self.method == "jar_random":
            chosen = self._batch(self.rng.permutation(available), remaining_budget)
        elif self.method == "jar_cost":
            chosen = self._batch(available[np.argsort(self.task.unit_costs[available], kind="stable")], remaining_budget)
        elif self.method == "jar_variance":
            scores = np.bincount(self.task.unit_of_entry, weights=field.std**2 * ~state.mask,
                                 minlength=self.task.n_units)
            chosen = self._batch(available[np.argsort(-scores[available] / self.task.unit_costs[available], kind="stable")], remaining_budget)
        else:
            # A failed audit or a conservative sample trigger can require another
            # purchase even when mean predicted risk is small. Search must expand
            # the root in that case; use fixed-budget risk locally to rank actions.
            search_mode = mode if self._rho(field.group_risks) > 1. else "fixed_budget"
            value, chosen, choices = self._search(state, field, remaining_budget, self.depth, search_mode, tables)
            self.metadata.update(expected_objective=value, root_choices=choices,
                                 planning_mode=search_mode, model_evaluations=self.evaluations)
        if not chosen:
            raise RuntimeError("JAR failed to choose an affordable available unit")
        return Action("acquire", chosen, reason=self.method)

    def _frozen_action(self, state, field, remaining, tables):
        """Plan once before future purchases; hypothetical values never reach the oracle.

        This controls online value adaptation while retaining the same checkpoint,
        risk objective, candidate screening, and lookahead depth. The complete
        sequence is generated from posterior-mean payloads. Actual paid values
        still enter the reconstruction on every call to next_action.
        """
        real_remaining = float(remaining)
        if self.frozen_batches is None:
            self.frozen_batches = []
            self.frozen_initial_state_hash = state.hash
            self.frozen_budget = float(state.cost_total + remaining)
            hypothetical, predicted = state, field
            root_tables = tables
            while len(self._available(hypothetical, remaining)):
                _, batch, _ = self._search(hypothetical, predicted, remaining,
                                           self.depth, "fixed_budget", root_tables)
                if not batch:
                    raise RuntimeError("Frozen-order planning produced no affordable batch")
                self.frozen_batches.append(tuple(batch))
                hypothetical = reveal_batch(self.task, hypothetical, batch, predicted.prediction)
                remaining = max(0., self.frozen_budget - hypothetical.cost_total)
                predicted = self.model.infer(self.task, hypothetical)
                root_tables = None
            self.frozen_plan_evaluations = self.evaluations
        if abs(state.cost_total + real_remaining - self.frozen_budget) > 1e-7:
            raise ValueError("Frozen-order diagnostic cannot change its declared collection cap")
        for batch in self.frozen_batches:
            pending = tuple(unit for unit in batch if not state.purchased[unit])
            if pending:
                if self.task.unit_costs[list(pending)].sum() > real_remaining + 1e-9:
                    raise ValueError("Frozen purchase sequence no longer fits the remaining cap")
                return pending
        return None

    def observe(self, result):
        # The runner supplies the next complete paid state, including audit buys.
        # No network updates are allowed during validation/test evaluation.
        pass

    def snapshot(self):
        return dict(rng=self.rng.bit_generator.state, frozen_batches=self.frozen_batches,
                    frozen_initial_state_hash=self.frozen_initial_state_hash,
                    frozen_budget=self.frozen_budget,
                    frozen_plan_evaluations=self.frozen_plan_evaluations)

    def restore(self, snapshot):
        self.rng.bit_generator.state = snapshot["rng"]
        self.frozen_batches = snapshot.get("frozen_batches")
        self.frozen_initial_state_hash = snapshot.get("frozen_initial_state_hash")
        self.frozen_budget = snapshot.get("frozen_budget")
        self.frozen_plan_evaluations = snapshot.get("frozen_plan_evaluations", 0)
