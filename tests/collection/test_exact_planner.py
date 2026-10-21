from functools import lru_cache
from itertools import product
import numpy as np
from collectbench.synthetic import make_instance
from methods.quality_acquisition.exact import ExactPlanner,observation_partitions
from methods.quality_acquisition.feasibility import QualityFeasibility
from methods.quality_acquisition.conflicts import minimal_conflicts

def test_high_order_shared_output_and_conflict():
    task,_,tables,prior,_=make_instance(dict(case="high_order"),3)
    feasibility=QualityFeasibility(task,tables)
    for subset in ((0,1),(0,1,2),(1,2,3)):
        assert feasibility.solve(subset).feasible
    assert feasibility.solve().proven_infeasible
    assert minimal_conflicts(feasibility,range(4))==[(0,1,2,3)]
    assert minimal_conflicts(feasibility,range(4),pairwise_only=True)==[]

def test_hard_budget_changes_first_action():
    limited,_,tables,prior,_=make_instance(dict(case="hard_budget",absolute_budget=2.),2)
    ample,_,_,_,_=make_instance(dict(case="hard_budget",absolute_budget=3.),2)
    a=ExactPlanner(limited,tables,prior).solve()
    b=ExactPlanner(ample,tables,prior).solve()
    assert a.action==1 and b.action==0
    assert a.worst_cost<=2. and b.worst_cost<=3.
    assert np.isclose(a.expected_cost,2.) and np.isclose(b.expected_cost,1.2)

def test_bellman_matches_independent_grid_enumeration():
    task,_,tables,prior,_=make_instance(dict(case="high_order"),7)
    def can_stop(subset):
        for f in product((0.,.5,1.),repeat=3):
            if all(np.mean(np.abs(tables[h]-f))<=1./3.+1e-10 for h in subset): return True
        return False
    @lru_cache(None)
    def visit(subset,bought,budget):
        if can_stop(subset): return 0.
        best=float("inf")
        for u in range(3):
            if u in bought or task.unit_costs[u]>budget: continue
            branches=observation_partitions(task,tables,subset,u)
            value=task.unit_costs[u]
            for b in branches.values():
                value+=prior[list(b)].sum()/prior[list(subset)].sum()*visit(b,tuple(sorted((*bought,u))),budget-task.unit_costs[u])
            best=min(best,value)
        return best
    independent=visit(tuple(range(4)),(),task.budget_cap)
    for bound in (True,False):
        result=ExactPlanner(task,tables,prior,use_bound=bound).solve()
        assert np.isclose(result.expected_cost,independent)
