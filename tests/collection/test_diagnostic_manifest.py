from collections import Counter
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import json

import pytest

from collectbench.utils import digest, file_hash, read_json
from server.acquisition_diagnostics import build_manifest, checked_protocol, preflight, remap


RESULTS = Path(__file__).resolve().parents[2] / "results"


def test_published_panel_has_46_paired_tasks_with_three_selection_repetitions():
    manifest = build_manifest(RESULTS)
    assert manifest["expected_task_count"] == len(manifest["tasks"]) == 138
    assert manifest["selection_seeds"] == [0, 1, 2]
    assert manifest["checkpoint_training_master_seed"] == 0
    assert not manifest["thresholds_changed"] and not manifest["smoke"]
    assert Counter(task["dataset"] for task in manifest["tasks"]) == {
        "room_occupancy": 12, "occupancy_detection": 12, "movement_rss": 24,
        "metro_traffic": 12, "tetouan_power": 12, "seoul_bike": 12, "har": 54}
    protocols = read_json(RESULTS / "configuration/frozen_protocols.json")
    by_sample = {}
    for task in manifest["tasks"]:
        key = (task["dataset"], task["sample_id"])
        by_sample.setdefault(key, []).append(task)
        jar = checked_protocol(protocols["jar_" + task["dataset"]])
        baseline = checked_protocol(protocols["baseline_" + task["dataset"]])
        assert task["thresholds"] == jar["thresholds"][task["dataset"]]["medium"]
        assert task["thresholds"] == baseline["thresholds"][task["dataset"]]["medium"]
        assert task["config"]["groups"] == jar["quality_groups"] == baseline["quality_groups"]
        assert task["config"]["loss"] == jar["loss"] == baseline["loss"]
        assert task["split"] == "test" and task["config"]["mode"] == "fixed_budget"
        assert task["config"]["budget_fraction"] == .4
        assert task["config"]["initial_fraction"] == 0.
        assert task["provenance"]["selection_seed"] == task["master_seed"]
        assert task["provenance"]["checkpoint_training_master_seed"] == 0
        assert task["provenance"]["expected_data_identity"] == jar["data_identities"][task["dataset"]]
    assert len(by_sample) == 46
    for tasks in by_sample.values():
        assert {task["master_seed"] for task in tasks} == {0, 1, 2}
        assert len({task["jar_checkpoint_hash"] for task in tasks}) == 1
        assert len({task["asts_checkpoint_hash"] for task in tasks}) == 1


def test_smoke_manifest_maps_only_path_prefixes_and_preserves_checkpoint_identity():
    original = build_manifest(RESULTS, datasets=["movement_rss"], seeds=(0,), limit=1)
    mapped = build_manifest(RESULTS, datasets=["movement_rss"], seeds=(0,), limit=1,
                            mappings=[("/data4/ltfeng", "/scratch/user")], data_root="/scratch/data")
    a, b = original["tasks"][0], mapped["tasks"][0]
    assert mapped["smoke"] and mapped["expected_task_count"] == 1
    assert b["jar_checkpoint"].startswith("/scratch/user/")
    assert b["data_root"] == "/scratch/data"
    assert a["jar_checkpoint_hash"] == b["jar_checkpoint_hash"]
    assert a["provenance"] == b["provenance"]
    assert remap("/data4/ltfeng-other/a", [("/data4/ltfeng", "/new")]) == "/data4/ltfeng-other/a"
    assert remap("/a/b/c", [("/a", "/x"), ("/a/b", "/y")]) == "/y/c"


@pytest.mark.parametrize("kwargs", [{"seeds": ()}, {"seeds": (0, 0)}, {"seeds": (-1,)},
                                   {"limit": 0}, {"inla_threads": 0}, {"inla_timeout": 0}])
def test_invalid_manifest_resources_or_repetitions_fail(kwargs):
    with pytest.raises(ValueError):
        build_manifest(RESULTS, **kwargs)


