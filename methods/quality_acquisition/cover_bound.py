from dataclasses import dataclass
import numpy as np
from scipy.optimize import linprog

@dataclass
class CoverBound:
    expected: float
    worst_case: float
    conditional: dict
    safe_for_pruning: bool
    label: str
    dual_residual: float = 0.

def conditional_cover_bound(task, tables, subset, conflicts, prior, bought=(), assumptions="deterministic_exact", output_domain="continuous"):
    if assumptions != "deterministic_exact" or output_domain != "continuous":
        return CoverBound(0., 0., {}, False, "heuristic_model_no_safe_bound")
    available = np.array([u for u in range(task.n_units) if u not in bought], int)
    conditional, max_residual = {}, 0.
    for h in subset:
        constraints = []
        for conflict in conflicts:
            # h need not belong to the conflict. Any member distinguished from
            # h can be removed; restricting to internal conflict differences is wrong.
            different = np.any(tables[list(conflict)] != tables[h], axis=0)
            distinguish = np.zeros(task.n_units, bool)
            distinguish[np.unique(task.unit_of_entry[different])] = True
            constraints.append(distinguish[available].astype(float))
        if not constraints:
            conditional[h] = 0.
            continue
        A = np.asarray(constraints)
        if np.any(A.sum(axis=1) == 0):
            conditional[h] = float("inf")
            continue
        cost = task.unit_costs[available]
        result = linprog(cost, A_ub=-A, b_ub=-np.ones(len(A)), bounds=(0., None), method="highs")
        if not result.success:
            # Solver failure must weaken the bound, never prune a feasible policy.
            conditional[h] = 0.
            continue
        dual = np.maximum(-result.ineqlin.marginals, 0.)
        loads = A.T @ dual
        scale = min(1., float(np.min(cost / np.maximum(loads, 1e-300))))
        dual *= max(0., scale * (1.-1e-10))
        residual = max(0., float(np.max(A.T @ dual - cost)))
        max_residual = max(max_residual, residual)
        conditional[h] = max(0., float(dual.sum()) - 1e-9) if residual <= 1e-8 else 0.
    mass = float(np.sum(prior[list(subset)]))
    expected = sum(prior[h] / mass * conditional[h] for h in subset)
    return CoverBound(float(expected), max(conditional.values(), default=0.), conditional,
                      True, "checked_conditional_cover_dual", max_residual)
