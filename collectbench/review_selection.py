"""Same-quota selection controls and exact-count, paid-only action replay."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
import numpy as np

from .acquisition_diagnostics import asts_tiles
from .asts_jar import ranked_completion
from .contracts import ObservedState
from .legacy_runtime.data import allocate_budget
from .oracle import ObservationOracle
from .quality import deliver, evaluate
from .selection_value_diagnostics import error_decomposition
from .selection_value_probes import evaluate_actions, verify_probe
from .utils import array_hash, atomic_json, digest, file_hash, read_json, seed_for


def tile_candidates(task, state, layout):
    if not np.all(task.unit_costs == task.unit_costs[0]):
        raise ValueError("Registered quota controls require equal report prices")
    groups = []
    for _, mapping in asts_tiles(task, layout):
        ids = np.asarray(mapping, int)
        ids = ids[ids >= 0]
        groups.append(ids[~state.purchased[ids]])
    ids = np.concatenate(groups)
    if len(np.unique(ids)) != len(ids) or set(ids) != set(np.flatnonzero(~state.purchased)):
        raise ValueError("Tile partition must cover every available report exactly once")
    return groups


def quota_order(task, state, layout, seed):
    """Uniform within each tile, with EXACTLY the native final tile quotas."""
    groups = tile_candidates(task, state, layout)
    total = min(sum(map(len, groups)), int(np.floor((task.budget_cap-state.cost_total+1e-9)/task.unit_costs[0])))
    quotas = allocate_budget([len(ids) for ids in groups], total)
    rng = np.random.default_rng(seed)
    order = [int(u) for ids, q in zip(groups, quotas) for u in rng.permutation(ids)[:q]]
    return order, quotas


def batch_cap(task, config):
    policy = config.get("policy", {})
    return max(1, int(policy.get("batch_size", 1)), int(np.ceil(float(policy.get("batch_fraction", 0))*task.n_units)))


def evaluate_order(task, reference, model, order, batch_size, directory, identity):
    """Seal the complete purchase order before touching the evaluator reference."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    order = list(map(int, order))
    if (task.initial_units or len(order) != len(set(order)) or set(order)-set(range(task.n_units))
            or sum(task.unit_costs[order]) > task.budget_cap+1e-8):
        raise ValueError("Invalid registered fixed order")
    if len(order) != min(task.n_units, int(np.floor((task.budget_cap+1e-9)/task.unit_costs[0]))):
        raise ValueError("Fixed order must exhaust the affordable budget")
    plan = dict(identity=identity, order=order, batch_size=batch_size,
        boundary="complete order sealed before evaluator reference is used")
    atomic_json(directory/"plan.json", plan)
    oracle = ObservationOracle(task, reference)
    predictions, masks, purchased, costs, rows = [], [], [], [], []
    for offset in range(0, len(order)+batch_size, batch_size):
        if offset:
            oracle.acquire(np.array(order[offset-batch_size:offset], int))
        state = oracle.state()
        prediction = deliver(model.infer(task, state).prediction, state, task)
        parts = error_decomposition(task, reference, predictions[-1], prediction, masks[-1], state.mask) if predictions else {}
        rows.append(dict(step=len(rows), cost_total=state.cost_total, count=int(state.purchased.sum()),
            **evaluate(prediction, reference, task, state), **parts))
        predictions.append(prediction); masks.append(state.mask); purchased.append(state.purchased); costs.append(state.cost_total)
        if state.purchased.sum() == len(order):
            break
    initial_errors = np.abs(predictions[0]-reference)/task.scales
    result = dict(identity=identity, plan_hash=file_hash(directory/"plan.json"), rows=rows,
        payments=oracle.ledger, mask_hash=array_hash(purchased[-1]), prediction_hash=array_hash(predictions[-1]),
        initial_selected_difficulty=float(initial_errors[masks[-1]].sum()/task.n_entries),
        cumulative_direct_removal=sum(r.get("direct_removal",0.) for r in rows),
        cumulative_remaining_change=sum(r.get("remaining_change",0.) for r in rows))
    np.savez_compressed(directory/"evidence.npz", reference=reference, scales=task.scales,
        predictions=predictions, masks=masks, purchased=purchased, costs=costs,
        unit_costs=task.unit_costs, unit_of_entry=task.unit_of_entry)
    result["evidence_hash"] = file_hash(directory/"evidence.npz")
    atomic_json(directory/"result.json", result)
    verify_order(directory)
    return result


