"""Diagnostic pairing, real JAR execution, and paid-only INLA boundary checks.

INLA is mocked here: these tests do not claim R-INLA runtime verification.
The JAR fixture trains and reloads a small real network on generated data.
"""
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

pytest.importorskip("torch")

from test_joint_acquisition import trained
from collectbench import acquisition_diagnostics as diagnostic
from collectbench.contracts import TaskSpec, QualityContract, QualityGroup
from collectbench.oracle import ObservationOracle
from collectbench.utils import atomic_json, read_json, file_hash


class FakeINLA:
    """Records the paid-only deployment API; intentionally not a real decoder."""
    def __init__(self):
        self.calls = []

    def predict(self, coordinates, ids, readings):
        self.calls.append((coordinates.copy(), ids.copy(), readings.copy()))
        features = readings.shape[1]
        mean = readings.mean(axis=0) if len(readings) else np.zeros(features)
        result = np.broadcast_to(mean, (len(coordinates), features)).copy()
        result[ids] = readings
        return result, np.ones(len(coordinates))


def fake_asts(features=1, tile=(3, 1)):
    backend = FakeINLA()
    return SimpleNamespace(layout=SimpleNamespace(grid_shape=tile, grouped=features > 1, features=features),
        ranking=np.arange(np.prod(tile))[::-1], config={"rate": .4}, selected_config={},
        backend=lambda parameters: backend, recorder=backend)


def edge_task():
    # Whole feature vectors are purchased; one source row is ineligible and
    # the final tile is padded. Neither can become an extra observation.
    targets = np.array([0, 1, 4, 5, 6, 7, 8, 9])
    units = np.repeat(np.arange(4), 2)
    return TaskSpec("edge", "fixture", "generated-only", (5, 2), targets, units,
        np.ones(4), np.tile([0, 1], 4), np.tile([10., 100.], 4), np.tile([2., 5.], 4),
        np.column_stack([np.zeros(4), np.arange(4)]),
        QualityContract((QualityGroup("global", np.arange(8), .2),)), 1.6,
        public_metadata=dict(raw_unit_ids=[0, 2, 3, 4], grouped_channels=True,
            unit_shape=[5], normalization_hash="fixture", simulated_bundle_size=1))


def test_asts_uses_training_ranking_and_cap_floor_with_edge_tiles():
    task = edge_task()
    model = fake_asts(features=2)
    truth = np.arange(8, dtype=float)
    first = ObservationOracle(task, truth)
    second = ObservationOracle(task, truth + 1000.)
    diagnostic.acquire_asts(task, first, model)
    diagnostic.acquire_asts(task, second, model)
    assert first.state().purchased.tolist() == [False, True, False, False]
    np.testing.assert_array_equal(first.state().purchased, second.state().purchased)
    assert first.cost_total == second.cost_total == 1.  # round(1.6) would overspend
    assert not model.recorder.calls  # Ranking selection never reads an INLA residual on test data.


def test_random_selection_needs_no_model_and_ignores_returned_values(tmp_path):
    task = replace(edge_task(), budget_cap=2.4)
    config = dict(policy=dict(batch_size=1, batch_fraction=.25))
    records = []
    for number, truth in enumerate((np.arange(8, dtype=float), np.arange(8, dtype=float) + 1000)):
        record, state = diagnostic._select(task, truth, "random", None, None, config,
            {"master_seed": 17}, tmp_path / str(number), False)
        records.append(record)
        assert state.cost_total == 2. and state.purchased.sum() == 2
        assert len(record["batches"]) == 2
    assert records[0]["purchase_order"] == records[1]["purchase_order"]
    assert records[0]["mask_hash"] == records[1]["mask_hash"]
    assert records[0]["paid_state_hash"] != records[1]["paid_state_hash"]


def test_inla_crossover_sees_only_paid_values_and_restores_units():
    task = replace(edge_task(), budget_cap=2.)
    model = fake_asts(features=2)
    truth = np.array([12., 110., 14., 120., 16., 130., 18., 140.])
    oracle = ObservationOracle(task, truth)
    oracle.acquire(np.array([1, 3]))
    prediction = diagnostic.decode_inla(task, oracle.state(), model)
    assert len(model.recorder.calls) == 2
    np.testing.assert_array_equal(model.recorder.calls[0][1], [2])
    np.testing.assert_array_equal(model.recorder.calls[0][2], [[2., 4.]])
    np.testing.assert_array_equal(model.recorder.calls[1][1], [1])
    np.testing.assert_array_equal(model.recorder.calls[1][2], [[4., 8.]])
    np.testing.assert_array_equal(prediction[oracle.state().mask], truth[oracle.state().mask])
    assert np.isfinite(prediction).all() and oracle.cost_total == 2.


