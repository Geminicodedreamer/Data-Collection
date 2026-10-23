"""Controlled policy experiments: objectives and predictive-world scoring."""
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

pytest.importorskip("torch")

from collectbench.contracts import ObservedState, QualityContract, QualityGroup
from collectbench.oracle import ObservationOracle
from methods.joint_acquisition.policy import JointPolicy


def controlled_task(task):
    return replace(task, unit_costs=np.ones(4), budget_cap=2., bounds=None,
        quality_contract=QualityContract((QualityGroup("global", np.arange(4), 1.),
                                         QualityGroup("critical", np.array([3]), .1))))


class ObjectiveModel:
    metadata = {"model_kind": "joint"}

    def infer(self, task, state):
        risks = np.array([1., .3])
        if state.purchased[0]:
            risks[0] = .2
        if state.purchased[3]:
            risks[1] = 0.
        return SimpleNamespace(prediction=np.where(state.mask, state.values, 0.),
                               std=np.ones(4), group_risks=risks)

    def impacts(self, task, state, field, units):
        return np.array([[.8, 0.], [0., 0.], [0., 0.], [0., .3]])[units]


@pytest.mark.parametrize("width", [1, 4])
def test_objective_controls_both_screening_and_terminal_choice(task, width):
    # width=1 isolates screening; width=4 keeps all roots and isolates scoring.
    task = controlled_task(task)
    state = ObservedState(np.full(4, np.nan), np.zeros(4, bool), 0., 0)
    choices = {}
    for objective in ("worst_group", "global_nmae"):
        policy = JointPolicy(ObjectiveModel(), "jar_myopic", dict(action_limit=width,
            outcome_samples=2, exploration_slot=False, planning_objective=objective),
            np.random.default_rng(1))
        policy.reset(task, state)
        choices[objective] = policy.next_action(state, 2., np.zeros((2, 4)), "fixed_budget").units
        if objective == "global_nmae":
            assert policy.metadata["planning_loss_units"] == "full_table_nmae"
            assert policy.metadata["global_group_index"] == 0
            assert policy.metadata["expected_objective"] == pytest.approx(.2)
    assert choices == {"worst_group": (3,), "global_nmae": (0,)}


class WorldModel:
    """Sigma rewards unit 0; its returned value does not reconstruct entry 3.

    Unit 1 reconstructs entry 3 from its own returned value. No decoder can
    inspect the held-out synthetic world used by the policy scorer.
    """
    metadata = {"model_kind": "joint"}

    def __init__(self):
        self.seen_states = []

    def infer(self, task, state):
        assert np.array_equal(state.mask, state.purchased[task.unit_of_entry])
        assert np.isnan(state.values[~state.mask]).all()
        self.seen_states.append(state)
        normalized = np.zeros(4)
        if state.purchased[1]:
            value = (state.values[1] - task.means[1]) / task.scales[1]
            normalized[3] = 1.5 * value
        prediction = task.means + task.scales * normalized
        prediction[state.mask] = state.values[state.mask]
        risk = .01 if state.purchased[0] else 1.
        return SimpleNamespace(prediction=prediction, std=np.ones(4),
                               group_risks=np.array([risk, risk]))

    def impacts(self, task, state, field, units):
        return np.zeros((len(units), 2))

    def sample(self, *args):
        raise AssertionError("Provided root worlds must be reused, not resampled per action")


def world_action(task, mode, seed=7, worlds=None):
    state = ObservedState(np.full(4, np.nan), np.zeros(4, bool), 0., 0)
    model = WorldModel()
    policy = JointPolicy(model, "jar_myopic", dict(action_limit=4, outcome_samples=2,
        exploration_slot=False, planning_objective="global_nmae", root_risk_mode=mode),
        np.random.default_rng(seed))
    policy.reset(task, state)
    if worlds is None:
        worlds = task.means + task.scales * np.array([[1., 2., 0., 3.], [1., -2., 0., -3.]])
    action = policy.next_action(state, 2., worlds, "fixed_budget")
    return action, policy, model


