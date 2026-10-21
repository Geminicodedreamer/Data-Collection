from __future__ import annotations
from dataclasses import dataclass
import numpy as np
import time
from scipy import sparse
from scipy.optimize import linprog

@dataclass
class FeasibilityResult:
    prediction: np.ndarray
    gamma: float
    lower: float
    status: str
    output_domain: str
    residual: float
    @property
    def feasible(self):
        return self.gamma <= 1. + 1e-10
    @property
    def proven_infeasible(self):
        return self.lower > 1. + 1e-8

class QualityFeasibility:
    """Minimax group L1 radius, with a checked primal and conservative dual bound.

    Large problems use an explicitly labelled finite output pool. Its failed
    feasibility check is never treated as a proof about continuous outputs.
    """
    def __init__(self, task, tables, output_pool=None, max_lp_variables=200000, solver_seconds=30.):
        self.task = task
        self.tables = np.asarray(tables, float)
        if self.tables.ndim != 2 or self.tables.shape[1] != task.n_entries or not np.isfinite(self.tables).all():
            raise ValueError("Invalid finite candidate tables")
        if task.bounds is not None and (np.any(self.tables<task.bounds[0]) or np.any(self.tables>task.bounds[1])):
            raise ValueError("Candidate tables violate the known deployment domain")
        if task.quality_contract.loss != "nmae":
            # The exact L1 LP does not solve a nonconvex exceedance contract.
            if output_pool is None:
                output_pool = self.tables.copy()
        self.pool = None if output_pool is None else np.asarray(output_pool, float)
        if self.pool is not None and (self.pool.ndim != 2 or self.pool.shape[1] != task.n_entries or not np.isfinite(self.pool).all()):
            raise ValueError("Invalid common finite output pool")
        self.limit = max_lp_variables
        self.seconds = solver_seconds
        self.cache = {}
        self.phase_times={"quality_lp_seconds":0.,"output_pool_seconds":0.}
    def radius(self, prediction, subset):
        h = self.tables[list(subset)]
        error = np.abs(h - prediction[None, :]) / self.task.scales
        if self.task.quality_contract.loss == "exceedance":
            error = (error > self.task.quality_contract.tolerance).astype(float)
        return max(float(error[:, g.entries].mean(axis=1).max()) / g.epsilon
                   for g in self.task.quality_contract.groups)
    def solve(self, subset=None, bought=()):
        subset = tuple(range(len(self.tables))) if subset is None else tuple(sorted(subset))
        bought = tuple(sorted(bought))
        if not subset:
            raise ValueError("Empty candidate model")
        key = (subset, bought)
        if key in self.cache:
            return self.cache[key]
        begin=time.perf_counter()
        h = self.tables[list(subset)]
        observed = np.isin(self.task.unit_of_entry, bought)
        if observed.any() and not np.all(h[:, observed] == h[0, observed]):
            raise ValueError("Candidate state disagrees on purchased exact observations")
        k, m = h.shape
        if self.pool is not None or m * (k + 1) + 1 > self.limit:
            pool = self.pool if self.pool is not None else np.concatenate([h, h.mean(axis=0, keepdims=True), np.median(h, axis=0, keepdims=True)])
            best, radius = None, float("inf")
            for row in pool:
                p = row.copy()
                if self.task.bounds is not None:
                    p = np.clip(p, *self.task.bounds)
                p[observed] = h[0, observed]
                r = self.radius(p, subset)
                if r < radius:
                    best, radius = p, r
            domain = "finite_pool" if self.pool is not None else "continuous_upper_bound_pool_fallback"
            result = FeasibilityResult(best, radius, radius if self.pool is not None else 0.,
                                       "pool_enumerated", domain, 0.)
        else:
            result = self._lp(h, subset, observed)
        self.phase_times["quality_lp_seconds" if result.output_domain=="continuous" else "output_pool_seconds"]+=time.perf_counter()-begin
        self.cache[key] = result
        return result
    def _lp(self, h, subset, observed):
        k, m = h.shape
        normalized = h / self.task.scales
        origin = normalized.min(axis=0)
        width = normalized.max(axis=0) - origin
        centered = normalized - origin
        d = np.arange(k*m).reshape(k, m) + m
        f = np.tile(np.arange(m), k)
        aux = d.ravel()
        identity = sparse.csr_matrix((np.ones(k*m), (np.arange(k*m), f)), shape=(k*m, m))
        eye = sparse.eye(k*m, format="csr")
        zero = sparse.csr_matrix((k*m, 1))
        blocks = [sparse.hstack([identity, -eye, zero]), sparse.hstack([-identity, -eye, zero])]
        rhs = [centered.ravel(), -centered.ravel()]
        row, col, val, b = [], [], [], []
        for j in range(k):
            for g in self.task.quality_contract.groups:
                r = len(b)
                row.extend([r]*len(g.entries)); col.extend(d[j, g.entries]); val.extend([1./len(g.entries)]*len(g.entries))
                row.append(r); col.append(m+k*m); val.append(-g.epsilon)
                b.append(0.)
        blocks.append(sparse.csr_matrix((val, (row, col)), shape=(len(b), m+k*m+1)))
        rhs.append(np.asarray(b))
        upper_f = sparse.hstack([sparse.eye(m), sparse.csr_matrix((m, k*m+1))])
        blocks.append(upper_f); rhs.append(width)
        if observed.any():
            ids = np.flatnonzero(observed)
            fixed = upper_f.tocsr()[ids]
            blocks.extend([fixed, -fixed]); rhs.extend([centered[0, ids], -centered[0, ids]])
        A = sparse.vstack(blocks, format="csr"); b = np.concatenate(rhs)
        c = np.zeros(m+k*m+1); c[-1] = 1.
        solved = linprog(c, A_ub=A, b_ub=b, bounds=(0., None), method="highs",
                         options={"time_limit": self.seconds})
        if not solved.success:
            raise RuntimeError(f"Quality LP did not return an optimum: {solved.message}")
        prediction = (origin + solved.x[:m]) * self.task.scales
        prediction[observed] = h[0, observed]
        gamma = self.radius(prediction, subset)
        primal_residual = max(0., float(np.max(A @ solved.x - b)))
        if not np.isfinite(gamma) or primal_residual > 1e-6:
            raise FloatingPointError("Quality LP primal constraints are not satisfied")
        # All variables at an optimal canonical solution have these finite bounds.
        # Compensating stationarity errors avoids using a primal LP value as a lower bound.
        gamma_upper = self.radius((h.min(axis=0)+h.max(axis=0))/2., subset)
        variable_upper = np.concatenate([width, np.tile(width, k), [gamma_upper + 1e-7]])
        y = np.minimum(np.asarray(solved.ineqlin.marginals), 0.)
        violation = np.maximum(np.asarray(A.T @ y).ravel()-c, 0.)
        lower = float(b @ y - violation @ variable_upper)
        lower = max(0., lower - 1e-8 * (1. + abs(lower) + np.linalg.norm(y, 1)))
        return FeasibilityResult(prediction, gamma, min(gamma, lower), "lp_optimal_checked",
                                 "continuous", primal_residual)
