from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

torch = pytest.importorskip("torch")

from collectbench.contracts import ObservedState, QualityContract, QualityGroup
from collectbench.data import SparseDataset, build_task
from collectbench.oracle import ObservationOracle
from collectbench.runner import AcquisitionRunner
from collectbench.artifacts import validate_run
from collectbench.utils import digest
from methods.joint_acquisition.model import JointModel, subset_units
from methods.joint_acquisition.policy import JointPolicy
from methods.models import load_model
import json
from pathlib import Path
from collectbench.utils import atomic_json, file_hash

def make_fixture(root):
    # movement_rss is used solely to exercise the existing grouped-dataset adapter.
    # Release and measurement_kind prevent these generated data being represented
    # as a published Movement RSS benchmark.
    directory = Path(root) / "movement_rss"
    directory.mkdir(parents=True)
    rng = np.random.default_rng(124)
    values, records = [], []
    axis = np.linspace(0., 2. * np.pi, 8)
    for split, count in (("train", 12), ("val", 20), ("test", 2)):
        for j in range(count):
            latent = rng.normal(size=2)
            field = np.column_stack((latent[0] * np.sin(axis) + latent[1],
                                     latent[0] * np.cos(axis) - latent[1]))
            values.append(field + rng.normal(0., .05, field.shape))
            records.append(dict(sample_id=f"generated-{split}-{j}", split=split,
                                array_index=len(values) - 1, session_id=f"fixture-{split}-{j}"))
    array = np.asarray(values)
    atomic_json(directory / "metadata.json", dict(grouped_channels=True, channels=["x", "y"],
        split_counts={"train": 12, "val": 20, "test": 2}, completion_release="synthetic-jar-smoke-NOT-benchmark"))
    atomic_json(directory / "normalization.json", dict(fit_split="train",
        mean=array[:12].mean(axis=(0, 1)).tolist(), std=array[:12].std(axis=(0, 1)).tolist()))
    (directory / "index.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    np.save(directory / "values.npy", array)
    np.save(directory / "valid_mask.npy", np.ones_like(array, bool))
    atomic_json(directory / "masks/metadata.json", dict(bitorder="little", index_sha256=file_hash(directory / "index.jsonl")))
    atomic_json(directory / "masks/conditions.json", dict(conditions=[]))
    return directory




@pytest.fixture(scope="module")
def trained(tmp_path_factory):
    root = tmp_path_factory.mktemp("joint-train")
    make_fixture(root)
    source = SparseDataset("movement_rss", "train", root)
    config = dict(kind="joint", epochs=2, episodes_per_epoch=4, actions_per_state=2,
                  hidden=16, rank=3, time_bins=8, max_train_units=8, torch_threads=1)
    model = JointModel.fit(source, config, np.random.default_rng(11))
    checkpoint = root / "joint.npz"
    model.save(checkpoint)
    torch.set_num_threads(1)
    source_test = SparseDataset("movement_rss", "test", root)
    task, truth, _ = build_task(source_test, 0, .2, dict(budget_fraction=.6, initial_fraction=.125,
        groups=dict(time_segments=2, column_groups=2)), 0)
    return model, checkpoint, task, truth, source


def test_train_targets_and_checkpoint_roundtrip(trained):
    model, checkpoint, task, truth, source = trained
    assert set(model.metadata["record_ids"]).issubset(source.by_id)
    assert set(model.metadata["neural_record_ids"]).issubset(source.by_id)
    assert len(model.metadata["training_history"]) == 2
    assert all(np.isfinite(row["loss"]) for row in model.metadata["training_history"])
    assert torch.count_nonzero(model.network.decoder.weight) > 0
    oracle = ObservationOracle(task, truth)
    oracle.acquire(np.array([0]))
    state = oracle.state()
    p, tables = model.predict_and_sample(task, state, 5, np.random.default_rng(12))
    restored = load_model(checkpoint)
    p2, tables2 = restored.predict_and_sample(task, state, 5, np.random.default_rng(12))
    assert np.array_equal(p, p2) and np.array_equal(tables, tables2)
    assert np.array_equal(p[state.mask], truth[state.mask])
    assert np.array_equal(tables[:, state.mask], np.broadcast_to(truth[state.mask], tables[:, state.mask].shape))
    assert restored.metadata["model_kind"] == "joint"


def test_training_rejects_test_split(trained):
    _, _, _, _, source = trained
    original = source.split
    try:
        source.split = "test"
        with pytest.raises(ValueError, match="training records"):
            JointModel.fit(source, {}, np.random.default_rng(1))
    finally:
        source.split = original


def test_unpaid_values_cannot_enter_model(trained):
    model, _, task, truth, _ = trained
    corrupt = ObservedState(truth, np.zeros(task.n_units, bool), 0., 0)
    with pytest.raises(ValueError, match="purchased unit payloads"):
        model.infer(task, corrupt)


def test_hidden_truth_and_simulations_never_change_paid_ledger(trained):
    model, _, task, truth, _ = trained
    changed = truth.copy()
    changed[task.entries_for(2)] += 100.
    first, second = ObservationOracle(task, truth), ObservationOracle(task, changed)
    first.acquire(np.array([0])); second.acquire(np.array([0]))
    actions = []
    for oracle in (first, second):
        state = oracle.state()
        before_cost = oracle.cost_total
        policy = JointPolicy(model, "joint_acquisition", dict(action_limit=2, outcome_samples=2), np.random.default_rng(8))
        policy.reset(task, state)
        _, tables = model.predict_and_sample(task, state, 4, np.random.default_rng(5))
        actions.append(policy.next_action(state, oracle.remaining_budget, tables, "fixed_budget"))
        assert oracle.cost_total == before_cost
        assert np.array_equal(oracle.state().values, state.values, equal_nan=True)
        assert len(oracle.ledger) == 1
    assert actions[0] == actions[1]


class ContextModel:
    """Controlled example: a context query reveals WHICH follow-up is useful."""
    metadata = {"model_kind": "joint"}

    def infer(self, task, state):
        bought = state.purchased
        risk = 2.
        if bought[0]:
            useful = 1 if state.values[0] > 0 else 2
            risk = 0. if bought[useful] else 2.
        elif bought[1] and bought[2]:
            risk = 1.
        elif bought[1] or bought[2]:
            risk = 1.5
        return SimpleNamespace(prediction=np.where(state.mask, state.values, 0.),
                               std=np.ones(4), group_risks=np.array([risk]))

    def impacts(self, task, state, field, units):
        return np.zeros((len(units), 1))

    def sample(self, task, state, field, count, rng):
        assert count == 2
        rows = np.array([[1., 0., 0., 0.], [-1., 0., 0., 0.]])
        rows[:, state.mask] = state.values[state.mask]
        return rows


def test_lookahead_buys_context_and_branches_on_its_value(task):
    task = replace(task, unit_costs=np.ones(4), budget_cap=2., bounds=None,
        quality_contract=QualityContract((QualityGroup("global", np.arange(4), 1.),)))
    state = ObservedState(np.full(4, np.nan), np.zeros(4, bool), 0., 0)
    model = ContextModel()
    tables = model.sample(task, state, None, 2, None)
    answers = []
    for method in ("jar_myopic", "joint_acquisition"):
        policy = JointPolicy(model, method, dict(action_limit=4, outcome_samples=2, exploration_slot=False), np.random.default_rng(1))
        policy.reset(task, state)
        answers.append(policy.next_action(state, 2., tables, "fixed_budget"))
    assert answers[0].units == (1,)
    assert answers[1].units == (0,)
    branch = next(row for row in policy.metadata["root_choices"] if row["units"] == (0,))
    assert branch["next_units"] == [(1,), (2,)]


def test_frozen_order_ignores_return_values_and_survives_restore(task):
    from methods.joint_acquisition.model import reveal
    task = replace(task, unit_costs=np.ones(4), budget_cap=2., bounds=None,
        quality_contract=QualityContract((QualityGroup("global", np.arange(4), 1.),)))
    empty = ObservedState(np.full(4, np.nan), np.zeros(4, bool), 0., 0)
    model = ContextModel()
    config = dict(action_limit=4, outcome_samples=2, exploration_slot=False)
    frozen = JointPolicy(model, "jar_frozen_order", config, np.random.default_rng(1))
    frozen.reset(task, empty)
    before_planning = frozen.snapshot()
    tables = model.sample(task, empty, None, 2, None)
    first = frozen.next_action(empty, 2., tables, "fixed_budget")
    assert first.units == (0,)
    unplanned_resume = JointPolicy(model, "jar_frozen_order", config, np.random.default_rng(99))
    unplanned_resume.reset(task, empty)
    unplanned_resume.restore(before_planning)
    assert unplanned_resume.next_action(empty, 2., tables, "fixed_budget") == first
    assert unplanned_resume.frozen_batches == frozen.frozen_batches
    saved = frozen.snapshot()
    actions = []
    for value in (1., -1.):
        state = reveal(task, empty, 0, np.array([value]))
        restored = JointPolicy(model, "jar_frozen_order", config, np.random.default_rng(99))
        restored.reset(task, empty)
        restored.restore(saved)
        action = restored.next_action(state, 1., model.sample(task, state, None, 2, None), "fixed_budget")
        actions.append(action.units)
        assert restored.prediction[0] == value
        assert state.cost_total == 1. and state.purchased.sum() == 1
        assert not restored.metadata["actual_returns_affect_purchase_order"]
    assert actions == [(2,), (2,)]
    adaptive = JointPolicy(model, "joint_acquisition", config, np.random.default_rng(1))
    adaptive.reset(task, empty)
    positive = reveal(task, empty, 0, np.array([1.]))
    assert adaptive.next_action(positive, 1., model.sample(task, positive, None, 2, None), "fixed_budget").units == (1,)
    with pytest.raises(ValueError, match="fixed-budget"):
        frozen.next_action(empty, 2., tables, "fixed_quality")


@pytest.mark.skipif(not torch.cuda.is_available(), reason="CUDA unavailable")
def test_cpu_cuda_checkpoint_parity_and_gpu_training(trained):
    model, checkpoint, task, truth, source = trained
    gpu = load_model(checkpoint, device="cuda")
    oracle = ObservationOracle(task, truth)
    oracle.acquire(np.array([0]))
    state = oracle.state()
    cpu_field, gpu_field = model.infer(task, state), gpu.infer(task, state)
    assert gpu_field.hidden.device.type == "cuda"
    np.testing.assert_allclose(cpu_field.prediction, gpu_field.prediction, rtol=2e-5, atol=2e-6)
    np.testing.assert_allclose(cpu_field.std, gpu_field.std, rtol=2e-5, atol=2e-6)
    units = np.flatnonzero(~state.purchased)
    np.testing.assert_allclose(model.impacts(task, state, cpu_field, units),
                               gpu.impacts(task, state, gpu_field, units), rtol=2e-5, atol=2e-6)
    answers = []
    for decoder in (model, gpu):
        policy = JointPolicy(decoder, "joint_acquisition", dict(action_limit=2, outcome_samples=2), np.random.default_rng(8))
        policy.reset(task, state)
        _, tables = decoder.predict_and_sample(task, state, 4, np.random.default_rng(5))
        answers.append(policy.next_action(state, oracle.remaining_budget, tables, "fixed_budget").units)
    assert answers[0] == answers[1]
    trained_gpu = JointModel.fit(source, dict(kind="joint", epochs=1, episodes_per_epoch=2,
        actions_per_state=2, hidden=8, rank=2, time_bins=8, max_train_units=4, device="cuda"), np.random.default_rng(7))
    assert next(trained_gpu.network.parameters()).device.type == "cuda"
    assert np.isfinite(trained_gpu.infer(task, state).prediction).all()


def test_group_priorities_change_shortlist(task):
    task = replace(task, unit_costs=np.ones(4), budget_cap=2., bounds=None,
        quality_contract=QualityContract((QualityGroup("global", np.arange(4), 1.),
                                         QualityGroup("critical", np.array([3]), .1))))
    state = ObservedState(np.full(4, np.nan), np.zeros(4, bool), 0., 0)
    class ImpactModel(ContextModel):
        def impacts(self, task, state, field, units):
            return np.array([[.8, 0.], [0., 0.], [0., 0.], [0., .3]])[units]
    field = SimpleNamespace(std=np.ones(4), group_risks=np.array([1., .3]))
    choices = []
    for method in ("joint_acquisition", "jar_global"):
        policy = JointPolicy(ImpactModel(), method, dict(action_limit=1, exploration_slot=False), np.random.default_rng(1))
        policy.reset(task, state)
        policy.batch_size = 1
        choices.append(policy._shortlist(state, field, np.arange(4), 2.))
    assert choices == [[(3,)], [(0,)]]


def test_grouped_payload_subsetting_and_budget_safe_batches(trained):
    model, _, task, truth, _ = trained
    smaller, target = subset_units(task, truth, 3, np.random.default_rng(1))
    assert smaller.n_units == 3 and smaller.n_entries == 6
    original = dict(zip(task.target_ids, truth))
    assert np.array_equal(target, [original[x] for x in smaller.target_ids])
    task = replace(task, unit_costs=np.arange(1, task.n_units + 1), budget_cap=5., initial_units=())
    state = ObservationOracle(task, truth).state()
    for method in ("joint_acquisition", "jar_random", "jar_cost", "jar_variance"):
        policy = JointPolicy(model, method, dict(batch_size=3, action_limit=2, outcome_samples=2), np.random.default_rng(3))
        policy.reset(task, state)
        _, tables = model.predict_and_sample(task, state, 4, np.random.default_rng(4))
        action = policy.next_action(state, 5., tables, "fixed_budget")
        assert 1 <= len(action.units) <= 3 and len(set(action.units)) == len(action.units)
        assert task.unit_costs[list(action.units)].sum() <= 5.


@pytest.mark.parametrize("method", ["joint_acquisition", "jar_frozen_order"])
def test_joint_transaction_crash_replays_identically(tmp_path, trained, method):
    model, _, task, truth, _ = trained
    ident = dict(run_id=digest(task.task_id), config_hash="fixture", master_seed=1,
        policy_seed=2, audit_seed=3, candidate_seed=4, source_commit="fixture", code_hash="fixture",
        data_hash="fixture", environment_id="fixture", train_seed=11, checkpoint_hash="fixture",
        candidate_generator="joint", candidate_count=4, offline_training_seconds=0.)
    config = dict(mode="fixed_budget", measurement_kind="synthetic-instance-measured",
        candidates=dict(count=4, observation_tolerance=100., max_regenerations=0, reconstructor="joint"),
        policy=dict(action_limit=2, outcome_samples=2), verifier=dict(enabled=True))
    full = AcquisitionRunner(task, truth, tmp_path / "full", method, config, ident, model)
    full.run()
    interrupted = AcquisitionRunner(task, truth, tmp_path / "resume", method, config, ident, model)
    acquire = interrupted.oracle.acquire
    def crash(*args, **kwargs):
        result = acquire(*args, **kwargs)
        if kwargs.get("purpose", args[1] if len(args) > 1 else None) == "acquisition":
            raise KeyboardInterrupt("after paid joint action")
        return result
    interrupted.oracle.acquire = crash
    with pytest.raises(KeyboardInterrupt):
        interrupted.run()
    resumed = AcquisitionRunner(task, truth, tmp_path / "resume", method,
                                dict(config, resume=True), ident, model)
    resumed.run()
    assert resumed.oracle.ledger == full.oracle.ledger
    assert np.array_equal(resumed.prediction, full.prediction)
    assert validate_run(tmp_path / "resume")["cost_total"] <= task.budget_cap


def test_structural_checkpoints_and_strict_verifier(tmp_path, trained):
    model, _, task, truth, source = trained
    for kind in ("joint_no_local", "joint_reconstruction_only"):
        altered = JointModel.fit(source, dict(kind=kind, epochs=1, episodes_per_epoch=2,
            actions_per_state=2, hidden=8, rank=2, time_bins=8, max_train_units=4), np.random.default_rng(7))
        path = tmp_path / f"{kind}.npz"
        altered.save(path)
        loaded = load_model(path)
        state = ObservationOracle(task, truth).state()
        assert np.isfinite(loaded.infer(task, state).prediction).all()
        if kind == "joint_no_local":
            assert not loaded.infer(task, state).features[:, 7:13].any()
    from collectbench.verification import FrozenVerifier
    contract = QualityContract((QualityGroup("global", np.arange(task.n_entries), 1.),),
                               loss="exceedance", tolerance=1., strict=True)
    bounded_task = replace(task, quality_contract=contract)
    state = ObservationOracle(bounded_task, truth).state()
    policy = JointPolicy(model, "joint_acquisition", {}, np.random.default_rng(2))
    policy.reset(bounded_task, state)
    prediction, tables = model.predict_and_sample(bounded_task, state, 4, np.random.default_rng(1))
    # The learned trigger can request an audit, never return a certificate itself.
    assert policy.next_action(state, bounded_task.budget_cap, tables).kind == "freeze_for_audit"
    assert not policy.metadata["uncertainty_is_certificate"]
    FrozenVerifier(bounded_task, prediction, state, 1, np.random.default_rng(0))


def test_joint_suites_are_loadable_and_old_suites_unchanged():
    from pathlib import Path
    from collectbench.config import load_suite
    root = Path(__file__).resolve().parents[2]
    for path in (root / "experiments/collection/suites").glob("joint_*.yaml"):
        suite = load_suite(path)
        assert suite["reconstructors"]
    assert load_suite(root / "experiments/collection/suites/e1_main.yaml")["reconstructors"] == ["lowrank", "probabilistic"]
