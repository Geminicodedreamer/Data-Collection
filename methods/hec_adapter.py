from __future__ import annotations
from itertools import combinations
import time
import numpy as np
from .quality_acquisition.feasibility import QualityFeasibility
from .quality_acquisition.exact import observation_partitions

REFERENCE = "https://proceedings.mlr.press/v33/javdani14.pdf"

def complete_homogeneous(weights, degree):
    coefficient = np.zeros(degree+1); coefficient[0] = 1.
    for value in weights:
        for d in range(1, degree+1):
            coefficient[d] += value * coefficient[d-1]
    return float(coefficient[degree])

def maximal_quality_regions(feasibility, maximum_candidates=12, deadline=None):
    k = len(feasibility.tables)
    if k > maximum_candidates:
        raise ValueError("Exact decision-region construction is restricted to K<=12")
    regions, witnesses = [], []
    for size in range(k, 0, -1):
        for subset in combinations(range(k), size):
            if deadline is not None and time.monotonic() > deadline:
                raise TimeoutError("Decision-region construction exceeded its resource limit")
            if any(set(subset).issubset(r) for r in regions):
                continue
            result = feasibility.solve(subset)
            if result.output_domain != "continuous":
                raise ValueError("Continuous-output HEC comparison requires the same continuous LP for all methods")
            if result.feasible:
                regions.append(frozenset(subset)); witnesses.append(result.prediction)
            elif not result.proven_infeasible:
                raise FloatingPointError("Unresolved LP boundary while enumerating decision regions")
    return regions, witnesses

class HEC:
    """HEC splitting-hypergraph objective (Javdani et al. 2014, Eqs 3--7).

    Equal region-membership hypotheses form subregions; hyperedges are multisets
    of the paper's fixed cardinality. Their weights use original prior masses.
    Small-instance support enumeration evaluates the same polynomial objective
    without materializing every multiset. There is no inherited theorem about
    real continuous candidate conditioning or budget infeasibility.
    """
    implementation_label = "HEC_reference_objective_continuous_quality_regions"
    def __init__(self, task, tables, prior=None, seconds=60.):
        self.task, self.tables = task, np.asarray(tables)
        self.prior = np.ones(len(tables))/len(tables) if prior is None else np.asarray(prior)/np.sum(prior)
        if self.prior.shape!=(len(tables),) or np.any(self.prior<=0.) or not np.isfinite(self.prior).all():
            raise ValueError("HEC requires positive finite prior mass for every possible hypothesis")
        start = time.perf_counter()
        self.feasibility = QualityFeasibility(task, tables, max_lp_variables=2000000)
        self.regions, self.witnesses = maximal_quality_regions(self.feasibility, deadline=time.monotonic()+seconds)
        membership = [tuple(j for j, r in enumerate(self.regions) if h in r) for h in range(len(tables))]
        signatures = sorted(set(membership))
        self.subregions = [tuple(h for h, sig in enumerate(membership) if sig == signature) for signature in signatures]
        self.region_subsets = [frozenset(g for g, hs in enumerate(self.subregions) if hs[0] in r) for r in self.regions]
        overlap = max(map(len, membership), default=0)
        maximum_region = max(map(len, self.region_subsets), default=0)
        self.cardinality = min(overlap, maximum_region) + 1
        self.region_seconds = time.perf_counter()-start
        self.weight_cache = {}
    def weight(self, subset):
        key = tuple(sorted(subset))
        if key in self.weight_cache:
            return self.weight_cache[key]
        surviving = set(subset)
        mass = [sum(self.prior[h] for h in hs if h in surviving) for hs in self.subregions]
        active = [j for j, p in enumerate(mass) if p > 0]
        value = complete_homogeneous([mass[j] for j in active], self.cardinality)
        for size in range(1, min(self.cardinality, len(active))+1):
            for support in combinations(active, size):
                if any(set(support).issubset(region) for region in self.region_subsets):
                    w = np.prod([mass[j] for j in support])
                    value -= w * complete_homogeneous([mass[j] for j in support], self.cardinality-size)
        value = max(0., float(value))
        self.weight_cache[key] = value
        return value
    def choose(self, subset, bought=(), budget=None):
        radius = self.feasibility.solve(subset, bought)
        if radius.feasible:
            return None, radius.prediction
        budget = self.task.budget_cap if budget is None else budget
        current, mass = self.weight(subset), self.prior[list(subset)].sum()
        best, gain = None, -float("inf")
        for u in range(self.task.n_units):
            if u in bought or self.task.unit_costs[u] > budget+1e-9:
                continue
            branches = observation_partitions(self.task, self.tables, subset, u)
            after = sum(self.prior[list(s)].sum()/mass * self.weight(s) for s in branches.values())
            score = (current-after)/self.task.unit_costs[u]
            if score > gain+1e-15:
                best, gain = u, score
        return best, None
