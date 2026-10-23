"""Development-panel provenance and checkpoint-only preflight; no R runtime."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest

from collectbench.utils import atomic_json, digest, file_hash, read_json
from server import action_value_diagnostics as builder


RESULTS = Path(__file__).resolve().parents[2] / "results"


def test_published_development_panel_excludes_both_models_training_population():
    manifest = builder.build_manifest(RESULTS)
    builder.validate_manifest(manifest)
    assert manifest["expected_task_count"] == 159
    assert manifest["selection_seeds"] == [0, 1, 2]
    assert manifest["checkpoint_training_master_seed"] == 0
    assert not manifest["thresholds_changed"] and not manifest["inla_required"]
    assert manifest["test_records_evaluated"] == 0
    assert len(manifest["validation_panel"]["seoul_bike"]["ids"]) == 5
    assert len(manifest["validation_panel"]["seoul_bike"]["excluded_training_overlap_ids"]) == 3
    assert len(manifest["validation_panel"]["occupancy_detection"]["excluded_training_overlap_ids"]) == 5
    frozen = read_json(RESULTS / "configuration/frozen_protocols.json")
    checkpoints = {}
    for task in manifest["tasks"]:
        dataset = task["dataset"]
        jar = frozen["jar_" + dataset]["data"]
        assert task["split"] in ("val", "train_nested")
        assert task["split"] == task["config"]["split"] == jar["selection_sources"][dataset]["split"]
        assert task["sample_id"] in jar["selection_sources"][dataset]["ids"]
        assert task["thresholds"] == jar["thresholds"][dataset]["medium"]
        assert task["config"]["policy"] == jar["policy"]
        assert task["diagnostic"] == manifest["diagnostic"] == builder.DEFAULT_DIAGNOSTIC
        assert "sample_manifest" not in task["config"]
        for trained in task["provenance"]["checkpoint_training_records"].values():
            assert task["sample_id"] not in trained
        checkpoints.setdefault(dataset, set()).add((task["jar_checkpoint_hash"], task["asts_checkpoint_hash"]))
    assert all(len(hashes) == 1 for hashes in checkpoints.values())


def test_panel_is_metadata_only_stable_and_path_remap_preserves_identities():
    original = builder.build_manifest(RESULTS, datasets=["movement_rss"], seeds=(0,), limit=1)
    mapped = builder.build_manifest(RESULTS, datasets=["movement_rss"], seeds=(0,), limit=1,
        mappings=[("/data4/ltfeng", "/scratch")], data_root="/scratch/data")
    a, b = original["tasks"][0], mapped["tasks"][0]
    assert a["sample_id"] == b["sample_id"]
    assert a["provenance"] == b["provenance"]
    assert a["jar_checkpoint_hash"] == b["jar_checkpoint_hash"]
    assert b["jar_checkpoint"].startswith("/scratch/")
    assert b["data_root"] == "/scratch/data"
    assert set(original["source_files"]) == {
        "configuration/jar_configs.json", "configuration/frozen_protocols.json"}


@pytest.mark.parametrize("kwargs", [{"seeds": ()}, {"seeds": (0, 0)}, {"seeds": (-1,)},
    {"limit": 0}, {"datasets": []}, {"datasets": ["unknown"]},
    {"diagnostic": dict(builder.DEFAULT_DIAGNOSTIC, state_fractions=[.4])},
    {"diagnostic": dict(builder.DEFAULT_DIAGNOSTIC, max_single_units=0)}])
def test_invalid_registration_rejected(kwargs):
    with pytest.raises(ValueError):
        builder.build_manifest(RESULTS, **kwargs)


def test_test_split_and_training_overlap_rejected_even_if_manifest_says_development():
    manifest = builder.build_manifest(RESULTS, datasets=["movement_rss"], seeds=(0,), limit=1)
    bad = deepcopy(manifest)
    bad["tasks"][0]["split"] = "test"
    with pytest.raises(ValueError, match="forbid"):
        builder.validate_manifest(bad)
    bad = deepcopy(manifest)
    task = bad["tasks"][0]
    task["provenance"]["checkpoint_training_records"]["asts"].append(task["sample_id"])
    with pytest.raises(ValueError, match="overlaps"):
        builder.validate_manifest(bad)


def test_revised_thresholds_are_separate_and_reused_for_every_selector(tmp_path):
    from collectbench.threshold_revision import revise_thresholds, DECLARATION_SCHEMA
    parent = read_json(RESULTS / "configuration/frozen_protocols.json")["jar_room_occupancy"]["data"]
    declaration = dict(schema=DECLARATION_SCHEMA, basis="development_sensitivity", reason="test declaration",
        loss="nmae", scopes=[dict(dataset="room_occupancy", level="medium", groups=["columns_1"], floor=.01)])
    revised = revise_thresholds(parent, declaration)
    path = tmp_path / "separate_protocol.json"
    atomic_json(path, revised)
    manifest = builder.build_manifest(RESULTS, datasets=["room_occupancy"], threshold_protocol=path)
    assert manifest["thresholds_changed"]
    for task in manifest["tasks"]:
        assert task["thresholds"]["columns_1"] == .01
        assert task["provenance"]["threshold_parent_protocol_hash"] == parent["protocol_hash"]
        assert task["provenance"]["threshold_protocol_hash"] == revised["protocol_hash"]
        assert task["diagnostic"]["state_selectors"] == ["random", "asts", "jar_full"]
    assert parent["thresholds"]["room_occupancy"]["medium"]["columns_1"] == 1e-6
    revised["threshold_revision"]["parent_protocol_hash"] = "wrong"
    revised["protocol_hash"] = digest({k: v for k, v in revised.items() if k != "protocol_hash"})
    atomic_json(path, revised)
    with pytest.raises(ValueError, match="parent protocol"):
        builder.build_manifest(RESULTS, datasets=["room_occupancy"], threshold_protocol=path)


def _preflight_fixture(tmp_path, monkeypatch, dataset="movement_rss"):
    pytest.importorskip("torch")
    import collectbench.data as data
    import collectbench.development as development
    import methods.models as models
    from baselines.asts.baseline import ASTS
    manifest = builder.build_manifest(RESULTS, datasets=[dataset], seeds=(0,), limit=1)
    task = manifest["tasks"][0]
    expected = task["provenance"]["expected_data_identity"]
    split = "val" if task["split"] == "val" else "train"
    records = [dict(sample_id=s, split=split) for s in task["provenance"]["development_source"]["ids"]]
    opened, loaded, partitioned = [], [], []

    class Source:
        def __init__(self, dataset, split, root, layout):
            opened.append((dataset, split, root, layout))
            self.records = deepcopy(records)
            self.by_id = {r["sample_id"]: r for r in self.records}

        def identity(self, full_hashes):
            assert full_hashes
            return deepcopy(expected)

    def partition(source_records):
        partitioned.append(True)
        return [], source_records

    monkeypatch.setattr(data, "SparseDataset", Source)
    monkeypatch.setattr(development, "partition_training", partition)
    monkeypatch.setattr(models, "load_model", lambda path, device: loaded.append((path, device)))
    monkeypatch.setattr(ASTS, "load", lambda path: SimpleNamespace(config={"rate": .4}))
    for kind in ("jar", "asts"):
        path = tmp_path / (kind + ".checkpoint")
        path.write_bytes(kind.encode())
        task[kind + "_checkpoint"] = str(path)
        task[kind + "_checkpoint_hash"] = file_hash(path)
        metadata = dict(checkpoint_hash=file_hash(path), dataset=dataset, data_hash=expected["data_hash"],
            normalization_hash=expected["files"]["normalization.json"])
        ids = task["provenance"]["checkpoint_training_records"][kind]
        if kind == "jar":
            metadata.update(format_version="jar-v1", fit_split="train", record_ids=ids, neural_record_ids=ids,
                            source_index_hash=expected["files"]["index.jsonl"])
        else:
            metadata.update(method="asts", split="train", training_record_ids=ids)
        atomic_json(str(path) + (".json" if kind == "jar" else ".collection.json"), metadata)
    return manifest, opened, loaded, records, partitioned


@pytest.mark.parametrize("dataset", ["movement_rss", "seoul_bike"])
def test_preflight_checks_actual_development_partition_without_R(tmp_path, monkeypatch, dataset):
    import subprocess
    manifest, opened, loaded, records, partitioned = _preflight_fixture(tmp_path, monkeypatch, dataset)
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: pytest.fail("R or another subprocess must not be invoked"))
    report = builder.preflight(manifest, "cpu")
    assert report["actual_development_partitions_verified"] and report["checkpoints_verified"]
    assert report["test_records_evaluated"] == 0 and not report["inla_required"]
    assert len(opened) == len(loaded) == 1
    assert bool(partitioned) == (dataset == "seoul_bike")
    wanted = manifest["tasks"][0]["sample_id"]
    next(r for r in records if r["sample_id"] == wanted)["split"] = "test"
    with pytest.raises(ValueError, match="safe development partition"):
        builder.preflight(manifest, "cpu")


def test_preflight_rejects_changed_checkpoint_and_training_sidecar(tmp_path, monkeypatch):
    manifest, _, _, _, _ = _preflight_fixture(tmp_path, monkeypatch)
    task = manifest["tasks"][0]
    sidecar = Path(task["asts_checkpoint"] + ".collection.json")
    metadata = read_json(sidecar)
    metadata["training_record_ids"].append(task["sample_id"])
    atomic_json(sidecar, metadata)
    with pytest.raises(ValueError, match="training records differ"):
        builder.preflight(manifest, "cpu")
    task["jar_checkpoint_hash"] = "changed"
    with pytest.raises(ValueError, match="Checkpoint hash mismatch"):
        builder.preflight(manifest, "cpu")
