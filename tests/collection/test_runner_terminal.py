"""Budget completion must deliver a fresh reconstruction, even after a surprise."""
from dataclasses import replace

import numpy as np
import pytest

from collectbench.artifacts import validate_run
from collectbench.contracts import StopStatus
from collectbench.runner import AcquisitionRunner
from collectbench.utils import digest
from methods.quality_acquisition.candidates import CandidateMismatch


class PaidMeanModel:
    """Unpaid predictions change when the last paid value arrives."""
    metadata = {"model_kind": "probabilistic"}

    def __init__(self, noise=0.):
        self.noise = noise
        self.seen_masks = []

    def predict_and_sample(self, task, state, count, rng, kind=None):
        self.seen_masks.append(state.mask.copy())
        center = float(state.values[state.mask].mean()) if state.mask.any() else 0.
        prediction = np.full(task.n_entries, center + self.noise * rng.random())
        prediction[state.mask] = state.values[state.mask]
        return prediction, np.repeat(prediction[None], count, axis=0)


def identity(task):
    return dict(run_id=digest(task.task_id), config_hash="terminal-fixture", master_seed=1,
        policy_seed=2, audit_seed=3, candidate_seed=4, source_commit="fixture",
        code_hash="fixture", data_hash="fixture", environment_id="fixture",
        train_seed=None, checkpoint_hash=None, candidate_generator="continuous",
        candidate_count=2, offline_training_seconds=0.)


def config(**overrides):
    return dict(mode="fixed_budget", measurement_kind="synthetic-instance-measured",
        candidates=dict(count=2, observation_tolerance=1e-6, max_regenerations=0),
        **overrides)


@pytest.mark.parametrize("budget", [1., 1.5, 2.5])
def test_last_purchase_reconstructs_before_budget_stop(tmp_path, task, truth, budget):
    task = replace(task, budget_cap=budget)
    model = PaidMeanModel()
    runner = AcquisitionRunner(task, truth, tmp_path, "cheap", config(), identity(task), model)
    row = runner.run()

    assert row["stop_status"] == StopStatus.BUDGET_EXHAUSTED.value
    assert row["failure_phase"] is None
    assert row["cost_total"] == 1.
    assert row["budget_remaining"] == budget - 1.
    assert np.array_equal(runner.oracle.state().purchased, [True, False, False, False])
    # All unpaid entries, not just the writeback, must reflect the last reading.
    np.testing.assert_allclose(runner.prediction, np.full(4, truth[0]), atol=1e-9)
    assert len(model.seen_masks) == 2
    assert not model.seen_masks[0].any()
    assert np.array_equal(model.seen_masks[1], runner.oracle.state().mask)
    terminal_decision = [e["payload"] for e in runner.journal.events if e["kind"] == "decision"][-1]
    assert terminal_decision["candidate_metadata"]["terminal_reconstruction"]
    assert terminal_decision["action"]["kind"] == "stop"
    with np.load(tmp_path / "delivery.npz") as delivery:
        np.testing.assert_allclose(delivery["target_prediction"], runner.prediction)
    assert validate_run(tmp_path)["stop_status"] == "budget_exhausted"
    # This really exercises the regression: the old terminal update rejects.
    with pytest.raises(CandidateMismatch):
        runner.generator.update(runner.oracle.state())


@pytest.mark.parametrize("budget", [0., .5])
def test_no_affordable_initial_action_still_delivers(tmp_path, task, truth, budget):
    task = replace(task, budget_cap=budget)
    model = PaidMeanModel()
    runner = AcquisitionRunner(task, truth, tmp_path, "cheap", config(), identity(task), model)
    row = runner.run()
    assert row["stop_status"] == "budget_exhausted"
    assert row["cost_total"] == 0.
    assert row["acquisition_rounds"] == 0
    assert len(model.seen_masks) == 1
    np.testing.assert_array_equal(runner.prediction, np.zeros(4))


def test_mismatch_before_budget_completion_remains_a_failure(tmp_path, task, truth):
    task = replace(task, budget_cap=3.)
    runner = AcquisitionRunner(task, truth, tmp_path, "cheap", config(), identity(task), PaidMeanModel())
    row = runner.run()
    assert row["stop_status"] == "model_mismatch"
    assert row["failure_phase"] == "candidate_generation"
    assert row["cost_total"] == 1.
    assert row["budget_remaining"] == 2.
    assert "reject the frozen candidate tolerance" in row["stop_reason"]


