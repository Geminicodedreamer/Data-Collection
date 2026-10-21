import numpy as np
from collectbench.oracle import ObservationOracle
from methods.heuristics import SharedModelPolicy

def test_unpurchased_reference_changes_do_not_change_policy(task,truth):
    different=truth.copy();different[2:]=[.99,.01]
    left,right=ObservationOracle(task,truth),ObservationOracle(task,different)
    for oracle in (left,right): oracle.acquire(np.array([0,1]))
    tables=np.array([[.1,.3,.1,.1],[.1,.3,.9,.9]])
    policies=[]
    for state in (left.state(),right.state()):
        policy=SharedModelPolicy("variance",{},np.random.default_rng(11))
        policy.reset(task.public_view(),state)
        action=policy.next_action(state,4.,tables,"fixed_budget")
        policies.append((action,state.hash))
    assert policies[0]==policies[1]
    assert not hasattr(task,"reference") and not hasattr(task,"evaluator")
    assert not hasattr(left.state(),"reference")
