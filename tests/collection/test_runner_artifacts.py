from pathlib import Path
import numpy as np
import pytest
from collectbench.synthetic import make_instance
from collectbench.runner import AcquisitionRunner
from collectbench.utils import digest,read_json,array_hash
from collectbench.artifacts import validate_run
from collectbench.checkpoint import save_checkpoint,load_checkpoint

def identity(task):
    return dict(run_id=digest(task.task_id),config_hash="fixture",master_seed=1,policy_seed=2,audit_seed=3,
                candidate_seed=4,source_commit="fixture",code_hash="fixture",data_hash="fixture",environment_id="fixture",
                train_seed=None,checkpoint_hash=None,candidate_generator="finite",candidate_count=2,offline_training_seconds=0.)

def test_numpy_rng_checkpoint_roundtrip(tmp_path):
    rng=np.random.default_rng(123)
    rng.normal(size=10)
    save_checkpoint(tmp_path/"state.npz",dict(rng=rng.bit_generator.state,values=np.arange(3)))
    expected=rng.random(10)
    restored=np.random.default_rng();restored.bit_generator.state=load_checkpoint(tmp_path/"state.npz")["rng"]
    assert np.array_equal(restored.random(10),expected)

def test_paid_transaction_crash_replays_identically(tmp_path,monkeypatch):
    task,reference,tables,prior,_=make_instance(dict(case="variance_trap"),0)
    config=dict(mode="fixed_quality",measurement_kind="synthetic-instance-measured",verifier={"enabled":False},policy={"planner_seconds":30.})
    full=AcquisitionRunner(task,reference,tmp_path/"full","exact",config,identity(task),finite_tables=tables,finite_prior=prior)
    full.run()
    interrupted=AcquisitionRunner(task,reference,tmp_path/"resume","exact",config,identity(task),finite_tables=tables,finite_prior=prior)
    original=interrupted.oracle.acquire
    def crash(*a,**kw):
        result=original(*a,**kw)
        raise KeyboardInterrupt("simulated infrastructure interruption after payment")
    interrupted.oracle.acquire=crash
    with pytest.raises(KeyboardInterrupt): interrupted.run()
    resumed=AcquisitionRunner(task,reference,tmp_path/"resume","exact",dict(config,resume=True),identity(task),finite_tables=tables,finite_prior=prior)
    resumed.run()
    assert resumed.oracle.cost_total==full.oracle.cost_total
    assert resumed.oracle.ledger==full.oracle.ledger
    assert np.array_equal(resumed.prediction,full.prediction)
    row=validate_run(tmp_path/"resume")
    assert row["cost_total"]<=task.budget_cap
