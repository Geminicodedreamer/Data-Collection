from __future__ import annotations
from dataclasses import replace
import numpy as np
from .contracts import TaskSpec, QualityContract, QualityGroup, Action
from .utils import digest, seed_for
from methods.quality_acquisition.feasibility import QualityFeasibility
from methods.quality_acquisition.exact import ExactPlanner, observation_partitions
from methods.quality_acquisition.approximate import LookaheadPlanner
from methods.hec_adapter import HEC

class FinitePolicy:
    implementation_label = "deterministic-finite-model controlled comparison"
    def __init__(self, task, tables, prior, method, config, rng):
        self.task, self.tables, self.method, self.config, self.rng = task, np.asarray(tables), method, config, rng
        self.prior = np.asarray(prior, float)
        self.subset = tuple(range(len(tables)))
        self.metadata = {}
        self.feasibility = QualityFeasibility(task, tables, max_lp_variables=2000000)
        self.exact = None
        if method in ("exact", "exact_no_bound", "exact_pairwise", "unique_candidate"):
            self.exact = ExactPlanner(task, tables, self.prior, use_bound=method!="exact_no_bound",
                          seconds=config.get("policy", {}).get("planner_seconds", 60.),
                          max_states=config.get("policy", {}).get("max_states", 100000),
                          pairwise_only=method=="exact_pairwise", unique_stop=method=="unique_candidate")
        self.hec = HEC(task, tables, self.prior, seconds=config.get("policy", {}).get("planner_seconds", 60.)) if method=="hec" else None
    def condition(self, state):
        mask = state.mask
        self.subset = tuple(np.flatnonzero(np.all(self.tables[:, mask]==state.values[mask], axis=1)))
        if not self.subset:
            from methods.quality_acquisition.candidates import CandidateMismatch
            raise CandidateMismatch("No deterministic hypothesis matches paid readings")
        return self.tables[list(self.subset)], dict(assumptions="deterministic_exact", remaining_candidates=len(self.subset))
    def next_action(self, state, remaining_budget, tables, mode="fixed_quality"):
        bought = tuple(np.flatnonzero(state.purchased))
        radius = self.feasibility.solve(self.subset, bought)
        self.prediction = radius.prediction
        self.metadata = dict(gamma=radius.gamma, output_domain=radius.output_domain)
        if radius.feasible and mode=="fixed_quality" and (self.method!="unique_candidate" or len(self.subset)==1):
            return Action("freeze_for_audit", reason="finite_model_common_output")
        available = np.flatnonzero(~state.purchased & (self.task.unit_costs <= remaining_budget+1e-9))
        if not len(available):
            return Action("stop", reason="budget_exhausted")
        if self.exact is not None and mode=="fixed_quality":
            plan = self.exact.solve(self.subset, bought, remaining_budget)
            self.metadata.update(status=plan.status, expected_cost=plan.expected_cost if np.isfinite(plan.expected_cost) else None,
                                 worst_cost=plan.worst_cost if np.isfinite(plan.worst_cost) else None,
                                 lower_bound=plan.lower_bound if np.isfinite(plan.lower_bound) else None, states=plan.states,
                                 safe_bound=self.method!="exact_no_bound")
            if plan.action is None:
                return Action("stop", reason="hard_budget_infeasible" if not np.isfinite(plan.expected_cost) else "model_compatible")
            unit = plan.action
        elif self.hec is not None:
            unit, _ = self.hec.choose(self.subset, bought, remaining_budget)
            self.metadata.update(status="hec_reference_objective", region_count=len(self.hec.regions),
                                 hyperedge_cardinality=self.hec.cardinality, region_seconds=self.hec.region_seconds)
            if unit is None: unit = int(available[0])
        elif self.method in ("quality_acquisition", "lookahead"):
            planner = LookaheadPlanner(self.task, tables, self.prior[list(self.subset)],
                         depth=self.config.get("policy", {}).get("lookahead_depth", 2),
                         action_limit=self.config.get("policy", {}).get("action_limit", self.task.n_units),
                         seconds=self.config.get("policy", {}).get("planner_seconds", 30.), assumptions="deterministic_exact")
            unit, _, diagnostics = planner.choose(state, remaining_budget)
            self.metadata.update(diagnostics)
            if unit is None: unit = int(available[0])
        elif self.method=="random":
            unit = int(self.rng.choice(available))
        elif self.method=="cheap":
            unit = int(available[np.argmin(self.task.unit_costs[available])])
        elif self.method=="myopic_quality":
            mass = self.prior[list(self.subset)].sum()
            def score(u):
                after = tuple(sorted((*bought, int(u))))
                branches = observation_partitions(self.task, self.tables, self.subset, int(u))
                expected = sum(self.prior[list(s)].sum()/mass*self.feasibility.solve(s, after).gamma for s in branches.values())
                return (radius.gamma-expected)/self.task.unit_costs[u]
            unit = int(max(available, key=score))
        else:
            variance = np.var(tables/self.task.scales, axis=0)
            scores = np.bincount(self.task.unit_of_entry, weights=variance, minlength=self.task.n_units)/self.task.unit_costs
            unit = int(available[np.argmax(scores[available])])
        return Action("acquire", (int(unit),))
    def observe(self, result):
        pass
    def snapshot(self):
        return dict(rng=self.rng.bit_generator.state, subset=list(self.subset))
    def restore(self, snapshot):
        self.rng.bit_generator.state = snapshot["rng"]
        self.subset = tuple(snapshot["subset"])

