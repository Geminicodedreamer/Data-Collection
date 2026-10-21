from dataclasses import replace
import numpy as np
import pytest
from collectbench.oracle import ObservationOracle
from collectbench.verification import FrozenVerifier
from collectbench.contracts import QualityContract,QualityGroup

class LastEntry:
    def choice(self,entries): return entries[-1]

def test_loss_is_computed_before_paid_writeback(task):
    task=replace(task,unit_costs=np.ones(4),budget_cap=1.,quality_contract=QualityContract((QualityGroup("global",np.arange(4),.01),),strict=True))
    oracle=ObservationOracle(task,np.ones(4))
    verifier=FrozenVerifier(task,np.zeros(4),oracle.state(),1,LastEntry())
    outcome=verifier.run(oracle,max_draws=2)
    assert verifier.sums[0]==2. and verifier.counts[0]==2
    assert outcome["certificate"] is None
    assert outcome["cache_hits"]==1 and oracle.cost_total==1.
    assert outcome["prediction"][-1]==1.

def test_expensive_draw_is_not_rejected_and_redrawn(task,truth):
    task=replace(task,budget_cap=1.)
    oracle=ObservationOracle(task,truth)
    verifier=FrozenVerifier(task,np.zeros(4),oracle.state(),1,LastEntry())
    outcome=verifier.run(oracle,max_draws=5)
    assert outcome["status"]=="budget_exhausted" and oracle.cost_total==0.
    assert outcome["draws"]==0

def test_versions_share_one_task_error_budget(task,truth):
    oracle=ObservationOracle(task,truth)
    total=sum(FrozenVerifier(task,np.zeros(4),oracle.state(),v,np.random.default_rng(v)).alpha for v in range(1,10000))
    assert total<task.quality_contract.alpha
    v=FrozenVerifier(task,np.zeros(4),oracle.state(),1,np.random.default_rng(1))
    oracle.acquire(np.array([0]))
    assert len(v.residual[0])==4
