import numpy as np
import pytest
from methods.baseline_adapters.native import CAPABILITIES
from collectbench.oracle import ObservationOracle

def test_capabilities_do_not_invent_anytime_outputs():
    assert set(CAPABILITIES)=={"pga_dps","physense","dspo","sgp_aipp","asts"}
    assert not CAPABILITIES["dspo"].supports_anytime
    assert CAPABILITIES["dspo"].budget_dependent
    assert CAPABILITIES["sgp_aipp"].native_rounds
    assert not CAPABILITIES["asts"].supports_heterogeneous_costs

def test_non_nested_stage_union_is_paid(task,truth):
    oracle=ObservationOracle(task,truth)
    oracle.acquire(np.array([0,1]))
    oracle.acquire(np.array([1,3]))
    assert oracle.cost_total==7.
    assert set(r["unit"] for r in oracle.ledger)=={0,1,3}


def test_real_dspo_capacity_rejected_before_reading():
    from types import SimpleNamespace
    pytest.importorskip("torch")
    from baselines.dspo.baseline import DSPO
    instance=DSPO.__new__(DSPO)
    instance.model=SimpleNamespace(capacity=2)
    with pytest.raises(ValueError,match="fixed input budget"):
        instance.select(None,None,3,np.random.default_rng(0))
