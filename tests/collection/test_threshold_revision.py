from copy import deepcopy
import json

import pytest

from collectbench.config import frozen_protocol
from collectbench.threshold_revision import DECLARATION_SCHEMA, main, revise_thresholds
from collectbench.utils import digest, file_hash


def protocol_fixture():
    protocol = dict(
        schema="collectbench-frozen-protocol-v1", selection_split="val", loss="nmae",
        selection_sources={"room": dict(split="val", ids=["dev0"]),
                           "metro": dict(split="train_nested", ids=["nested0"])},
        thresholds={"room": {"medium": {"global": .2, "columns_0": 1e-6, "default": .2},
                             "strict": {"global": .1, "columns_0": 1e-6, "default": .1}},
                    "metro": {"medium": {"global": .3, "columns_0": 1e-6, "default": .3}}},
        models=[dict(checkpoint="frozen.pt", checkpoint_hash="unchanged")],
        data_identities={"normalization": "unchanged"})
    protocol["protocol_hash"] = digest(protocol)
    return protocol


def declaration_fixture():
    return dict(schema=DECLARATION_SCHEMA, basis="development_sensitivity", loss="nmae",
                reason="Application-declared floor for a separately reported sensitivity condition",
                scopes=[dict(dataset="room", level="medium", floors={"columns_0": .02})])


def rehash(protocol):
    protocol["protocol_hash"] = digest({k: v for k, v in protocol.items() if k != "protocol_hash"})


def test_revision_preserves_inputs_and_every_unselected_contract_field():
    parent, declaration = protocol_fixture(), declaration_fixture()
    original_parent, original_declaration = deepcopy(parent), deepcopy(declaration)
    revised = revise_thresholds(parent, declaration)
    assert parent == original_parent and declaration == original_declaration
    assert revised["thresholds"]["room"]["medium"]["columns_0"] == .02
    assert revised["thresholds"]["room"]["strict"] == parent["thresholds"]["room"]["strict"]
    assert revised["thresholds"]["metro"] == parent["thresholds"]["metro"]
    for field in ("models", "data_identities", "selection_sources", "loss"):
        assert revised[field] == parent[field]
    revision = revised["threshold_revision"]
    assert revision["parent_protocol_hash"] == parent["protocol_hash"]
    assert revision["declaration_hash"] == digest(declaration)
    assert revision["changed_group_count"] == 1
    assert revision["test_records_evaluated"] == 0 and not revision["residuals_used"]
    assert revised["protocol_hash"] != parent["protocol_hash"]
    assert revised == revise_thresholds(parent, declaration)


def test_scalar_scope_uses_max_and_updates_only_global_alias():
    declaration = declaration_fixture()
    declaration["scopes"] = [dict(dataset="room", level="medium",
                                 groups=["global", "columns_0"], floor=.25)]
    revised = revise_thresholds(protocol_fixture(), declaration)
    assert revised["thresholds"]["room"]["medium"] == {
        "global": .25, "columns_0": .25, "default": .25}
    declaration["scopes"][0]["floor"] = .1
    revised = revise_thresholds(protocol_fixture(), declaration)
    assert revised["thresholds"]["room"]["medium"] == {
        "global": .2, "columns_0": .1, "default": .2}
    assert revised["threshold_revision"]["changed_group_count"] == 1


@pytest.mark.parametrize("floor", [0, -.1, float("nan"), float("inf"), True, ".02", None])
def test_rejects_invalid_floors_instead_of_selecting_a_default(floor):
    declaration = declaration_fixture()
    declaration["scopes"][0]["floors"]["columns_0"] = floor
    with pytest.raises(ValueError, match="finite positive"):
        revise_thresholds(protocol_fixture(), declaration)


@pytest.mark.parametrize("mutation", [
    "test_basis", "empty_reason", "missing_loss", "other_loss", "residual_input", "empty_scopes",
    "unknown_dataset", "unknown_level", "unknown_group", "default_alias", "duplicate_scope",
    "missing_groups", "duplicate_groups", "mixed_floors", "empty_floor_map", "wildcard",
])
def test_rejects_ambiguous_or_forbidden_declarations(mutation):
    declaration = declaration_fixture()
    scope = declaration["scopes"][0]
    if mutation == "test_basis": declaration["basis"] = "test_performance"
    elif mutation == "empty_reason": declaration["reason"] = " "
    elif mutation == "missing_loss": del declaration["loss"]
    elif mutation == "other_loss": declaration["loss"] = "exceedance"
    elif mutation == "residual_input": declaration["test_residuals"] = [0.]
    elif mutation == "empty_scopes": declaration["scopes"] = []
    elif mutation == "unknown_dataset": scope["dataset"] = "unknown"
    elif mutation == "unknown_level": scope["level"] = "unknown"
    elif mutation == "unknown_group": scope["floors"] = {"unknown": .02}
    elif mutation == "default_alias": scope["floors"] = {"default": .02}
    elif mutation == "duplicate_scope": declaration["scopes"].append(deepcopy(scope))
    elif mutation == "missing_groups": scope.pop("floors"); scope["floor"] = .02
    elif mutation == "duplicate_groups":
        scope.pop("floors"); scope.update(groups=["global", "global"], floor=.02)
    elif mutation == "mixed_floors": scope.update(groups=["global"], floor=.02)
    elif mutation == "empty_floor_map": scope["floors"] = {}
    else: scope["floors"] = {"*": .02}
    with pytest.raises(ValueError):
        revise_thresholds(protocol_fixture(), declaration)


