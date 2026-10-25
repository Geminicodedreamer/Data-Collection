"""Statistical-unit integrity and failure checks using complete synthetic grids."""
import copy
import csv
import json
from itertools import product

import numpy as np
import pytest

from collectbench.review_statistics import (aggregate_pairs, analyze_study,
    audit_matched_replay, exact_signed_rank, validate_records)


def fixture_panel():
    tasks = [dict(dataset="a", sample_id=r, master_seed=s) for r, s in product(("r0", "r1"), (0, 1))]
    registration = dict(base_panel=dict(tasks=tasks), adaptation=dict(training_seeds=[0, 1, 2]),
                        arms=["random", "asts_jar"], decoder_conditions=["frozen", "random_control"],
                        expected_pilot_trajectories=32)
    rows = []
    for r, s, arm, (condition, adaptation) in product(("r0", "r1"), (0, 1), ("random", "asts_jar"),
                [("frozen", 0), ("random_control", 0), ("random_control", 1), ("random_control", 2)]):
        # Both records share one true source cluster; repeats have different
        # measurements so treating them as independent changes signed ranks.
        control = 1 + .1 * adaptation + .01 * s
        delta = (-.2 if r == "r0" else .05) if arm == "asts_jar" else 0
        rows.append(dict(dataset="a", sample_id=r, selection_seed=str(s), selector=arm,
            decoder_condition=condition, adaptation_seed=str(adaptation), independent_unit="shared-subject",
            fixed_nmae=str(control + delta), rho="2", max_group_loss=".2", cost_total="4",
            paid_units="2", paid_entries="8", cumulative_direct_removal=".1", cumulative_remaining_change=".2"))
    return rows, registration


def test_exact_signed_ranks_ties_zeros_and_known_extreme():
    result = exact_signed_rank([-1, -2, -3, -4])
    assert result["p_two_sided"] == .125
    assert result["rank_biserial_improvement"] == 1
    assert exact_signed_rank([-1, 1, 0])["p_two_sided"] == 1
    assert exact_signed_rank([0, 0])["rank_biserial_improvement"] == 0
    # Tie-aware exact permutation, not the no-tie continuous approximation.
    assert exact_signed_rank([-1, -1, -1])["p_two_sided"] == .25
    with pytest.raises(ValueError, match="finite"):
        exact_signed_rank([np.nan])


def test_averages_repeats_before_records_and_preserves_source_units():
    rows, registration = fixture_panel()
    index, completeness = validate_records(rows, registration)
    records, pairs = aggregate_pairs(index)
    assert len(pairs) == 12 and len(records) == 2
    assert [r["repeats"] for r in records] == [6, 6]
    assert completeness["natural_source_units"] == 1
    np.testing.assert_allclose([r["delta_nmae"] for r in records], [-.2, .05])


@pytest.mark.parametrize("mutation,match", [
    (lambda rows: rows.pop(), "Incomplete"),
    (lambda rows: rows.append(copy.deepcopy(rows[0])), "Duplicate"),
    (lambda rows: rows[0].update(independent_unit="changed"), "Conflicting"),
    (lambda rows: rows[0].update(fixed_nmae="nan"), "Nonfinite"),
    (lambda rows: rows[0].update(paid_units="1.5"), "integer"),
])
def test_bad_evidence_rejected(mutation, match):
    rows, registration = fixture_panel()
    mutation(rows)
    with pytest.raises(ValueError, match=match):
        validate_records(rows, registration)


@pytest.mark.parametrize("field", ["cost_total", "paid_units", "paid_entries"])
def test_unequal_final_controls_rejected(field):
    rows, registration = fixture_panel()
    next(r for r in rows if r["selector"] == "asts_jar" and r["decoder_condition"] == "random_control")[field] = "5"
    index, _ = validate_records(rows, registration)
    with pytest.raises(ValueError, match="Unequal"):
        aggregate_pairs(index)


def test_changed_outcome_changes_summary_without_creating_more_samples(tmp_path):
    rows, registration = fixture_panel()
    (tmp_path / "registration.json").write_text(json.dumps(registration))
    analysis = tmp_path / "analysis"; analysis.mkdir()
    def write():
        with (analysis / "records.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    write()
    before = analyze_study(tmp_path, tmp_path / "out", draws=100, seed=2)
    changed = next(r for r in rows if r["selector"] == "asts_jar" and r["decoder_condition"] == "random_control")
    changed["fixed_nmae"] = str(float(changed["fixed_nmae"]) + 6)
    write()
    after = analyze_study(tmp_path, tmp_path / "out2", draws=100, seed=2)
    assert before["record_level"]["n"] == after["record_level"]["n"] == 2
    assert before["source_cluster_sensitivity"]["n"] == 1
    assert after["record_level"]["mean_delta"] == pytest.approx(before["record_level"]["mean_delta"] + .5)
    assert after["input_files"][1]["sha256"] != before["input_files"][1]["sha256"]
    assert after["adaptation_seed_summary"]["n"] == 3


def test_matched_replay_missing_and_altered_decomposition_rejected():
    rows = [dict(dataset="a", sample_id="r0", selector="asts_jar", decoder_condition="random_control",
                 state_origin=o, requested_fraction=f, adaptation_seed="0", selection_seed_count="2",
                 delta_fixed_nmae="-.3", delta_direct_removal=".1", delta_remaining_change=".2")
            for o, f in [("common_initial", "0.0"), ("random", "0.2"), ("jar_full", "0.2")]]
    kwargs = dict(treatment="asts_jar", condition="random_control", expected_records={("a", "r0")}, adaptation_seeds=["0"])
    assert audit_matched_replay(rows, **kwargs)["record_state_means"] == 3
    with pytest.raises(ValueError, match="grid missing"):
        audit_matched_replay(rows[:-1], **kwargs)
    rows[0]["delta_direct_removal"] = "2"
    with pytest.raises(ValueError, match="decomposition"):
        audit_matched_replay(rows, **kwargs)