def test_protocol_hash_and_split_are_verified():
    wrapper = deepcopy(read_json(RESULTS / "configuration/frozen_protocols.json")["jar_room_occupancy"])
    wrapper["data"]["loss"] = "tampered"
    with pytest.raises(ValueError, match="hash mismatch"):
        checked_protocol(wrapper)
    wrapper["data"]["selection_split"] = "test"
    wrapper["data"]["protocol_hash"] = digest({k: v for k, v in wrapper["data"].items() if k != "protocol_hash"})
    with pytest.raises(ValueError, match="development"):
        checked_protocol(wrapper)


def test_builder_rejects_disagreement_between_frozen_thresholds(monkeypatch):
    import server.acquisition_diagnostics as builder
    original = builder.read_json
    protocols = deepcopy(original(RESULTS / "configuration/frozen_protocols.json"))
    changed = protocols["baseline_room_occupancy"]["data"]
    changed["thresholds"]["room_occupancy"]["medium"]["global"] *= 2
    changed["protocol_hash"] = digest({k: v for k, v in changed.items() if k != "protocol_hash"})
    monkeypatch.setattr(builder, "read_json", lambda p: protocols if Path(p).name == "frozen_protocols.json" else original(p))
    with pytest.raises(ValueError, match="thresholds differ"):
        build_manifest(RESULTS, datasets=["room_occupancy"])


def test_preflight_verifies_shared_resources_once_and_checks_all_sample_ids(tmp_path, monkeypatch):
    import server.acquisition_diagnostics as builder
    import collectbench.data as data
    import methods.models as models

    jar, asts = tmp_path / "jar.npz", tmp_path / "asts.checkpoint"
    jar.write_bytes(b"jar fixture")
    asts.write_bytes(b"asts fixture")
    Path(str(asts) + ".collection.json").write_text(json.dumps(dict(
        checkpoint_hash=file_hash(asts), method="asts")))
    loaded, opened = [], []

    class Source:
        def __init__(self, dataset, split, root, layout):
            opened.append((dataset, split, root, layout))
            self.by_id = {"a": {}, "b": {}}

        def identity(self, full_hashes):
            assert full_hashes
            return {"data_hash": "expected"}

    monkeypatch.setattr(data, "SparseDataset", Source)
    monkeypatch.setattr(models, "load_model", lambda path, device: loaded.append((path, device)))
    monkeypatch.setattr(builder.shutil, "which", lambda name: "Rscript")
    monkeypatch.setattr(builder.subprocess, "run", lambda *args, **kwargs:
                        SimpleNamespace(returncode=0, stdout="25.10.19", stderr=""))
    task = dict(dataset="movement_rss", sample_id="a", data_root=str(tmp_path), layout="current",
                jar_checkpoint=str(jar), jar_checkpoint_hash=file_hash(jar),
                asts_checkpoint=str(asts), asts_checkpoint_hash=file_hash(asts),
                provenance={"expected_data_identity": {"data_hash": "expected"}})
    manifest = {"tasks": [task, dict(task, sample_id="b")]}
    result = preflight(manifest, "cpu")
    assert result["data_hashes_verified"] and result["checkpoints_verified"]
    assert len(opened) == len(loaded) == 1
    assert result["inla_version"] == "25.10.19"
    manifest["tasks"][1]["sample_id"] = "not_in_test"
    with pytest.raises(ValueError, match="sample panel missing"):
        preflight(manifest, "cpu")


def test_preflight_rejects_checkpoint_mismatch_before_loading_model(tmp_path, monkeypatch):
    import methods.models as models
    checkpoint = tmp_path / "bad.npz"
    checkpoint.write_bytes(b"wrong checkpoint")
    monkeypatch.setattr(models, "load_model", lambda *args, **kwargs: pytest.fail("must reject before model load"))
    with pytest.raises(ValueError, match="Checkpoint hash mismatch"):
        preflight({"tasks": [{"jar_checkpoint": str(checkpoint), "jar_checkpoint_hash": "expected"}]}, "cpu")
