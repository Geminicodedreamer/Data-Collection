from copy import deepcopy
import json

import numpy as np
import pytest

from collectbench.threshold_audit import (audit_thresholds, load_protocols, main,
                                         recompute_development_log)
from collectbench.utils import digest


def protocol_fixture():
    protocol = dict(schema="collectbench-frozen-protocol-v1", selection_split="val",
                    selection_sources={"movement_rss": dict(split="val", ids=["dev0", "dev1"])},
                    quality_groups=dict(columns=False, time_segments=0), loss="nmae", tolerance=1.,
                    thresholds={"movement_rss": {"medium": {
                        "global": .2, "columns_0": 1e-6, "default": .2}}})
    protocol["protocol_hash"] = digest(protocol)
    return protocol


def log_fixture():
    return dict(schema="collectbench-tuning-log-v1", trials=[
        dict(phase="threshold_reference", dataset="movement_rss", sample_id=f"dev{i}",
             split="val", level="medium", metrics={"group_losses": {"global": loss, "columns_0": 0.}})
        for i, loss in enumerate([.1, .3])])


def test_floor_audit_is_read_only_and_excludes_default_alias():
    protocol, log = protocol_fixture(), log_fixture()
    before = deepcopy(protocol)
    report = audit_thresholds(protocol, tuning_log=log)
    assert protocol == before
    assert report["group_count"] == 2 and report["floor_group_count"] == 1
    rows = {row["group"]: row for row in report["groups"]}
    assert rows["columns_0"]["risk_per_unit_group_error"] == 1e6
    assert rows["columns_0"]["development_group_loss"]["zero_count"] == 2
    assert rows["columns_0"]["matches_supplied_development_median"]
    assert rows["global"]["development_group_loss"]["median"] == .2
    assert not report["thresholds_modified"]


@pytest.mark.parametrize("mutation", ["test", "unknown_id", "duplicate", "negative"])
def test_rejects_untrusted_residual_inputs(mutation):
    log = log_fixture()
    if mutation == "test":
        log["trials"][0]["split"] = "test"
    elif mutation == "unknown_id":
        log["trials"][0]["sample_id"] = "heldout_test"
    elif mutation == "duplicate":
        log["trials"].append(deepcopy(log["trials"][0]))
    else:
        log["trials"][0]["metrics"]["group_losses"]["global"] = -1.
    with pytest.raises(ValueError):
        audit_thresholds(protocol_fixture(), tuning_log=log)


def test_rejects_tampered_protocol():
    protocol = protocol_fixture()
    protocol["thresholds"]["movement_rss"]["medium"]["global"] = .4
    with pytest.raises(ValueError, match="hash mismatch"):
        audit_thresholds(protocol)


def test_bundle_cli_preserves_protocol(tmp_path):
    path, output = tmp_path / "protocols.json", tmp_path / "audit.json"
    path.write_text(json.dumps({"jar": {"data": protocol_fixture()}}))
    original = path.read_bytes()
    main(["--protocol", str(path), "--output", str(output)])
    assert path.read_bytes() == original
    assert json.loads(output.read_text())["reports"]["jar"]["floor_group_count"] == 1
    assert list(load_protocols(path, "jar")) == ["jar"]
    with pytest.raises(SystemExit):
        main(["--protocol", str(path), "--output", str(path)])


def make_development_data(root):
    directory = root / "movement_rss"
    directory.mkdir()
    records = [dict(sample_id="train", split="train", start=0, stop=2),
               dict(sample_id="dev0", split="val", start=2, stop=4),
               dict(sample_id="dev1", split="val", start=4, stop=6),
               dict(sample_id="test", split="test", start=6, stop=8)]
    (directory / "index.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records))
    (directory / "metadata.json").write_text(json.dumps(dict(
        split_counts={"train": 1, "val": 2, "test": 1}, channels=["x", "y"])))
    (directory / "normalization.json").write_text(json.dumps(dict(
        fit_split="train", mean=[0., 0.], std=[1., 1.])))
    np.save(directory / "values.npy", np.arange(16.).reshape(8, 2))
    return directory


def test_recompute_never_evaluates_test_records(tmp_path, monkeypatch):
    from collectbench.data import SparseDataset
    directory = make_development_data(tmp_path)
    accessed = []
    original = SparseDataset.original

    def checked_original(self, index=0):
        record = self.record(index)
        assert record["split"] == "val"
        accessed.append(record["sample_id"])
        return original(self, index)

    monkeypatch.setattr(SparseDataset, "original", checked_original)
    suite = dict(datasets=["movement_rss"], cost_model="unit")
    protocol = protocol_fixture()
    first = recompute_development_log(protocol, suite, data_root=tmp_path)
    values = np.load(directory / "values.npy")
    values[6:] = 1e12
    np.save(directory / "values.npy", values)
    second = recompute_development_log(protocol, suite, data_root=tmp_path)
    assert first == second
    assert set(accessed) == {"dev0", "dev1"}
    assert first["test_records_evaluated"] == 0
    report = audit_thresholds(protocol, tuning_log=first)
    assert next(row for row in report["groups"] if row["group"] == "global")["development_group_loss"]["count"] == 2


def test_recompute_rejects_test_id_disguised_as_development(tmp_path):
    make_development_data(tmp_path)
    protocol = protocol_fixture()
    protocol["selection_sources"]["movement_rss"]["ids"].append("test")
    protocol["protocol_hash"] = digest({k: v for k, v in protocol.items() if k != "protocol_hash"})
    with pytest.raises(ValueError, match="safe development partition"):
        recompute_development_log(protocol, dict(datasets=["movement_rss"]), data_root=tmp_path)