def test_selection_resume_validates_receipts_and_hashes(tmp_path):
    task = edge_task()
    truth = np.arange(8, dtype=float)
    oracle = ObservationOracle(task, truth)
    oracle.acquire(np.array([1]))
    identity = {"run": "frozen"}
    diagnostic.save_selection(tmp_path, task, oracle, "asts", identity, {})
    record, restored = diagnostic.load_selection(tmp_path, task, truth, identity)
    assert record["purchased_target_ids"] == [4, 5]
    assert record["batches"][0]["units"] == [1]
    assert restored.hash == oracle.state().hash
    with pytest.raises(ValueError, match="identity"):
        diagnostic.load_selection(tmp_path, task, truth, {"run": "changed"})
    with (tmp_path / "paid_state.npz").open("ab") as handle:
        handle.write(b"corrupt")
    with pytest.raises(ValueError, match="artifact changed"):
        diagnostic.load_selection(tmp_path, task, truth, identity)


def test_real_jar_crossover_and_online_controls_share_paid_masks(trained, tmp_path, monkeypatch):
    model, checkpoint, original, truth, source = trained
    task = replace(original, initial_units=(), budget_cap=4.)
    asts = fake_asts(features=2, tile=(4, 1))
    monkeypatch.setattr(diagnostic, "build_task", lambda *args: (task, truth, {"independent_unit": "generated-test"}))
    monkeypatch.setattr(diagnostic, "SparseDataset", lambda *args: object())
    monkeypatch.setattr(diagnostic, "_load_models", lambda *args: (model, asts, {"jar": "test", "asts": "test"}))
    diagnostic._SOURCES.clear()
    config = dict(mode="fixed_budget", initial_fraction=0., candidates=dict(count=2, observation_tolerance=100.),
        policy=dict(action_limit=2, outcome_samples=2, lookahead_depth=2, exploration_slot=False),
        execution=dict(task_seconds=30.))
    spec = dict(dataset="movement_rss", data_root=str(tmp_path / "mock-data"), sample_id="generated-test-0",
        thresholds=.2, config=config, jar_checkpoint=str(checkpoint), asts_checkpoint="mock-only", master_seed=0)
    result = diagnostic.run_task(spec, tmp_path, source={"test": "explicit-fixture"})
    assert result["status"] == "completed", result
    assert len(result["rows"]) == 8
    assert {row["cost_total"] for row in result["rows"]} == {4.}
    assert len([row for row in result["rows"] if "crossover" in row["diagnostic_groups"]]) == 6
    assert len([row for row in result["rows"] if "online" in row["diagnostic_groups"]]) == 3
    for selector in ("random", "asts", "jar_full"):
        rows = [row for row in result["rows"] if row["selector"] == selector]
        assert rows[0]["mask_hash"] == rows[1]["mask_hash"]
        assert rows[0]["paid_state_hash"] == rows[1]["paid_state_hash"]
    resumed = diagnostic.run_task(spec, tmp_path, source={"test": "explicit-fixture"}, resume=True)
    assert [row["prediction_hash"] for row in resumed["rows"]] == [row["prediction_hash"] for row in result["rows"]]
    assert len(list(tmp_path.rglob("attempt-*"))) == 5
    different = dict(spec, master_seed=1)
    second = diagnostic.run_task(different, tmp_path, source={"test": "explicit-fixture"})
    cached = next(row for row in second["rows"] if row["selector"] == "asts" and row["decoder"] == "inla")
    assert cached["reused_from"] and cached["decoding_seconds"] is None


def test_failed_decoder_is_recorded_without_dropping_other_pairs(trained, tmp_path, monkeypatch):
    model, checkpoint, task, truth, _ = trained
    asts = fake_asts(features=2, tile=(4, 1))
    def fail(*args):
        raise RuntimeError("test-only INLA failure")
    asts.backend = fail
    monkeypatch.setattr(diagnostic, "build_task", lambda *args: (task, truth, {"independent_unit": "fixture"}))
    monkeypatch.setattr(diagnostic, "SparseDataset", lambda *args: object())
    monkeypatch.setattr(diagnostic, "_load_models", lambda *args: (model, asts, {"asts": "fixture"}))
    diagnostic._SOURCES.clear()
    spec = dict(dataset="movement_rss", data_root=str(tmp_path), sample_id="generated-test-0", thresholds=.2,
        config=dict(mode="fixed_budget", candidates=dict(count=2, observation_tolerance=100.),
            policy=dict(action_limit=1, outcome_samples=1, lookahead_depth=1)), master_seed=0)
    result = diagnostic.run_task(spec, tmp_path, groups=["crossover"], source={"test": "fixture"})
    assert result["status"] == "failed"
    assert len(result["rows"]) == 6
    assert sum(row["status"] == "failed" for row in result["rows"]) == 3
    assert all(row["decoder"] == "inla" for row in result["rows"] if row["status"] == "failed")
    assert len(list(tmp_path.rglob("failure.json"))) == 3