def make_instance(config, instance_seed):
    rng = np.random.default_rng(instance_seed)
    kind = config.get("case", "random")
    if kind=="high_order":
        tables = np.array([[0,0,0],[1,1,0],[1,0,1],[0,1,1]], float)
        costs, epsilon = np.ones(3), 1./3.
        prior = np.ones(4)/4
    elif kind=="variance_trap":
        tables = np.array([[0., 0.], [1., .1]])
        costs, epsilon, prior = np.array([2., 1.]), .1, np.array([.5, .5])
    elif kind=="hard_budget":
        tables = np.array([[0., 0.], [1., .5], [1., 1.]])
        costs, epsilon, prior = np.array([1., 2.]), .01, np.array([.9, .05, .05])
    else:
        k, n = int(config.get("candidates", 8)), int(config.get("units", 16))
        levels=int(config.get("levels",3))
        if k<1 or n<1 or levels<2 or np.log(k)>n*np.log(levels)+1e-10:
            raise ValueError("Finite candidates cannot be generated as distinct observable tables")
        tables=rng.integers(0,levels,size=(k,n)).astype(float)
        from .utils import array_hash
        seen=set()
        for row in range(k):
            while array_hash(tables[row]) in seen: tables[row]=rng.integers(0,levels,size=n)
            seen.add(array_hash(tables[row]))
        tables/=levels-1
        costs = rng.uniform(1, config.get("cost_ratio", 5.), n)
        epsilon = float(config.get("epsilon", .15))
        prior = rng.dirichlet(np.ones(k))
    truth_prior=prior.copy()
    bias=float(config.get("prior_bias",0.))
    if not 0.<=bias<=30.: raise ValueError("Prior bias must be between 0 and 30")
    if bias:
        prior=prior*np.exp(np.linspace(bias,0.,len(prior)));prior/=prior.sum()
    if config.get("truth_prior")=="uniform": truth_prior=np.ones(len(prior))/len(prior)
    n, k = tables.shape[1], tables.shape[0]
    groups = [QualityGroup("global", np.arange(n), epsilon)]
    additional=int(config.get("groups",1))-1
    overlap=float(config.get("overlap_fraction",.5))
    if not 0.<=overlap<=1.: raise ValueError("Invalid overlap fraction")
    if additional:
        size=max(1,n//additional)
        core_count=int(round(size*overlap));unique_count=size-core_count
        if core_count+additional*unique_count>n: raise ValueError("Requested nonempty disjoint quality groups exceed the target size")
        common=np.arange(core_count)
        for j in range(additional):
            unique=np.arange(core_count+j*unique_count,core_count+(j+1)*unique_count)
            ids=np.concatenate([common,unique])
            groups.append(QualityGroup(f"overlap_{j}",ids,epsilon))
    true_h = int(rng.choice(k, p=truth_prior))
    if "forced_candidate" in config:
        true_h = int(config["forced_candidate"])
        if not 0<=true_h<k: raise ValueError("Invalid forced finite hypothesis")
    reference = tables[true_h].copy()
    if config.get("truth_shift", 0.):
        reference = np.clip(reference + rng.normal(0., config["truth_shift"], n), 0., 1.)
    cap = float(config.get("absolute_budget", np.sum(costs)*config.get("budget_fraction", 1.)))
    contract = QualityContract(tuple(groups), alpha=config.get("alpha", .05), strict=bool(config.get("strict", False)))
    identity = digest([config, instance_seed])[:16]
    task = TaskSpec(f"synthetic/{kind}/{identity}", "synthetic", "bounded-finite-v1", (n,1),
                     np.arange(n), np.arange(n), costs, np.zeros(n,int), np.zeros(n), np.ones(n),
                     np.column_stack([np.full(n,.5), np.linspace(0,1,n)]), contract, cap,
                     public_metadata=dict(normalization_hash="known_unit_domain", cost_model="simulated", raw_unit_ids=list(range(n)),
                                          grouped_channels=False, unit_shape=[n,1]), bounds=(0.,1.))
    provenance = dict(independent_unit=identity, true_candidate=true_h, instance_seed=instance_seed,
                      tables_hash=digest(tables.tolist()), prior=prior.tolist(),truth_prior=truth_prior.tolist(),
                      overlap_requested=overlap,group_sizes=[len(g.entries) for g in groups])
    return task, reference, tables, prior, provenance