@pytest.mark.parametrize("interrupt_at", ["purchase", "terminal_reconstruction"])
def test_final_purchase_and_reconstruction_replay(tmp_path, task, truth, interrupt_at):
    task = replace(task, budget_cap=1.)
    full = AcquisitionRunner(task, truth, tmp_path / "full", "cheap", config(),
                             identity(task), PaidMeanModel(noise=.01))
    assert full.run()["stop_status"] == "budget_exhausted"
    interrupted_model = PaidMeanModel(noise=.01)
    interrupted = AcquisitionRunner(task, truth, tmp_path / "resume", "cheap", config(),
                                    identity(task), interrupted_model)
    if interrupt_at == "purchase":
        acquire = interrupted.oracle.acquire
        def crash(*args, **kwargs):
            acquire(*args, **kwargs)
            raise KeyboardInterrupt("after final durable payment")
        interrupted.oracle.acquire = crash
    else:
        reconstruct = interrupted_model.predict_and_sample
        def crash(task, state, *args, **kwargs):
            result = reconstruct(task, state, *args, **kwargs)
            if state.mask.any():
                raise KeyboardInterrupt("after terminal RNG draw, before checkpoint")
            return result
        interrupted_model.predict_and_sample = crash
    with pytest.raises(KeyboardInterrupt):
        interrupted.run()

    resumed = AcquisitionRunner(task, truth, tmp_path / "resume", "cheap", config(resume=True),
                                identity(task), PaidMeanModel(noise=.01))
    assert resumed.run()["stop_status"] == "budget_exhausted"
    assert resumed.oracle.ledger == full.oracle.ledger
    np.testing.assert_array_equal(resumed.prediction, full.prediction)
    assert resumed.journal.path.read_bytes() == full.journal.path.read_bytes()
    assert validate_run(tmp_path / "resume")["cost_total"] == 1.


def test_fixed_quality_keeps_candidate_check_at_zero_budget(tmp_path, task, truth):
    task = replace(task, budget_cap=0.)
    run_config = config()
    run_config["mode"] = "fixed_quality"
    runner = AcquisitionRunner(task, truth, tmp_path, "cheap", run_config,
                               identity(task), PaidMeanModel())
    def required_check(state):
        raise CandidateMismatch("quality protocol still checks candidates")
    runner.generator.update = required_check
    row = runner.run()
    assert row["stop_status"] == "model_mismatch"
    assert row["failure_phase"] == "candidate_generation"


def test_finite_model_keeps_exact_conditioning_at_budget_end(tmp_path, task, truth):
    task = replace(task, budget_cap=1., initial_units=(0,))
    runner = AcquisitionRunner(task, truth, tmp_path, "cheap", config(), identity(task),
        finite_tables=np.zeros((1, task.n_entries)), finite_prior=np.ones(1))
    row = runner.run()
    assert row["stop_status"] == "model_mismatch"
    assert "No deterministic hypothesis matches paid readings" in row["stop_reason"]


def test_native_stage_owns_its_terminal_reconstruction(tmp_path, task, truth):
    task = replace(task, budget_cap=0.)
    class Native:
        def __init__(self):
            self.rates = []

        def execute_stage(self, task, oracle, rate, rng, record_round, record_reconstruction):
            self.rates.append(rate)
            return np.full(task.n_entries, .4), {"rounds": []}

    native = Native()
    runner = AcquisitionRunner(task, truth, tmp_path, "asts", config(native_stages=[.4]),
                               identity(task), native=native)
    row = runner.run()
    assert row["stop_status"] == "budget_exhausted"
    assert row["stop_reason"] == "all predeclared native stages completed"
    assert native.rates == [.4]
    np.testing.assert_array_equal(runner.prediction, np.full(4, .4))


def test_all_observed_keeps_full_delivery_status(tmp_path, task, truth):
    task = replace(task, budget_cap=task.cost_full, initial_units=tuple(range(task.n_units)))
    model = PaidMeanModel()
    runner = AcquisitionRunner(task, truth, tmp_path, "cheap", config(), identity(task), model)
    assert runner.run()["stop_status"] == "fully_observed"
    np.testing.assert_array_equal(runner.prediction, truth)
    assert not model.seen_masks