def test_failure_run_manifest_preserves_task_and_nonzero_status(tmp_path, monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError("broken checkpoint fixture")
    monkeypatch.setattr(diagnostic, "run_task", fail)
    monkeypatch.setattr(diagnostic, "source_identity", lambda: {"code": "fixture"})
    monkeypatch.setattr(diagnostic, "runtime_identity", lambda device: {"device": device})
    manifest = dict(schema=diagnostic.SCHEMA, tasks=[dict(dataset="fixture", sample_id="x")])
    path = tmp_path / "manifest.json"
    atomic_json(path, manifest)
    assert diagnostic.main(["--manifest", str(path), "--output", str(tmp_path / "out")]) == 1
    report = read_json(tmp_path / "out/results.json")
    assert report["failed"] == 1 and "broken checkpoint" in report["results"][0]["error"]
    assert "broken checkpoint" in (tmp_path / "out/records.csv").read_text()
    with pytest.raises(ValueError, match="manifest"):
        diagnostic.run_manifest(dict(manifest, tasks=[dict(dataset="changed", sample_id="x")]), tmp_path / "out", resume=True)


@pytest.mark.parametrize("device", ["cpu", pytest.param("cuda", marks=pytest.mark.skipif(
    not __import__("torch").cuda.is_available(), reason="CUDA unavailable"))])
def test_registered_cli_real_dataset_checkpoints_and_inla_boundary(trained, tmp_path, monkeypatch, device):
    """Real manifest/data/model/ASTS serialization; only the R call is mocked."""
    from baselines.asts.baseline import ASTS
    from baselines.asts.inla_backend import INLABackend
    from collectbench.legacy_runtime.data import Layout
    from collectbench.data import SparseDataset

    _, checkpoint, _, _, training_source = trained
    data_root = training_source.directory.parent
    test_source = SparseDataset("movement_rss", "test", data_root)
    asts = ASTS(Layout("movement_rss", (4, 1), 2, True, "feature_vector"), {"rate": .5})
    asts.ranking = np.array([2, 0, 3, 1])
    asts.residual_rank_length = 4
    asts.selected_config = {"prior_range": .2, "alpha": 2}
    asts.prior = SimpleNamespace(mean=np.zeros(2), variance=1.)
    asts_path = tmp_path / "fixture_asts.json"
    asts.save(asts_path)
    atomic_json(str(asts_path) + ".collection.json", dict(checkpoint_hash=file_hash(asts_path),
        method="asts", dataset="movement_rss", split="train",
        normalization_hash=file_hash(training_source.directory / "normalization.json"),
        measurement_kind="synthetic_test_fixture_not_a_fitted_benchmark"))
    recorder = FakeINLA()
    monkeypatch.setattr(INLABackend, "predict", lambda self, coordinates, ids, readings:
        recorder.predict(coordinates, ids, readings))
    config = dict(mode="fixed_budget", budget_fraction=.5, initial_fraction=0.,
        candidates=dict(count=2, observation_tolerance=100.),
        policy=dict(action_limit=1, outcome_samples=1, lookahead_depth=2, exploration_slot=False),
        execution=dict(task_seconds=60.))
    spec = dict(dataset="movement_rss", sample_id="generated-test-0", data_root=str(data_root),
        split="test", thresholds=.2, config=config, master_seed=0,
        jar_checkpoint=str(checkpoint), jar_checkpoint_hash=file_hash(checkpoint),
        asts_checkpoint=str(asts_path), asts_checkpoint_hash=file_hash(asts_path),
        provenance={"expected_data_identity": test_source.identity(full_hashes=True)})
    manifest = dict(schema=diagnostic.SCHEMA, tasks=[spec])
    manifest_path = tmp_path / "registered.json"
    atomic_json(manifest_path, manifest)
    output = tmp_path / "output"
    args = ["--manifest", str(manifest_path), "--output", str(output), "--device", device]
    diagnostic._MODELS.clear()
    diagnostic._SOURCES.clear()
    diagnostic._DATA_IDENTITIES.clear()
    assert diagnostic.main(args) == 0
    report = read_json(output / "results.json")
    assert report["completed"] == 1 and report["failed"] == 0
    assert len(report["results"][0]["rows"]) == 8 and recorder.calls
    assert {row["cost_total"] for row in report["results"][0]["rows"]} == {4.}
    assert diagnostic.main(args + ["--resume"]) == 0
    loaded = next(iter(diagnostic._MODELS.values()))
    assert loaded.device.type == device
    bad = dict(spec, jar_checkpoint_hash="deliberately_invalid_fixture_hash")
    bad_results = diagnostic.run_manifest(dict(manifest, tasks=[bad]), tmp_path / "bad", device=device)
    assert bad_results[0]["status"] == "failed"
    assert "checkpoint hash" in bad_results[0]["error"]
