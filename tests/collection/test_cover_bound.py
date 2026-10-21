from dataclasses import replace
from itertools import combinations
import numpy as np
from collectbench.synthetic import make_instance
from collectbench.contracts import QualityContract,QualityGroup
from methods.quality_acquisition.exact import ExactPlanner
from methods.quality_acquisition.feasibility import QualityFeasibility
from methods.quality_acquisition.conflicts import minimal_conflicts
from methods.quality_acquisition.cover_bound import conditional_cover_bound

def test_all_subsets_bound_below_optimum():
    task,_,tables,prior,_=make_instance(dict(case="high_order"),8)
    f=QualityFeasibility(task,tables)
    for size in range(1,5):
        for subset in combinations(range(4),size):
            conflicts=minimal_conflicts(f,subset)
            lower=conditional_cover_bound(task,tables,subset,conflicts,prior)
            optimal=ExactPlanner(task,tables,prior,use_bound=False).solve(subset)
            assert lower.safe_for_pruning
            assert lower.expected<=optimal.expected_cost+1e-7
            assert lower.dual_residual<=1e-8

def test_true_hypothesis_outside_conflict_is_handled():
    task,_,_,_,_=make_instance(dict(case="hard_budget",absolute_budget=3.),0)
    task=replace(task,unit_costs=np.array([10.,1.]),budget_cap=11.,quality_contract=QualityContract((QualityGroup("global",np.arange(2),.1),)))
    tables=np.array([[0.,0.],[1.,0.],[0.,1.]])
    lower=conditional_cover_bound(task,tables,(0,1,2),[(0,1)],np.ones(3)/3)
    assert np.isclose(lower.conditional[2],1.,atol=1e-6)
    unsafe=conditional_cover_bound(task,tables,(0,1,2),[(0,1)],np.ones(3)/3,assumptions="soft_weights")
    assert not unsafe.safe_for_pruning and unsafe.expected==0.
