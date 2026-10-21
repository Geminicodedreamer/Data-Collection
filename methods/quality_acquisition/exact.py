from __future__ import annotations
from dataclasses import dataclass
import time
import numpy as np
from .feasibility import QualityFeasibility
from .conflicts import minimal_conflicts
from .cover_bound import conditional_cover_bound

class PlanningTimeout(TimeoutError):
    pass

@dataclass
class Plan:
    expected_cost: float
    worst_cost: float
    action: int | None
    prediction: np.ndarray | None
    children: dict
    status: str
    states: int = 0
    lower_bound: float = 0.

def observation_partitions(task, tables, subset, unit):
    entries = task.entries_for(unit)
    groups = {}
    for h in subset:
        key = tuple(tables[h, entries].tolist())
        groups.setdefault(key, []).append(h)
    return {k: tuple(v) for k, v in groups.items()}

class ExactPlanner:
    def __init__(self, task, tables, prior=None, output_pool=None, use_bound=True,
                 seconds=60., max_states=100000, pairwise_only=False, unique_stop=False):
        self.task, self.tables = task, np.asarray(tables, float)
        k = len(self.tables)
        self.prior = np.ones(k)/k if prior is None else np.asarray(prior, float)
        if self.prior.shape != (k,) or np.any(self.prior <= 0) or not np.isfinite(self.prior).all():
            raise ValueError("Every possible hypothesis needs positive finite prior mass")
        self.prior = self.prior / self.prior.sum()
        self.feasibility = QualityFeasibility(task, self.tables, output_pool=output_pool,
                                               max_lp_variables=2000000, solver_seconds=seconds)
        self.use_bound, self.seconds, self.max_states = use_bound, seconds, max_states
        self.pairwise_only, self.unique_stop = pairwise_only, unique_stop
        self.cache, self.bound_cache = {}, {}
        self.states = 0
    def solve(self, subset=None, bought=(), remaining_budget=None):
        self.deadline = time.monotonic() + self.seconds
        subset = tuple(range(len(self.tables))) if subset is None else tuple(sorted(subset))
        budget = self.task.budget_cap if remaining_budget is None else float(remaining_budget)
        plan = self._visit(subset, tuple(sorted(bought)), budget)
        plan.states = self.states
        return plan
    def _bound(self, subset, bought):
        key = (subset, bought)
        if key not in self.bound_cache:
            conflicts = minimal_conflicts(self.feasibility, subset, bought, pairwise_only=self.pairwise_only)
            self.bound_cache[key] = conditional_cover_bound(self.task, self.tables, subset, conflicts,
                self.prior, bought, output_domain=self.feasibility.solve(subset, bought).output_domain)
        return self.bound_cache[key]
    def _visit(self, subset, bought, budget):
        key = (subset, bought, float(budget).hex())
        if key in self.cache:
            return self.cache[key]
        if time.monotonic() > self.deadline or self.states >= self.max_states:
            raise PlanningTimeout("Exact search resource limit")
        self.states += 1
        radius = self.feasibility.solve(subset, bought)
        if radius.feasible and (not self.unique_stop or len(subset) == 1):
            answer = Plan(0., 0., None, radius.prediction, {}, "model_compatible")
            self.cache[key] = answer
            return answer
        bound = self._bound(subset, bought) if self.use_bound and not self.unique_stop else None
        if bound and bound.safe_for_pruning and bound.worst_case > budget + 1e-8:
            answer = Plan(float("inf"), float("inf"), None, None, {}, "hard_budget_infeasible", lower_bound=bound.expected)
            self.cache[key] = answer
            return answer
        best = Plan(float("inf"), float("inf"), None, None, {}, "hard_budget_infeasible")
        mass = self.prior[list(subset)].sum()
        for unit in sorted((u for u in range(self.task.n_units) if u not in bought), key=lambda u: (self.task.unit_costs[u], u)):
            cost = float(self.task.unit_costs[unit])
            if cost > budget + 1e-9:
                continue
            branches = observation_partitions(self.task, self.tables, subset, unit)
            if len(branches) == 1 and radius.output_domain == "continuous":
                continue
            following_bought = tuple(sorted((*bought, unit)))
            optimistic = cost
            if bound and bound.safe_for_pruning:
                optimistic = max(optimistic, bound.expected)
            if optimistic >= best.expected_cost - 1e-10:
                continue
            children, expected, worst = {}, cost, cost
            valid = True
            for observation, child_subset in branches.items():
                child = self._visit(child_subset, following_bought, max(0., budget-cost))
                children[observation] = child
                if not np.isfinite(child.expected_cost):
                    valid = False
                    break
                expected += self.prior[list(child_subset)].sum() / mass * child.expected_cost
                worst = max(worst, cost + child.worst_cost)
                if expected >= best.expected_cost - 1e-10:
                    valid = False
                    break
            if valid and worst <= budget + 1e-8 and expected < best.expected_cost - 1e-10:
                best = Plan(float(expected), float(worst), unit, None, children, "optimal_model_policy")
        best.lower_bound = bound.expected if bound and bound.safe_for_pruning else 0.
        self.cache[key] = best
        return best