def test_world_error_scores_unrevealed_entries_not_the_sigma_head(task):
    task = controlled_task(task)
    sigma, _, _ = world_action(task, "learned_sigma")
    sampled, policy, model = world_action(task, "sampled_world")
    assert sigma.units == (0,)
    assert sampled.units == (1,)
    scores = {row["units"]: row["expected_objective"] for row in policy.metadata["root_choices"]}
    assert scores[(0,)] == pytest.approx(1.25)
    assert scores[(1,)] == pytest.approx(.25)
    assert scores[(2,)] == pytest.approx(1.5)
    assert scores[(3,)] == pytest.approx(.75)
    # The parent state plus four roots x two worlds. Every child exposes one unit.
    assert len(model.seen_states) == 9
    assert all(s.purchased.sum() == 1 for s in model.seen_states[1:])
    assert policy.metadata["sampled_world_common_roots"]
    assert policy.metadata["sampled_world_scope"] == "one_step_within_screened_candidate_batches"


def test_sampled_world_error_is_invariant_to_channel_affine_units(task):
    task = controlled_task(task)
    plain, plain_policy, _ = world_action(task, "sampled_world")
    shifted = replace(task, means=np.array([100., -40., 8., 500.]),
                      scales=np.array([2., 10., .5, 100.]))
    affine, affine_policy, _ = world_action(shifted, "sampled_world")
    assert plain == affine
    np.testing.assert_allclose(
        [r["expected_objective"] for r in plain_policy.metadata["root_choices"]],
        [r["expected_objective"] for r in affine_policy.metadata["root_choices"]])


def test_world_subset_is_shared_across_roots_and_reproducible(task):
    task = controlled_task(task)
    worlds = np.array([[i, 2. * i, 0., 3. * i] for i in range(1, 9)])
    first, policy, model = world_action(task, "sampled_world", worlds=worlds)
    second, policy2, _ = world_action(task, "sampled_world", worlds=worlds)
    assert first == second and policy.metadata == policy2.metadata
    # Unit payloads from each root recover the same two sampled world indices.
    selected = [s.values[0] for s in model.seen_states[1:3]]
    assert [s.values[1] / 2. for s in model.seen_states[3:5]] == selected
    assert [s.values[3] / 3. for s in model.seen_states[7:9]] == selected


def test_global_nmae_rejects_partial_global_group_and_wrong_loss(task):
    task = controlled_task(task)
    state = ObservedState(np.full(4, np.nan), np.zeros(4, bool), 0., 0)
    policy = JointPolicy(ObjectiveModel(), "jar_myopic", dict(planning_objective="global_nmae"),
                         np.random.default_rng(1))
    partial = replace(task, quality_contract=QualityContract((QualityGroup("global", np.array([0, 1]), 1.),)))
    with pytest.raises(ValueError, match="full target table"):
        policy.reset(partial, state)
    with pytest.raises(ValueError, match="NMAE quality contract"):
        policy.reset(replace(task, quality_contract=replace(task.quality_contract, loss="exceedance")), state)


def test_world_scoring_rejects_recursive_reference_access():
    with pytest.raises(ValueError, match="depth=1"):
        JointPolicy(WorldModel(), "joint_acquisition", dict(root_risk_mode="sampled_world"),
                    np.random.default_rng(1))


def test_default_configuration_keeps_historical_actions_and_rng(task):
    task = controlled_task(task)
    state = ObservedState(np.full(4, np.nan), np.zeros(4, bool), 0., 0)
    outputs = []
    for extras in ({}, dict(planning_objective="worst_group", root_risk_mode="learned_sigma")):
        policy = JointPolicy(ObjectiveModel(), "jar_myopic", dict(action_limit=4,
            outcome_samples=2, exploration_slot=False, **extras), np.random.default_rng(1))
        policy.reset(task, state)
        action = policy.next_action(state, 2., np.zeros((5, 4)), "fixed_budget")
        outputs.append((action, policy.metadata, policy.snapshot()))
    assert outputs[0] == outputs[1]
    assert outputs[0][0].units == (3,)


def test_hidden_real_truth_does_not_reach_world_scorer_or_change_ledger(task):
    task = controlled_task(task)
    actions = []
    for truth in (np.zeros(4), np.full(4, 1e6)):
        oracle = ObservationOracle(task, truth)
        state = oracle.state()
        policy = JointPolicy(WorldModel(), "jar_myopic", dict(action_limit=4,
            exploration_slot=False, planning_objective="global_nmae", root_risk_mode="sampled_world"),
            np.random.default_rng(8))
        policy.reset(task, state)
        actions.append(policy.next_action(state, 2., np.array([[1., 2., 0., 3.],
                                                              [1., -2., 0., -3.]]), "fixed_budget"))
        assert oracle.cost_total == 0. and not oracle.ledger
        assert not oracle.state().purchased.any()
    assert actions[0] == actions[1]
