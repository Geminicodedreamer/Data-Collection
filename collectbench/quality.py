import numpy as np

def deliver(prediction, state, task):
    p = np.asarray(prediction, dtype=float).reshape(-1).copy()
    if p.shape != (task.n_entries,) or not np.all(np.isfinite(p)):
        raise FloatingPointError("A complete finite target prediction is required")
    if task.bounds is not None:
        p = np.clip(p, *task.bounds)
    p[state.mask] = state.values[state.mask]
    return p

def entry_losses(prediction, reference, task):
    error = np.abs(np.asarray(prediction) - np.asarray(reference)) / task.scales
    return (error > task.quality_contract.tolerance).astype(float) if task.quality_contract.loss == "exceedance" else error

def evaluate(prediction, reference, task, state):
    p = deliver(prediction, state, task)
    loss = entry_losses(p, reference, task)
    groups = {g.name: float(loss[g.entries].mean()) for g in task.quality_contract.groups}
    rho = max(groups[g.name] / g.epsilon for g in task.quality_contract.groups)
    absolute = np.abs(p - reference)
    normalized = absolute / task.scales
    remaining = ~state.mask
    return dict(group_losses=groups, rho=float(rho), true_quality_pass=bool(rho <= 1. + 1e-10),
                fixed_nmae=float(normalized.mean()), remaining_nmae=float(normalized[remaining].mean()) if remaining.any() else None,
                remaining_mae=float(absolute[remaining].mean()) if remaining.any() else None,
                column_mae={str(c): float(absolute[task.columns == c].mean()) for c in np.unique(task.columns)},
                mse=float(np.square(p - reference).mean()))