def verify_order(directory):
    directory=Path(directory); row=read_json(directory/"result.json"); plan=read_json(directory/"plan.json")
    if file_hash(directory/"evidence.npz")!=row["evidence_hash"] or file_hash(directory/"plan.json")!=row["plan_hash"]:
        raise ValueError("Changed order or prediction evidence")
    with np.load(directory/"evidence.npz",allow_pickle=False) as a:
        p,m,b=a["predictions"],a["masks"],a["purchased"]
        if not np.isfinite(p).all() or not np.array_equal(m,b[:,a["unit_of_entry"]]):
            raise ValueError("Invalid mask/prediction evidence")
        if not np.array_equal(p[m],np.broadcast_to(a["reference"],p.shape)[m]):
            raise ValueError("Paid values not preserved")
        if not np.allclose(a["costs"],b@a["unit_costs"],rtol=0,atol=1e-8):
            raise ValueError("Ledger/mask expense mismatch")
        if sorted(x["unit"] for x in row["payments"])!=np.flatnonzero(b[-1]).tolist():
            raise ValueError("Ledger differs from paid set")
        if len(row["rows"]) != len(p):
            raise ValueError("Trajectory row count differs from evidence")
        error=np.abs(p-a["reference"])/a["scales"]
        direct=remaining=0.
        for i,r in enumerate(row["rows"]):
            expected=np.zeros(b.shape[1],bool);expected[plan["order"][:min(i*plan["batch_size"],len(plan["order"]))]]=True
            if not np.array_equal(b[i],expected) or not np.isclose(error[i].mean(),r["fixed_nmae"],atol=1e-10):
                raise ValueError("Order/prediction metric mismatch")
            if r["count"] != int(b[i].sum()) or not np.isclose(r["cost_total"],a["costs"][i],atol=1e-10):
                raise ValueError("Reported count or cost differs from evidence")
            if i:
                d=float(error[i-1,m[i]&~m[i-1]].sum()/len(a["reference"]))
                v=float((error[i-1,~m[i]]-error[i,~m[i]]).sum()/len(a["reference"]))
                if not np.isclose(d,r["direct_removal"],atol=1e-10) or not np.isclose(v,r["remaining_change"],atol=1e-10):
                    raise ValueError("Direct/remaining decomposition mismatch")
                direct+=d;remaining+=v
        if not np.isclose(error[0].mean()-error[-1].mean(),direct+remaining,atol=1e-10):
            raise ValueError("Error decomposition does not telescope")
        if not np.isclose(row["initial_selected_difficulty"],error[0,m[-1]].sum()/error.shape[1],atol=1e-10):
            raise ValueError("Initial difficulty mismatch")
        if (not np.isclose(row["cumulative_direct_removal"],direct,atol=1e-10)
                or not np.isclose(row["cumulative_remaining_change"],remaining,atol=1e-10)):
            raise ValueError("Cumulative summary differs from evidence")
    return {"status":"verified"}


