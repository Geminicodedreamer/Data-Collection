"""Privacy boundary, mask equality, train isolation and temporal baseline tests."""
import numpy as np
import pytest

from collectbench.contracts import TaskSpec, QualityContract, QualityGroup, ObservedState
from collectbench.review_decoders import ExternalDecoder, METHODS, TrainingRecord, assemble_training, lag_embed


def example(channels=2):
    rows = 12
    total = rows * channels
    ids = np.arange(total)
    task = TaskSpec("room_occupancy/heldout", "room_occupancy", "synthetic-test", (rows, channels),
        ids, ids, np.ones(total), ids % channels, np.zeros(total), np.ones(total),
        np.column_stack([ids % channels, ids // channels]),
        QualityContract((QualityGroup("all", ids, 1.),)), total * .5)
    training = [TrainingRecord(f"train-{i}",
        np.arange(rows * channels, dtype=float).reshape(rows, channels) / 10 + i / 5) for i in range(4)]
    truth = np.arange(total, dtype=float) / 10 + .25
    purchased = (ids % 3 == 0)
    return task, training, truth, purchased


@pytest.mark.parametrize("method", METHODS)
def test_unpurchased_truth_cannot_change_prediction_and_paid_values_preserved(method):
    if method in ("knn", "weighted_knn", "iterative_imputer", "mice"):
        pytest.importorskip("sklearn")
    task, training, truth, purchased = example()
    model = ExternalDecoder(method, settings={"softimpute_max_iter": 8}).fit(training, forbidden_ids=["heldout"])
    before = purchased.copy()
    predictions = []
    for replacement in (-100000., 100000.):
        changed_truth = truth.copy()
        changed_truth[~purchased] = replacement
        state = ObservedState(np.where(purchased, changed_truth, np.nan), purchased,
            float(purchased.sum()), 1)
        prediction = model.predict(task, state)
        assert np.isfinite(prediction).all()
        np.testing.assert_array_equal(prediction[purchased], truth[purchased])
        np.testing.assert_array_equal(state.purchased, before)
        predictions.append(prediction)
    np.testing.assert_array_equal(*predictions)


def test_training_fit_rejects_eval_ids_and_nontraining_split():
    _, training, _, _ = example()
    with pytest.raises(ValueError, match="overlaps"):
        ExternalDecoder("mean").fit(training, forbidden_ids=["train-0"])
    with pytest.raises(ValueError, match="actual training"):
        ExternalDecoder("mean").fit([TrainingRecord("heldout", np.ones((3, 2)), "val")])
    a, audit_a = assemble_training(training, max_rows=10, seed=7)
    b, audit_b = assemble_training(training, max_rows=10, seed=7)
    np.testing.assert_array_equal(a, b)
    assert audit_a == audit_b
    assert audit_a["training_rows_retained"] == 10


def test_no_lag_wrap_or_record_crossing():
    x = lag_embed(np.arange(3.)[:, None], radius=1)
    np.testing.assert_array_equal(x[1], [0., 1., 2.])
    assert np.isnan(x[0, 0]) and np.isnan(x[-1, -1])
    matrix, _ = assemble_training([TrainingRecord("a", np.array([[1.], [2.]])),
        TrainingRecord("b", np.array([[90.], [91.]]))], lag_radius=1)
    assert np.isnan(matrix[1, -1]) and np.isnan(matrix[2, 0])


def test_scalar_knn_uses_paid_temporal_context_instead_of_collapsing_to_mean():
    pytest.importorskip("sklearn")
    task, training, truth, purchased = example(channels=1)
    state = ObservedState(np.where(purchased, truth, np.nan), purchased, float(purchased.sum()), 1)
    knn = ExternalDecoder("knn").fit(training, forbidden_ids=["heldout"]).predict(task, state)
    mean = ExternalDecoder("mean").fit(training, forbidden_ids=["heldout"]).predict(task, state)
    assert np.std(knn[~purchased]) > .05
    assert not np.allclose(knn[~purchased], mean[~purchased])


def test_reject_unpaid_payload_and_training_record_inference():
    task, training, truth, purchased = example()
    model = ExternalDecoder("mean").fit(training, forbidden_ids=["heldout"])
    with pytest.raises(ValueError, match="purchased"):
        model.predict(task, ObservedState(truth, purchased, float(purchased.sum()), 1))
    from dataclasses import replace
    with pytest.raises(ValueError, match="used for fitting"):
        model.predict(replace(task, task_id="room_occupancy/train-0"),
            ObservedState(np.where(purchased, truth, np.nan), purchased, float(purchased.sum()), 1))


def test_unimplemented_deep_baselines_fail_explicitly():
    for method in ("gain", "brits"):
        with pytest.raises(ValueError, match="Unimplemented"):
            ExternalDecoder(method)


def test_mice_posterior_draws_are_deterministic_across_case_order():
    pytest.importorskip("sklearn")
    task, training, truth, purchased = example()
    rng = np.random.default_rng(3)
    training = [TrainingRecord(r.sample_id, r.normalized + rng.normal(0, .2, r.normalized.shape)) for r in training]
    model = ExternalDecoder("mice").fit(training, forbidden_ids=["heldout"])
    state = ObservedState(np.where(purchased, truth, np.nan), purchased, float(purchased.sum()), 1)
    a = model.predict(task, state)
    model.predict(task, ObservedState(np.where(purchased, truth + 7, np.nan), purchased,
        float(purchased.sum()), 1))
    b = model.predict(task, state)
    np.testing.assert_array_equal(a, b)
    assert model.last_inference["imputations"] == 5
    assert model.last_inference["posterior_mean_variance"] > 0


def test_saved_replay_recomputes_metrics_and_rejects_tampering(tmp_path):
    from server.review_external_decoders import run_case, verify_saved
    from collectbench.utils import array_hash, atomic_json, read_json
    task, training, truth, purchased = example()
    model = ExternalDecoder("mean").fit(training, forbidden_ids=["heldout"])
    state = ObservedState(np.where(purchased, truth, np.nan), purchased, float(purchased.sum()), 1)
    identity = dict(mask_hash=array_hash(purchased), paid_entry_mask_hash=array_hash(state.mask))
    jar = model.predict(task, state)
    ledger={"payments":[{"unit":int(i),"cost":float(task.unit_costs[i])} for i in np.flatnonzero(purchased)]}
    row = run_case(model, task, state, truth, jar, ledger, identity, tmp_path)
    assert row["delta_nmae_vs_jar"] == 0
    assert row["same_mask_verified"] and row["paid_writeback_verified"]
    assert run_case(model, task, state, truth, jar, ledger, identity, tmp_path, resume=True) == row
    broken = read_json(tmp_path / "metrics.json")
    broken["fixed_nmae"] += .5
    atomic_json(tmp_path / "metrics.json", broken)
    with pytest.raises(ValueError, match="recompute"):
        verify_saved(tmp_path)
    broken=dict(row);broken['delta_nmae_vs_jar']+=.1
    atomic_json(tmp_path/'metrics.json',broken)
    with pytest.raises(ValueError,match='Paired JAR'):verify_saved(tmp_path)
