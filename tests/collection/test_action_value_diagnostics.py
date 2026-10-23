"""Real frozen-model replay and counterfactual evaluator boundary checks."""
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

torch = pytest.importorskip("torch")
from test_joint_acquisition import trained
from test_acquisition_diagnostics import fake_asts
from collectbench import action_value_diagnostics as replay
from collectbench import acquisition_diagnostics
from collectbench.data import SparseDataset, build_task
from collectbench.checkpoint import load_checkpoint
from collectbench.oracle import ObservationOracle
from collectbench.utils import atomic_json, file_hash, read_json, digest


def _settings():
    return dict(state_fractions=[0., .125, .25],
                state_selectors=["random", "asts", "jar_full"], random_batches=2, max_single_units=4)


def _config():
    return dict(mode="fixed_budget", budget_fraction=.5, initial_fraction=0.,
        candidates=dict(count=2, observation_tolerance=100.),
        policy=dict(action_limit=2, outcome_samples=2, lookahead_depth=2, exploration_slot=False),
        groups=dict(time_segments=2, column_groups=2))


def _registered_spec(trained, tmp_path):
    from baselines.asts.baseline import ASTS
    from collectbench.legacy_runtime.data import Layout
    model, checkpoint, _, _, training_source = trained
    data_root = training_source.directory.parent
    val = SparseDataset("movement_rss", "val", data_root)
    asts = ASTS(Layout("movement_rss", (4, 1), 2, True, "feature_vector"), {"rate": .5})
    asts.ranking = np.array([2, 0, 3, 1])
    asts.residual_rank_length = 4
    asts.selected_config = {"prior_range": .2, "alpha": 2}
    asts.prior = SimpleNamespace(mean=np.zeros(2), variance=1.)
    path = tmp_path / "asts.json"
    asts.save(path)
    atomic_json(str(path) + ".collection.json", dict(checkpoint_hash=file_hash(path),
        method="asts", dataset="movement_rss", split="train",
        normalization_hash=file_hash(training_source.directory / "normalization.json"),
        training_record_ids=list(training_source.by_id)))
    spec = dict(dataset="movement_rss", sample_id="generated-val-0", data_root=str(data_root),
        split="val", thresholds=.2, config=_config(), master_seed=0,
        jar_checkpoint=str(checkpoint), jar_checkpoint_hash=file_hash(checkpoint),
        asts_checkpoint=str(path), asts_checkpoint_hash=file_hash(path),
        provenance=dict(expected_data_identity=val.identity(True),
            development_source=dict(split="val", ids=list(val.by_id)),
            checkpoint_training_records=dict(jar=sorted(set(model.metadata["record_ids"]) |
                set(model.metadata["neural_record_ids"])), asts=list(training_source.by_id))))
    return spec


def test_plan_never_reads_hidden_values_and_evaluator_keeps_paid_state(trained):
    model, _, original, truth, _ = trained
    task = replace(original, budget_cap=4., initial_units=())
    oracle = ObservationOracle(task, truth)
    oracle.acquire(np.array([0]))
    state = oracle.state()
    first = replay.plan_state(task, state, model, fake_asts(2, (4, 1)), _config()["policy"], _settings(), 11)
    changed = truth.copy()
    changed[~state.mask] += 10.
    second_oracle = ObservationOracle(task, changed)
    second_oracle.acquire(np.array([0]))
    second = replay.plan_state(task, second_oracle.state(), model, fake_asts(2, (4, 1)), _config()["policy"], _settings(), 11)
    assert first == second
    frozen = digest(first)
    result, arrays = replay.evaluate_plan(task, state, model, first, truth)
    other, _ = replay.evaluate_plan(task, state, model, second, changed)
    assert digest(first) == frozen
    assert oracle.state().hash == state.hash and oracle.cost_total == 1.
    assert result["before"]["fixed_nmae"] != other["before"]["fixed_nmae"]
    assert {row["final_cost"] for row in result["actions"]} == {3.}
    assert all(len(row["continuation"]) == 2 for row in result["actions"])
    for prediction in arrays.values():
        np.testing.assert_array_equal(prediction[state.mask], state.values[state.mask])
    summary = result["summary"]
    assert summary["total_regret"] == pytest.approx(summary["screening_regret"] + summary["scoring_regret"])
    assert summary["screening_regret"] >= 0 and summary["scoring_regret"] >= 0