def matched_plan(task, state, layout, count, random_repeats, seed):
    """Every batch sees the same paid state; no dense truth parameter exists."""
    available=np.flatnonzero(~state.purchased)
    count=min(count,len(available),int(np.floor((task.budget_cap-state.cost_total+1e-9)/task.unit_costs[0])))
    if count<1: raise ValueError("No affordable matched batch")
    ranked,_,_=ranked_completion(task,state,layout,task.budget_cap-state.cost_total)
    ranked=ranked[:count]
    groups=tile_candidates(task,state,layout)
    quotas=[int(np.isin(ids,ranked).sum()) for ids in groups]
    proposed=[("layout",ranked)]
    for k in range(random_repeats):
        rng=np.random.default_rng(seed_for(seed,"quota",k))
        proposed.append((f"quota_random_{k}",np.array([u for ids,q in zip(groups,quotas) for u in rng.permutation(ids)[:q]],int)))
        rng=np.random.default_rng(seed_for(seed,"uniform",k))
        proposed.append((f"random_{k}",rng.permutation(available)[:count]))
    actions=[]
    for name,units in proposed:
        if len(units)!=count or len(set(units))!=count or state.purchased[units].any():
            raise ValueError("Unequal or invalid matched batch")
        actions.append(dict(selector=name,arm=name,status="planned",units=units.tolist(),
            action_id=digest(sorted(map(int,units)))[:20],cost=float(task.unit_costs[units].sum()),
            policy_metadata=dict(tile_counts=[int(np.isin(ids,units).sum()) for ids in groups])))
    return dict(state_hash=state.hash,mask_hash=array_hash(state.purchased),observed_values_hash=array_hash(state.values),
        cost_before=state.cost_total,expected_batch_count=count,expected_batch_cost=float(count*task.unit_costs[0]),
        actions=actions,selection_boundary="paid_state_only; sealed before hidden-return replay")


def replay(task, reference, model, layout, prefix_order, fraction, batch_size, random_repeats, seed, directory, identity):
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    count=min(len(prefix_order),int(np.floor(fraction*task.n_units+1e-9)))
    prefix=list(map(int,prefix_order[:count]))
    atomic_json(directory/"prefix_plan.json",dict(units=prefix,target_fraction=fraction,
        construction="exact report-count prefix of a sealed final order; controlled state, not a saved batch boundary"))
    oracle=ObservationOracle(task,reference)
    if prefix: oracle.acquire(np.array(prefix,int))
    paid=oracle.state()
    state=ObservedState(paid.values,paid.purchased,paid.cost_total,paid.version)
    plan=matched_plan(task,state,layout,batch_size,random_repeats,seed)
    atomic_json(directory/"plan.json",plan)
    evaluated,evidence=evaluate_actions(task,state,reference,model,plan)
    membership=np.zeros((len(task.quality_contract.groups),task.n_entries),bool)
    for i,g in enumerate(task.quality_contract.groups):membership[i,g.entries]=True
    np.savez_compressed(directory/"evidence.npz",**evidence,state_values=state.values,state_purchased=state.purchased,
        reference=reference,scales=task.scales,unit_costs=task.unit_costs,unit_of_entry=task.unit_of_entry,
        columns=task.columns,group_membership=membership,group_epsilons=[g.epsilon for g in task.quality_contract.groups])
    result=dict(schema="selection-value-probes-v1",identity=identity,state_id=directory.name,memberships=[],
        state_hash=state.hash,cost_before=state.cost_total,actual_fraction=state.cost_total/task.cost_full,
        actual_report_count=count,target_fraction=fraction,status="completed" if all(x["status"]=="completed" for x in evaluated["actions"]) else "failed",
        before=evaluated["before"],actions=evaluated["actions"],group_names=[g.name for g in task.quality_contract.groups],
        loss=task.quality_contract.loss,tolerance=task.quality_contract.tolerance,bounds=task.bounds,budget_cap=task.budget_cap,
        initial_state_version=state.version,plan_file="plan.json",plan_hash=file_hash(directory/"plan.json"),
        evidence_file="evidence.npz",evidence_hash=file_hash(directory/"evidence.npz"))
    atomic_json(directory/"result.json",result)
    verify_probe(directory)
    return result
