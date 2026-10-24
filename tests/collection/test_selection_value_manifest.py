"""Registration preserves published contracts without requiring other baselines."""
from copy import deepcopy
from pathlib import Path

import pytest

from collectbench.utils import read_json, digest, atomic_json
from server import selection_value_diagnostics as builder

RESULTS = Path(__file__).resolve().parents[2] / "results"


def test_pilot_preserves_jar_contract_and_registers_complete_controls():
    manifest = builder.build_manifest(RESULTS)
    builder.validate_manifest(manifest)
    assert manifest["expected_task_count"] == 28
    assert manifest["expected_trajectory_count"] == 504
    assert manifest["selection_value"]["budget_fractions"] == [.2, .4]
    assert manifest["matched_state_probes"]["state_fractions"] == [0., .2]
    original = read_json(RESULTS / "configuration/frozen_protocols.json")
    for task in manifest["tasks"]:
        frozen = original["jar_" + task["dataset"]]["data"]
        assert task["thresholds"] == frozen["thresholds"][task["dataset"]]["medium"]
        assert task["config"]["policy"] == frozen["policy"]
        model = next(m for m in frozen["models"] if m["kind"] == "joint" and m["master_seed"] == 0)
        assert task["jar_metadata_hash"] == digest({k: v for k, v in model["metadata"].items() if k != "checkpoint_hash"})
        assert task["sample_id"] not in task["provenance"]["checkpoint_training_records"]["jar"]
        assert "asts_checkpoint" not in task
        assert "sample_manifest" not in task["config"]
        assert task["config"]["verifier"]["enabled"] is False
    assert not manifest["thresholds_changed"]
    assert manifest["test_records_evaluated"] == 0


def test_smoke_and_remapping_keep_same_inputs():
    a = builder.build_manifest(RESULTS, profile="smoke")
    b = builder.build_manifest(RESULTS, profile="smoke", mappings=[("/data4/ltfeng", "/scratch")],
                               data_root="/scratch/prepared")
    assert a["expected_task_count"] == 1 and a["expected_trajectory_count"] == 9
    x, y = a["tasks"][0], b["tasks"][0]
    assert x["sample_id"] == y["sample_id"]
    assert x["provenance"] == y["provenance"]
    assert x["jar_checkpoint_hash"] == y["jar_checkpoint_hash"]
    assert y["data_root"] == "/scratch/prepared"
    assert y["jar_checkpoint"].startswith("/scratch/")


def test_explicit_complementarity_panel_preserves_original_tasks_and_defaults():
    original = builder.build_manifest(RESULTS)
    arms = ["random", "jar_full", "jar_full_complementary"]
    experiment = builder.build_manifest(RESULTS, arms=arms)
    assert experiment["tasks"] == original["tasks"]
    assert experiment["validation_panel"] == original["validation_panel"]
    assert experiment["selection_value"]["arms"] == arms
    assert experiment["expected_trajectory_count"] == 168
    assert original["expected_trajectory_count"] == 504
    with pytest.raises(ValueError, match="source arms"):
        builder.build_manifest(RESULTS, arms=["random", "jar_full_complementary"])


@pytest.mark.parametrize("kwargs", [dict(seeds=[]), dict(seeds=[0, 0]), dict(limit=0),
    dict(budgets=[.2]), dict(datasets=["missing"]), dict(profile="expanded")])
def test_invalid_registration_rejected(kwargs):
    with pytest.raises(ValueError):
        builder.build_manifest(RESULTS, **kwargs)


def test_no_nonjar_protocol_is_needed(tmp_path):
    target = tmp_path / "configuration"
    target.mkdir()
    atomic_json(target / "jar_configs.json", read_json(RESULTS / "configuration/jar_configs.json"))
    protocols = read_json(RESULTS / "configuration/frozen_protocols.json")
    atomic_json(target / "frozen_protocols.json", {k: v for k, v in protocols.items() if k.startswith("jar_")})
    manifest = builder.build_manifest(tmp_path)
    assert manifest["expected_task_count"] == 28


def test_reject_test_overlap_and_missing_pair_without_reselecting():
    manifest = builder.build_manifest(RESULTS, profile="smoke")
    changed = deepcopy(manifest)
    changed["tasks"][0]["split"] = "test"
    with pytest.raises(ValueError, match="forbidden"):
        builder.validate_manifest(changed)
    changed = deepcopy(manifest)
    spec = changed["tasks"][0]
    spec["provenance"]["checkpoint_training_records"]["jar"].append(spec["sample_id"])
    with pytest.raises(ValueError, match="overlaps"):
        builder.validate_manifest(changed)
    changed = deepcopy(manifest)
    changed["selection_seeds"].append(99)
    with pytest.raises(ValueError, match="Incomplete"):
        builder.validate_manifest(changed)


def test_changed_frozen_policy_is_rejected(tmp_path):
    target = tmp_path / "configuration"
    target.mkdir()
    configs = read_json(RESULTS / "configuration/jar_configs.json")
    configs["movement_rss"]["policy"]["outcome_samples"] += 1
    atomic_json(target / "jar_configs.json", configs)
    atomic_json(target / "frozen_protocols.json", read_json(RESULTS / "configuration/frozen_protocols.json"))
    with pytest.raises(ValueError, match="frozen policy"):
        builder.build_manifest(tmp_path, profile="smoke")