def test_regret_distinguishes_screening_from_scoring_with_tied_best():
    plan = dict(group_names=["z", "a"], predicted_group_losses=[3., 2.], predicted_rho=3.)
    # Pool-best C was excluded. Within shortlist, prediction incorrectly picks A.
    rows = [dict(action_id=name, origins=origins, units=[index], cost=1.,
        predicted_horizon_rho=predicted, predicted_one_step_rho=predicted,
        true_horizon_rho=actual, true_one_step_rho=actual, true_horizon_nmae=actual / 10, final_cost=2.,
        continuation=[dict(units=[index]), dict(units=[3])])
        for index, (name, origins, predicted, actual) in enumerate([
            ("A", ["jar_shortlist"], 0., 5.), ("B", ["jar_shortlist"], 1., 3.),
            ("C", ["random_0"], 2., 1.)])]
    singles = [dict(predicted_group_gain=[1., -1.], true_group_gain=[-1., -1.],
                    predicted_rho_gain=1., true_rho_gain=-1.)]
    result = replay.summarize_state(plan, rows, singles, dict(group_losses={"a": 1., "z": 2.}, rho=2.))
    assert result["screening_regret"] == 2.
    assert result["scoring_regret"] == 2.
    assert result["total_regret"] == 4.
    assert not result["shortlist_best_hit"]
    assert result["effect_sign_agreement"] == .5
    assert result["group_risk_bias"] == [1., 1.]
    assert result["effect_rho_rank_correlation"] is None
    rows[1]["true_horizon_rho"] = 1.
    tied = replay.summarize_state(plan, rows, singles, dict(group_losses={"a": 1., "z": 2.}, rho=2.))
    assert tied["shortlist_best_hit"] and tied["screening_regret"] == 0.


def test_research_metrics_expose_false_optimism_and_matched_horizon_choice():
    plan = dict(group_names=["global"], predicted_group_losses=[.5], predicted_rho=5.)
    before = dict(group_losses={"global": 1.}, rho=10.)
    singles = [dict(predicted_group_gain=[.1], true_group_gain=[-.2],
        predicted_rho_gain=1., true_rho_gain=-2.)]
    # Full predicts A best, while Myopic predicts B best. Real continuation
    # favors B at identical cost. C is outside the JAR shortlist.
    rows = [dict(action_id=name, units=[unit], origins=["jar_shortlist"] if unit < 2 else ["random_0"],
        cost=1., final_cost=2., continuation=[dict(units=[unit]), dict(units=[3])],
        predicted_horizon_rho=horizon, predicted_one_step_rho=single,
        true_one_step_rho=actual_single, true_horizon_rho=actual_horizon, true_horizon_nmae=nmae)
        for unit, (name, horizon, single, actual_single, actual_horizon, nmae) in enumerate([
            ("A", 1., 4., 11., 9., .9), ("B", 2., 3., 9., 6., .6),
            ("C", 3., 6., 10., 8., .8)])]
    summary = replay.summarize_state(plan, rows, singles, before)
    assert summary["false_optimism_fraction"] == .5
    assert summary["false_optimism_count"] == 1 and summary["optimistic_action_count"] == 2
    assert summary["risk_bias_mean"] == -.5 and summary["risk_underestimate_fraction"] == 1.
    assert summary["full_minus_myopic_horizon_rho"] == 3.
    assert summary["full_minus_myopic_horizon_nmae"] == pytest.approx(.3)
    assert summary["full_vs_myopic_choice_diff"] and summary["full_myopic_horizon_outcome"] == 1
    assert summary["comparison_horizon_cost"] == 2. and summary["comparison_horizon_steps"] == 2
    for row in rows:
        row["predicted_one_step_rho"] = 6.
    no_optimism = replay.summarize_state(plan, rows, singles, before)
    assert no_optimism["false_optimism_fraction"] is None
    assert no_optimism["optimistic_action_count"] == 0
    assert no_optimism["predicted_one_step_gain_rank_correlation"] is None
    rows[0]["final_cost"] = 3.
    with pytest.raises(ValueError, match="equal finite horizon costs"):
        replay.summarize_state(plan, rows, singles, before)


@pytest.mark.parametrize("device", ["cpu", pytest.param("cuda", marks=pytest.mark.skipif(
    not torch.cuda.is_available(), reason="CUDA unavailable"))])
