"""Offline-only evaluation. No symbol from this module is passed to a policy."""
from pathlib import Path
import numpy as np
from .quality import evaluate
from .utils import read_json, atomic_json, array_hash

def evaluate_delivery(task, reference, prediction, state, run_dir, provenance, query_specs=None):
    result = evaluate(prediction, reference, task, state)
    result.update(prediction_hash=array_hash(prediction), target_hash=array_hash(task.target_ids),
                  reference_hash=array_hash(reference), independent_unit=provenance["independent_unit"])
    path = Path(run_dir)
    trajectory = []
    for file in sorted((path/"snapshots").glob("*.npz")):
        with np.load(file, allow_pickle=False) as saved:
            from .contracts import ObservedState
            observed = ObservedState(saved["observed_values"], saved["purchased"], float(saved["cost"]), int(saved["version"]))
            metric = evaluate(saved["prediction"], reference, task, observed)
            trajectory.append(dict(snapshot=file.name, cost=observed.cost_total,
                                   fixed_nmae=metric["fixed_nmae"], remaining_nmae=metric["remaining_nmae"],
                                   rho=metric["rho"], true_quality_pass=metric["true_quality_pass"]))
    result["trajectory"] = trajectory
    result["first_true_quality_cost_offline_only"] = next((x["cost"] for x in trajectory if x["true_quality_pass"]), None)
    result["queries"] = evaluate_queries(task, reference, prediction, query_specs or [])
    atomic_json(path/"analysis.json", result)
    return result

def evaluate_queries(task, reference, prediction, specs):
    groups = {g.name: g.entries for g in task.quality_contract.groups}
    results = []
    for spec in specs:
        ids = groups[spec.get("group", "global")]
        if "column" in spec:
            ids = ids[task.columns[ids] == int(spec["column"])]
        if not len(ids):
            results.append(dict(query=spec, status="empty", error=None)); continue
        if spec["op"] in ("AVG", "SUM") and len(np.unique(task.columns[ids])) > 1 and not spec.get("compatible_units", False):
            raise ValueError("Query combines columns without a declared common physical unit")
        def apply(x):
            if spec["op"] == "AVG": return float(np.mean(x))
            if spec["op"] == "SUM": return float(np.sum(x))
            if spec["op"] == "COUNT": return int(np.count_nonzero(x > spec["threshold"]))
            raise ValueError("Unsupported frozen query operator")
        truth, estimate = apply(reference[ids]), apply(prediction[ids])
        results.append(dict(query=spec, status="evaluated", truth=truth, estimate=estimate,
                            error=abs(estimate-truth), target_entries=len(ids)))
    return results
