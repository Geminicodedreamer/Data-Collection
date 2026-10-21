import numpy as np
import pytest
from collectbench.oracle import ObservationOracle, BudgetExceeded

def test_atomic_costs_cache_and_purpose(task,truth):
    oracle=ObservationOracle(task,truth)
    oracle.acquire(np.array([0,1,1]),"initial")
    assert oracle.cost_total==3.
    oracle.acquire(np.array([1]),"audit")
    assert oracle.cost_total==3.
    assert oracle.costs_by_purpose()==dict(cost_initial=3.,cost_acquisition=0.,cost_audit=0.)
    state=oracle.state()
    with pytest.raises(BudgetExceeded): oracle.acquire(np.array([2,3]))
    assert oracle.state().hash==state.hash
    assert np.isnan(oracle.state().values[2:]).all()
    with pytest.raises(ValueError): oracle.acquire(np.array([-1]))
    with pytest.raises(ValueError): oracle.acquire(np.array([4]))
    with pytest.raises(ValueError): oracle.acquire(np.array([1.2]))

def test_restart_does_not_double_charge(task,truth):
    first=ObservationOracle(task,truth); first.acquire(np.array([1,2]),"audit")
    second=ObservationOracle(task,truth); second.restore(first.snapshot())
    second.acquire(np.array([1,2]),"acquisition")
    assert second.cost_total==5.
    assert len(second.ledger)==2 and len(second.uses)==2