def test_registered_replay_cli_real_models_and_artifacts(trained, tmp_path, monkeypatch, device):
    from baselines.asts.inla_backend import INLABackend
    def forbidden(*args, **kwargs):
        raise AssertionError("Action replay must never start INLA")
    monkeypatch.setattr(INLABackend, "predict", forbidden)
    spec = _registered_spec(trained, tmp_path)
    settings = _settings()
    manifest = dict(schema=replay.SCHEMA, tasks=[spec], diagnostic=settings)
    path, output = tmp_path / "manifest.json", tmp_path / "out"
    atomic_json(path, manifest)
    replay._SOURCES.clear()
    acquisition_diagnostics._MODELS.clear()
    args = ["--manifest", str(path), "--output", str(output), "--device", device]
    assert replay.main(args) == 0, read_json(output / "results.json")
    report = read_json(output / "results.json")
    assert (output / "REPORT.md").is_file()
    result = report["results"][0]
    assert result["status"] == "completed" and len(result["rows"]) == 9
    assert {r["state_selector"] for r in result["rows"]} == set(settings["state_selectors"])
    assert len(list(output.rglob("plan.json"))) == 9
    source = SparseDataset(spec["dataset"], "val", spec["data_root"])
    task, truth, _ = build_task(source, spec["sample_id"], spec["thresholds"], spec["config"], 0)
    for receipt in output.rglob("paid_state.npz"):
        oracle = ObservationOracle(task, truth)
        oracle.restore(load_checkpoint(receipt))
        assert oracle.cost_total <= task.budget_cap
    zero_states = [r["state_hash"] for r in result["rows"] if r["requested_fraction"] == 0]
    assert len(set(zero_states)) == 1
    model = next(iter(acquisition_diagnostics._MODELS.values()))
    assert model.device.type == device
    for row in result["rows"]:
        assert row["actual_fraction"] == row["requested_fraction"]
        assert row["summary"]["total_regret"] >= -1e-12
    assert replay.main(args + ["--resume"]) == 0
    original = [r["summary"] for r in result["rows"]]
    resumed = read_json(output / "results.json")["results"][0]
    assert original == [r["summary"] for r in resumed["rows"]]
    artifact = next(output.rglob("predictions.npz"))
    with artifact.open("ab") as handle:
        handle.write(b"corrupt")
    assert replay.main(args + ["--resume"]) == 1
    failed = read_json(output / "results.json")["results"][0]
    assert any("evidence changed" in r.get("error", "") for r in failed["rows"])


def test_forbid_test_split_before_loading_any_data(tmp_path):
    with pytest.raises(ValueError, match="validation|Validation"):
        replay.run_task(dict(split="test"), tmp_path)
    with pytest.raises(ValueError, match="test"):
        replay.run_manifest(dict(schema=replay.SCHEMA,
            tasks=[dict(split="test")]), tmp_path)


@pytest.mark.parametrize("settings", [dict(state_fractions=[.2, .1]), dict(state_fractions=[float("nan")]),
    dict(state_selectors=["random", "random"]), dict(random_batches=0), dict(max_single_units=True)])
def test_invalid_settings_fail_closed(settings):
    with pytest.raises(ValueError):
        replay.checked_settings(settings)


def test_pool_scores_do_not_change_with_probe_order_or_extra_actions(trained):
    model, _, original, truth, _ = trained
    task = replace(original, budget_cap=4., initial_units=())
    state = ObservationOracle(task, truth).state()
    field = model.infer(task, state)
    tables = model.sample(task, state, field, 2, np.random.default_rng(10))
    batches = [(0,), (1,), (2,)]
    score = lambda pool: replay._score_pool(model, task, state, _config()["policy"], 98, pool, field, tables, 2)
    first = score(batches)
    assert first == score(list(reversed(batches)))
    added = score([(3,)] + batches)
    assert first == {key: added[key] for key in first}


def test_replay_bounds_include_expanded_pool(trained):
    model, _, original, truth, _ = trained
    task = replace(original, budget_cap=4., initial_units=())
    state = ObservationOracle(task, truth).state()
    field = model.infer(task, state)
    tables = model.sample(task, state, field, 2, np.random.default_rng(10))
    config = dict(_config()["policy"], max_replay_evaluations=5)
    with pytest.raises(ValueError, match="max_replay_evaluations"):
        replay._score_pool(model, task, state, config, 98, [(0,), (1,), (2,)], field, tables, 2)


