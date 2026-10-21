from __future__ import annotations
import time
from types import SimpleNamespace
import numpy as np
from .feasibility import QualityFeasibility
from .exact import observation_partitions
from .conflicts import shrink_conflict, minimal_conflicts
from .cover_bound import conditional_cover_bound

class LookaheadPlanner:
    """All observation branches are integrated; action/depth truncation is explicit.

    Continuous conditioning is a heuristic model. Its scores are not safe
    lower bounds and never discard a branch or certify a real output.
    """
    def __init__(self, task, tables, prior=None, depth=2, action_limit=12, seconds=5.,
                 max_conflicts=4, assumptions="continuous_conditioned_heuristic", ignore_costs=False, use_cover=True, pairwise_only=False):
        self.task, self.tables = task, np.asarray(tables)
        self.prior = np.ones(len(tables))/len(tables) if prior is None else np.asarray(prior)/np.sum(prior)
        if self.prior.shape!=(len(tables),) or np.any(self.prior<=0.) or not np.isfinite(self.prior).all():
            raise ValueError("Lookahead requires positive finite prior masses")
        self.depth, self.limit, self.seconds = int(depth), int(action_limit), float(seconds)
        self.max_conflicts, self.assumptions = int(max_conflicts), assumptions
        self.use_cover, self.pairwise_only = use_cover, pairwise_only
        self.planning_costs = np.ones(task.n_units) if ignore_costs else task.unit_costs
        self.cover_task=SimpleNamespace(n_units=task.n_units,unit_of_entry=task.unit_of_entry,unit_costs=self.planning_costs)
        self.feasibility = QualityFeasibility(task, tables)
        self.cache, self.visited = {}, 0
        self.phase_times={"conflict_construction_seconds":0.,"cover_lp_seconds":0.}
    def choose(self, state, remaining_budget):
        self.deadline = time.monotonic()+self.seconds
        subset = tuple(range(len(self.tables)))
        bought = tuple(np.flatnonzero(state.purchased))
        root = self.feasibility.solve(subset, bought)
        self.root_gamma = root.gamma
        if root.feasible:
            return None, root, dict(status="model_compatible", safe_bound=False)
        available = self._actions(subset, bought, remaining_budget)
        if not len(available):
            return None, root, dict(status="budget_exhausted", safe_bound=False)
        best, best_value, timeout = int(available[0]), float("inf"), False
        for unit in available:
            try:
                value = self._action_value(subset, bought, remaining_budget, int(unit), self.depth)
            except TimeoutError:
                timeout = True
                break
            if value < best_value:
                best, best_value = int(unit), value
        return best, root, dict(status="lookahead_timeout_fallback" if timeout else "truncated_lookahead",
                               heuristic_expected_cost=best_value if np.isfinite(best_value) else None,
                               safe_bound=False, assumptions=self.assumptions, states=self.visited,
                               action_candidates=len(available), output_domain=root.output_domain)
    def _actions(self, subset, bought, budget):
        available = np.array([u for u in range(self.task.n_units) if u not in bought and self.task.unit_costs[u] <= budget+1e-9], int)
        if not len(available):
            return available
        variance = np.var(self.tables[list(subset)]/self.task.scales, axis=0)
        unit_variance = np.bincount(self.task.unit_of_entry, weights=variance, minlength=self.task.n_units)
        score = unit_variance[available]/self.planning_costs[available]
        order = available[np.lexsort((available, -score))]
        return order[:self.limit]
    def _leaf(self, subset, bought, budget):
        result = self.feasibility.solve(subset, bought)
        if result.feasible:
            return 0.
        if self.use_cover and result.output_domain == "continuous":
            conflict_start=time.perf_counter()
            if self.pairwise_only or len(subset)<=12:
                conflicts = minimal_conflicts(self.feasibility, subset, bought, maximum=self.max_conflicts,
                                              pairwise_only=self.pairwise_only)
            else:
                conflict = shrink_conflict(self.feasibility, subset, bought)
                conflicts = [conflict] if conflict else []
            self.phase_times["conflict_construction_seconds"]+=time.perf_counter()-conflict_start
            cover_start=time.perf_counter()
            bound = conditional_cover_bound(self.cover_task, self.tables, subset, conflicts,
                                             self.prior, bought, "deterministic_exact", result.output_domain)
            self.phase_times["cover_lp_seconds"]+=time.perf_counter()-cover_start
            # For continuous real data this is ONLY a candidate-model ranking score.
            # It is never used to prune a branch or assert a real-data lower bound.
            if bound.expected > 0.:
                return bound.expected
        # Explicit heuristic terminal value; it has no lower-bound/pruning claim.
        available = [u for u in range(self.task.n_units) if u not in bought]
        if not available:
            return 0.
        fraction = max(0., 1.-1./max(1., result.gamma))
        return fraction * float(self.planning_costs[available].sum())
    def _action_value(self, subset, bought, budget, unit, depth):
        if time.monotonic() > self.deadline:
            raise TimeoutError("Lookahead time limit")
        self.visited += 1
        mass = self.prior[list(subset)].sum()
        value = float(self.planning_costs[unit])
        following = tuple(sorted((*bought, unit)))
        remaining = max(0., budget-self.task.unit_costs[unit])
        for branch in observation_partitions(self.task, self.tables, subset, unit).values():
            probability = self.prior[list(branch)].sum()/mass
            key = (branch, following, depth, float(remaining).hex())
            if key not in self.cache:
                if depth <= 1 or self.feasibility.solve(branch, following).feasible:
                    tail = self._leaf(branch, following, remaining)
                else:
                    actions = self._actions(branch, following, remaining)
                    tail = min(self._action_value(branch, following, remaining, int(u), depth-1) for u in actions) if len(actions) else self._leaf(branch, following, remaining)
                self.cache[key] = tail
            value += probability*self.cache[key]
        return float(value)