@pytest.mark.parametrize("mutation", ["test", "missing", "empty_ids", "duplicate_ids", "malformed_source", "alias", "negative", "tampered"])
def test_rejects_unsafe_or_invalid_parent(mutation):
    parent = protocol_fixture()
    if mutation == "test": parent["selection_sources"]["room"]["split"] = "test"
    elif mutation == "missing": parent["selection_sources"].pop("room")
    elif mutation == "empty_ids": parent["selection_sources"]["room"]["ids"] = []
    elif mutation == "duplicate_ids": parent["selection_sources"]["room"]["ids"] = ["dev0", "dev0"]
    elif mutation == "malformed_source": parent["selection_sources"]["room"] = "test"
    elif mutation == "alias": parent["thresholds"]["room"]["medium"]["default"] = .9
    elif mutation == "negative": parent["thresholds"]["metro"]["medium"]["columns_0"] = -.1
    else: parent["thresholds"]["room"]["medium"]["global"] = .9
    if mutation != "tampered": rehash(parent)
    with pytest.raises(ValueError):
        revise_thresholds(parent, declaration_fixture())


def test_cli_writes_standard_protocol_with_parent_and_file_provenance(tmp_path, monkeypatch):
    from collectbench.data import SparseDataset

    def forbidden(*args, **kwargs):
        raise AssertionError("Threshold declaration must not read any train/val/test data")

    monkeypatch.setattr(SparseDataset, "__init__", forbidden)
    source, declaration, output = (tmp_path / name for name in ("parent.json", "floors.json", "revised.json"))
    source.write_text(json.dumps(protocol_fixture()), encoding="utf-8")
    declaration.write_text(json.dumps(declaration_fixture()), encoding="utf-8")
    originals = source.read_bytes(), declaration.read_bytes()
    args = ["--protocol", str(source), "--declaration", str(declaration), "--output", str(output)]
    main(args)
    revised = frozen_protocol(output)
    assert revised["threshold_revision"]["provenance"] == dict(
        protocol_file_sha256=file_hash(source), declaration_file_sha256=file_hash(declaration),
        protocol_key="protocol")
    assert (source.read_bytes(), declaration.read_bytes()) == originals
    original_output = output.read_bytes()
    with pytest.raises(SystemExit): main(args)
    assert output.read_bytes() == original_output
    for protected in (source, declaration):
        with pytest.raises(SystemExit): main(args[:-1] + [str(protected)])
    assert (source.read_bytes(), declaration.read_bytes()) == originals


def test_bundle_requires_explicit_parent_and_rejects_duplicate_json_fields(tmp_path):
    source, declaration, output = (tmp_path / name for name in ("bundle.json", "floors.json", "revised.json"))
    source.write_text(json.dumps({"first": {"data": protocol_fixture()},
                                  "second": {"data": protocol_fixture()}}), encoding="utf-8")
    declaration.write_text(json.dumps(declaration_fixture()), encoding="utf-8")
    args = ["--protocol", str(source), "--declaration", str(declaration), "--output", str(output)]
    with pytest.raises(SystemExit): main(args)
    assert not output.exists()
    main(args + ["--protocol-key", "second"])
    assert frozen_protocol(output)["threshold_revision"]["provenance"]["protocol_key"] == "second"
    other_output = tmp_path / "another.json"
    declaration.write_text('{"schema":"first","schema":"second"}', encoding="utf-8")
    with pytest.raises(SystemExit):
        main(args[:-1] + [str(other_output), "--protocol-key", "second"])
    assert not other_output.exists()


def test_further_revision_keeps_immediate_parent_identity():
    parent = revise_thresholds(protocol_fixture(), declaration_fixture())
    declaration = declaration_fixture()
    declaration["scopes"][0]["floors"]["columns_0"] = .03
    revised = revise_thresholds(parent, declaration)
    assert revised["threshold_revision"]["parent_protocol_hash"] == parent["protocol_hash"]
    assert parent["thresholds"]["room"]["medium"]["columns_0"] == .02
    assert revised["threshold_revision"]["changes"][0]["original_epsilon"] == .02