def test_terminal_budget_snapshot_is_not_a_failed_selection(trained, tmp_path):
    spec = _registered_spec(trained, tmp_path)
    # Eight units, cap3.2: JAR's 30% checkpoint rounds up to three paid units.
    spec["config"]["budget_fraction"] = .4
    # Change the synthetic ASTS fixture rate to match the declared cap.
    from baselines.asts.baseline import ASTS
    path = spec["asts_checkpoint"]
    asts = ASTS.load(path)
    asts.config["rate"] = .4
    asts.save(path)
    sidecar = read_json(path + ".collection.json")
    sidecar["checkpoint_hash"] = file_hash(path)
    atomic_json(path + ".collection.json", sidecar)
    spec["asts_checkpoint_hash"] = file_hash(path)
    settings = dict(_settings(), state_fractions=[.3], state_selectors=["jar_full"])
    result = replay.run_task(spec, tmp_path / "terminal", diagnostic=settings)
    assert result["status"] == "completed", result
    assert result["rows"][0]["status"] == "terminal_no_action"
    assert result["rows"][0]["actual_fraction"] == .375


def test_training_overlap_rejected_even_for_claimed_development_manifest(trained, tmp_path):
    spec = _registered_spec(trained, tmp_path)
    path = spec["asts_checkpoint"] + ".collection.json"
    metadata = read_json(path)
    metadata["training_record_ids"].append(spec["sample_id"])
    atomic_json(path, metadata)
    spec["provenance"]["checkpoint_training_records"]["asts"] = metadata["training_record_ids"]
    with pytest.raises(ValueError, match="overlaps"):
        replay.run_task(spec, tmp_path / "overlap", diagnostic=_settings())


def test_real_nested_development_partition_and_training_disjointness(trained, tmp_path):
    from copy import copy
    from collectbench.development import partition_training
    from methods.joint_acquisition.model import JointModel
    spec = _registered_spec(trained, tmp_path)
    source = SparseDataset(spec["dataset"], "train", spec["data_root"])
    fit_records, heldout_records = partition_training(source.records)
    fit_source = copy(source)
    fit_source.records = fit_records
    fit_source.by_id = {r["sample_id"]: r for r in fit_records}
    model = JointModel.fit(fit_source, dict(kind="joint", epochs=1, episodes_per_epoch=2,
        actions_per_state=2, hidden=8, rank=2, time_bins=8, max_train_units=8, torch_threads=1),
        np.random.default_rng(54))
    checkpoint = tmp_path / "nested.npz"
    model.save(checkpoint)
    spec.update(split="train_nested", sample_id=heldout_records[0]["sample_id"],
                jar_checkpoint=str(checkpoint), jar_checkpoint_hash=file_hash(checkpoint))
    spec["provenance"].update(development_source=dict(split="train_nested",
        ids=[r["sample_id"] for r in heldout_records]), checkpoint_training_records=dict(
        jar=sorted(set(model.metadata["record_ids"]) | set(model.metadata["neural_record_ids"])),
        asts=list(fit_source.by_id)))
    sidecar = spec["asts_checkpoint"] + ".collection.json"
    metadata = read_json(sidecar)
    metadata["training_record_ids"] = list(fit_source.by_id)
    atomic_json(sidecar, metadata)
    result = replay.run_task(spec, tmp_path / "nested-run", diagnostic=dict(_settings(),
        state_fractions=[0.], state_selectors=["random"]))
    assert result["status"] == "completed", result
    bad = dict(spec, sample_id=fit_records[0]["sample_id"])
    bad["provenance"] = dict(spec["provenance"], development_source=dict(split="train_nested",
        ids=[fit_records[0]["sample_id"]]))
    with pytest.raises(ValueError, match="partition"):
        replay.run_task(bad, tmp_path / "forged-nested", diagnostic=_settings())


def test_failed_task_preserved_and_cli_nonzero(tmp_path, monkeypatch):
    def fail(*args, **kwargs):
        raise ValueError("fixture checkpoint mismatch")
    monkeypatch.setattr(replay, "run_task", fail)
    monkeypatch.setattr(replay, "source_identity", lambda: {"source": "fixture"})
    monkeypatch.setattr(replay, "runtime_identity", lambda device: {"device": device})
    path = tmp_path / "manifest.json"
    atomic_json(path, dict(schema=replay.SCHEMA,
        tasks=[dict(dataset="fixture", sample_id="v0", split="val")]))
    assert replay.main(["--manifest", str(path), "--output", str(tmp_path / "out")]) == 1
    result = read_json(tmp_path / "out/results.json")
    assert result["failed"] == 1 and "checkpoint mismatch" in result["results"][0]["error"]
    assert "checkpoint mismatch" in (tmp_path / "out/records.csv").read_text()
