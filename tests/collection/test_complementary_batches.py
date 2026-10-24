"""Complementarity, paid-only selection and unchanged default controls."""
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from collectbench.contracts import ObservedState
from methods.joint_acquisition.batches import ConditionalBatchBuilder


def state_for(task, purchased=()):
    units = np.zeros(task.n_units, bool)
    units[list(purchased)] = True
    values = np.full(task.n_entries, np.nan)
    values[units[task.unit_of_entry]] = .5
    return ObservedState(values, units, float(task.unit_costs[units].sum()), 0)


def field_for(factors, noise=.1):
    factors = np.asarray(factors, float)
    std = np.sqrt(noise**2 + np.square(factors).sum(axis=1))
    return SimpleNamespace(factors=factors, covariance=np.eye(factors.shape[1]),
                           prior_std=std, std=std.copy())


def test_redundant_high_score_is_replaced_by_complementary_report(task):
    task = replace(task, unit_costs=np.ones(4), budget_cap=2.)
    field = field_for([[1., 0.], [1., 0.], [0., 1.], [0., .5]])
    state = state_for(task)
    builder = ConditionalBatchBuilder(task, state, field, .1)
    original_covariance = field.covariance.copy()
    batch = builder.batch(np.arange(4), np.array([4., 3., 2., 1.]), 2., 2)
    assert batch == (0, 2)  # Singleton sorting alone would select (0, 1).
    assert not state.purchased.any() and np.isnan(state.values).all()
    np.testing.assert_array_equal(field.covariance, original_covariance)
    # Construction consumes no outcomes or RNG, and resets covariance per batch.
    assert builder.batch(np.arange(4), np.array([4., 3., 2., 1.]), 2., 2) == batch


def test_grouped_payload_uses_all_entries_and_matches_dense_conditioning(task):
    task = replace(task, unit_of_entry=np.array([0, 0, 1, 2]),
                   unit_costs=np.ones(3), coordinates=task.coordinates[:3], budget_cap=2.)
    field = field_for([[1., 0.], [.8, .1], [1., 0.], [0., 1.]])
    # Unequal neural scales must be respected by the unit-level trace ratio.
    field.std *= np.array([2., .5, 3., .7])
    builder = ConditionalBatchBuilder(task, state_for(task), field, .1)
    scores = np.array([4., 3., 2.])
    assert builder.batch(np.arange(3), scores, 2., 2) == (0, 2)
    factors = field.factors
    covariance = factors @ factors.T + .01 * np.eye(4)
    selected = task.entries_for(0)
    conditional = covariance - covariance[:, selected] @ np.linalg.solve(
        covariance[np.ix_(selected, selected)], covariance[selected])
    scale = np.square(field.std / field.prior_std)
    ratios = [np.sum(np.diag(conditional)[task.entries_for(u)] * scale[task.entries_for(u)]) /
              np.sum(np.diag(covariance)[task.entries_for(u)] * scale[task.entries_for(u)])
              for u in (1, 2)]
    assert scores[2] * ratios[1] > scores[1] * ratios[0]


def test_rank_zero_preserves_sorting_and_heterogeneous_budget(task):
    state = state_for(task, (3,))
    builder = ConditionalBatchBuilder(task, state, field_for(np.zeros((4, 0))), .1)
    assert builder.batch(np.arange(3), np.array([4., 3., 2., 1.]), 4., 3) == (0, 1)
    assert builder.batch(np.arange(3), np.array([4., 3., 2., 1.]), .5, 3) == ()
    assert builder.batch(np.arange(3), np.array([4., 3., 2., 1.]), 7., 1) == (0,)


def test_redundancy_cannot_improve_a_negative_predicted_effect(task):
    task = replace(task, unit_costs=np.ones(4), budget_cap=2.)
    builder = ConditionalBatchBuilder(task, state_for(task),
        field_for([[1., 0.], [1., 0.], [0., 1.], [0., .5]]), .1)
    assert builder.batch(np.arange(4), np.array([4., -3., -4., -5.]), 2., 2) == (0, 2)


def test_shortlist_keeps_width_batch_count_cost_and_exploration_protocol(task):
    pytest.importorskip("torch")
    from methods.joint_acquisition.policy import JointPolicy
    task = replace(task, unit_costs=np.ones(4), budget_cap=2.)
    state = state_for(task)
    field = field_for([[1., 0.], [1., 0.], [0., 1.], [0., .5]])
    field.group_risks = np.ones(2) * 10
    model = SimpleNamespace(metadata={"model_kind": "joint"}, prior=SimpleNamespace(residual_std=.1),
        impacts=lambda task, state, field, units: np.array([[4., 4.], [3., 3.], [2., 2.], [1., 1.]])[units])
    outputs = []
    for construction in ("ranked", "conditional_covariance"):
        policy = JointPolicy(model, "joint_acquisition", dict(action_limit=2,
            batch_construction=construction, exploration_slot=False), np.random.default_rng(3))
        policy.reset(task, state)
        policy.batch_size = 2
        outputs.append(policy._shortlist(state, field, np.arange(4), 2.))
    assert outputs == [[(0, 1), (2, 3)], [(0, 2), (1, 3)]]
    assert all(len(batch) == 2 and task.unit_costs[list(batch)].sum() == 2.
               for batches in outputs for batch in batches)


def test_explicit_ranked_config_preserves_default_action_metadata_and_rng(task):
    pytest.importorskip("torch")
    from methods.joint_acquisition.policy import JointPolicy
    from test_joint_policy_controls import ObjectiveModel, controlled_task
    task = controlled_task(task)
    state = state_for(task)
    outputs = []
    for extras in ({}, {"batch_construction": "ranked"}):
        policy = JointPolicy(ObjectiveModel(), "jar_myopic", dict(action_limit=4,
            outcome_samples=2, exploration_slot=False, **extras), np.random.default_rng(1))
        policy.reset(task, state)
        action = policy.next_action(state, 2., np.zeros((5, 4)), "fixed_budget")
        outputs.append((action, policy.metadata, policy.snapshot()))
    assert outputs[0] == outputs[1]


def test_registered_intervention_changes_only_candidate_construction():
    from collectbench.selection_value_diagnostics import ARMS, arm_config
    base = dict(lookahead_depth=2, action_limit=3, outcome_samples=2, batch_fraction=.1)
    method, config, metadata = arm_config("jar_full_complementary", base)
    assert "jar_full_complementary" not in ARMS
    assert method == "joint_acquisition"
    assert config == dict(base, batch_construction="conditional_covariance")
    assert metadata["objective"] == "worst_group"
    assert metadata["root_risk_mode"] == "learned_sigma"
    assert "batch_construction" not in base
    with pytest.raises(ValueError, match="registered arms"):
        arm_config("jar_full", dict(base, batch_construction="conditional_covariance"))
