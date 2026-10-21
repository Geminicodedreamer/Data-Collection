from dataclasses import replace
import numpy as np
import pytest
from collectbench.oracle import ObservationOracle
from collectbench.quality import evaluate,deliver
from collectbench.contracts import QualityGroup,QualityContract

def test_fixed_denominator_and_overlapping_groups(task,truth):
    oracle=ObservationOracle(task,truth)
    prediction=np.zeros(4)
    before=evaluate(prediction,truth,task,oracle.state())
    oracle.acquire(np.array([0,1]))
    after=evaluate(prediction,truth,task,oracle.state())
    assert np.isclose(before["fixed_nmae"],truth.mean())
    assert np.isclose(after["fixed_nmae"],(.6+.9)/4)
    assert np.isclose(after["group_losses"]["overlap"],.6/2)
    assert np.array_equal(deliver(prediction,oracle.state(),task)[:2],truth[:2])

def test_all_purchases_zero_error(task,truth):
    task=replace(task,budget_cap=task.cost_full)
    oracle=ObservationOracle(task,truth); oracle.acquire(np.arange(4))
    result=evaluate(np.full(4,123.),truth,task,oracle.state())
    assert result["fixed_nmae"]==0. and result["rho"]==0.
    assert result["remaining_nmae"] is None

def test_invalid_contracts_fail_before_run(task):
    with pytest.raises(ValueError): QualityGroup("empty",np.array([],int),.1)
    with pytest.raises(ValueError): replace(task,scales=np.zeros(4))
    with pytest.raises(ValueError): replace(task,bounds=None,quality_contract=replace(task.quality_contract,strict=True))
