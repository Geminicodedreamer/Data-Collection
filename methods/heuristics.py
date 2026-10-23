from __future__ import annotations
import numpy as np
from collectbench.contracts import Action
from .quality_acquisition.feasibility import QualityFeasibility
from .quality_acquisition.approximate import LookaheadPlanner
from .quality_acquisition.exact import observation_partitions

METHODS = ("random", "cheap", "stratified", "variance", "disagreement", "expected_error", "myopic_quality",
           "quality_acquisition", "matrix_uniform_allocation", "global_only", "unique_candidate", "fixed_tile", "ignore_costs", "no_audit", "pairwise_conflicts", "no_cover_bound")

class SharedModelPolicy:
    supports_anytime = True
    supports_external_observations = True
    budget_dependent = False
    requires_training = True
    supports_heterogeneous_costs = True
    implementation_label = "shared_model_acquisition"
    def __init__(self, method, config, rng):
        if method not in METHODS:
            raise ValueError(f"Unknown policy {method}")
        self.method, self.config, self.rng = method, dict(config), rng
        self.metadata = {}
        if method=="matrix_uniform_allocation":
            self.implementation_label="uniform-within-matrix model-bound allocation adaptation"
    def reset(self, task, observed_state):
        self.task = task
        self.order = self.rng.permutation(task.n_units)
        self.rank = np.argsort(self.order)
    def next_action(self, state, remaining_budget, tables, mode="fixed_quality"):
        task = self.task
        feasibility = QualityFeasibility(task, tables)
        self.last_timings={}
        subset = tuple(range(len(tables)))
        bought = tuple(np.flatnonzero(state.purchased))
        radius = feasibility.solve(subset, bought)
        self.prediction = radius.prediction
        self.metadata = dict(gamma=radius.gamma, output_domain=radius.output_domain, safe_bound=False)
        if mode == "fixed_quality" and radius.feasible and (self.method != "unique_candidate" or len(np.unique(tables, axis=0)) == 1):
            return Action("freeze_for_audit", reason="common_model_quality_output")
        available = np.flatnonzero(~state.purchased & (task.unit_costs <= remaining_budget+1e-9))
        if not len(available):
            return Action("stop", reason="budget_exhausted")
        if self.method in ("quality_acquisition", "global_only", "ignore_costs", "no_audit", "pairwise_conflicts", "no_cover_bound"):
            planner = LookaheadPlanner(task, tables, depth=self.config.get("lookahead_depth", 2),
                       action_limit=self.config.get("action_limit", 12), seconds=self.config.get("planner_seconds", 5.),
                       ignore_costs=self.method == "ignore_costs", use_cover=self.method != "no_cover_bound",
                       pairwise_only=self.method == "pairwise_conflicts")
            unit, radius, self.metadata = planner.choose(state, remaining_budget)
            self.last_timings=dict(planner.phase_times)
            for phase,seconds in planner.feasibility.phase_times.items(): self.last_timings[phase]=self.last_timings.get(phase,0.)+seconds
            if unit is None:
                # Fixed-budget tasks continue sampling past a model-compatible state.
                unit = int(available[np.argmin(task.unit_costs[available])])
        elif self.method=="matrix_uniform_allocation":
            if not np.all(task.unit_costs==task.unit_costs[0]):
                raise ValueError("Uniform-within-matrix adaptation requires unit costs")
            partitions=int(self.config.get("matrix_partitions",4))
            matrix=np.minimum(partitions-1,(task.coordinates[:,1]*partitions).astype(int))
            scores=[]
            for j in range(partitions):
                units=available[matrix[available]==j]
                entries=np.flatnonzero(matrix[task.unit_of_entry]==j)
                if not len(units): scores.append(-1.);continue
                radius=float(np.max(np.mean(np.abs(tables[:,entries]-self.prediction[entries])/task.scales[entries],axis=1)))
                # Candidate-model proxy; this adaptation does not claim MALocate's honest confidence sets.
                scores.append(len(entries)*radius)
            selected=int(np.argmax(scores))
            unit=int(self.rng.choice(available[matrix[available]==selected]))
        elif self.method == "cheap":
            unit = min(available, key=lambda u: (task.unit_costs[u], u))
        elif self.method == "random":
            unit = available[np.argmin(self.rank[available])]
        elif self.method == "fixed_tile":
            bins = int(self.config.get("tile_partitions", 4))
            tile = np.minimum(bins-1, (task.coordinates[:, 1]*bins).astype(int))
            full_quota = np.bincount(tile, weights=task.unit_costs, minlength=bins)
            caps = full_quota*task.budget_cap/task.cost_full
            spent = np.bincount(tile[state.purchased], weights=task.unit_costs[state.purchased], minlength=bins)
            legal = np.array([u for u in available if spent[tile[u]]+task.unit_costs[u] <= caps[tile[u]]+1e-9], int)
            if not len(legal):
                return Action("stop", reason="fixed_tile_quota_exhausted")
            unit = legal[np.argmin(self.rank[legal])]
        elif self.method == "stratified":
            groups = task.quality_contract.groups
            coverage = [float(state.mask[g.entries].mean()) for g in groups]
            g = groups[int(np.argmin(coverage))]
            eligible = np.intersect1d(available, task.unit_of_entry[g.entries])
            if not len(eligible):
                eligible = available
            unit = eligible[np.argmin(self.rank[eligible])]
        else:
            normalized = tables/task.scales
            variance = np.var(normalized, axis=0)
            if self.method == "disagreement":
                variance = np.ptp(normalized, axis=0)
            scores = np.bincount(task.unit_of_entry, weights=variance, minlength=task.n_units)/task.unit_costs
            if self.method in ("myopic_quality", "expected_error", "unique_candidate"):
                action_ids = available[np.argsort(-scores[available], kind="stable")[:int(self.config.get("action_limit", 12))]]
                for u in action_ids:
                    after = tuple(sorted((*bought, int(u))))
                    branches = observation_partitions(task, tables, subset, int(u))
                    if self.method == "unique_candidate":
                        improvement = len(subset)-sum(len(b)**2/len(subset) for b in branches.values())
                    elif self.method == "myopic_quality":
                        improvement = radius.gamma-sum(len(b)/len(subset)*feasibility.solve(b, after).gamma for b in branches.values())
                    else:
                        before = np.mean(np.abs(tables-self.prediction)/task.scales)
                        after_error = 0.
                        for b in branches.values():
                            p = feasibility.solve(b, after).prediction
                            after_error += len(b)/len(subset)*np.mean(np.abs(tables[list(b)]-p)/task.scales)
                        improvement = before-after_error
                    scores[u] = improvement/task.unit_costs[u]
                unit = int(action_ids[np.argmax(scores[action_ids])])
            else:
                unit = int(available[np.argmax(scores[available])])
        # Additional units in an open-loop batch use the same publicly computed
        # quality-weighted disagreement, with no unseen values or free refitting.
        batch = [int(unit)]
        budget = remaining_budget-task.unit_costs[unit]
        batch_size = max(int(self.config.get("batch_size", 1)),int(np.ceil(float(self.config.get("batch_fraction",0.))*task.n_units)))
        if batch_size < 1: raise ValueError("Positive batch size required")
        if batch_size>1:
            entry_priority = np.zeros(task.n_entries)
            for g in task.quality_contract.groups:
                entry_priority[g.entries] += 1./(len(g.entries)*g.epsilon)
            variance = np.var(tables/task.scales, axis=0)*entry_priority
            score = np.bincount(task.unit_of_entry, weights=variance, minlength=task.n_units)/task.unit_costs
            order = sorted(available, key=(lambda u:(self.rank[u],u)) if self.method=="random" else
                           (lambda u:(task.unit_costs[u],u)) if self.method=="cheap" else (lambda u:(-score[u],u)))
            if self.method=="matrix_uniform_allocation": order=self.rng.permutation(available[matrix[available]==selected])
            for u in order:
                if u in batch or task.unit_costs[u]>budget+1e-9: continue
                if self.method=="fixed_tile" and spent[tile[u]]+sum(task.unit_costs[b] for b in batch if tile[b]==tile[u])+task.unit_costs[u]>caps[tile[u]]+1e-9: continue
                batch.append(int(u)); budget-=task.unit_costs[u]
                if len(batch)>=batch_size: break
        for phase,seconds in feasibility.phase_times.items(): self.last_timings[phase]=self.last_timings.get(phase,0.)+seconds
        self.metadata["batch_design"] = "open_loop_quality_weighted_disagreement" if batch_size>1 else "single_unit"
        return Action("acquire", tuple(batch))
    def observe(self, result):
        return None
    def snapshot(self):
        return dict(rng=self.rng.bit_generator.state, order=self.order.tolist())
    def restore(self, snapshot):
        self.rng.bit_generator.state = snapshot["rng"]
        self.order = np.asarray(snapshot["order"], int)
        self.rank = np.argsort(self.order)
