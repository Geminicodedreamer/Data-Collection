"""Freeze a separately identified, explicitly declared threshold sensitivity protocol.

This tool does not read data, residuals, or experiment results. A caller must
declare the positive normalized-loss floors and their dataset/level/group scope;
there is no default floor. Old protocols and existing outputs are never replaced.
Run ``python -m collectbench.threshold_revision --help`` for the CLI.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
import math
from numbers import Real
import os
from pathlib import Path

from .threshold_audit import _validate_protocol, load_protocols
from .utils import digest, file_hash


DECLARATION_SCHEMA = "collectbench-threshold-floor-declaration-v1"
REVISION_SCHEMA = "collectbench-threshold-revision-v1"


def _positive(value, name):
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a finite positive number")
    result = float(value)
    if not math.isfinite(result) or result <= 0:
        raise ValueError(f"{name} must be a finite positive number")
    return result


def _keys(mapping, required, optional=(), *, name):
    if not isinstance(mapping, dict):
        raise ValueError(f"{name} must be an object")
    if not set(required) <= mapping.keys() or set(mapping) - set(required) - set(optional):
        raise ValueError(f"Invalid fields in {name}")


def _checked_changes(protocol, declaration):
    _keys(declaration, {"schema", "basis", "reason", "loss", "scopes"}, name="declaration")
    if declaration["schema"] != DECLARATION_SCHEMA:
        raise ValueError("Expected a threshold floor declaration")
    if declaration["basis"] not in ("application_requirement", "development_sensitivity"):
        raise ValueError("Floor basis must be application_requirement or development_sensitivity")
    if not isinstance(declaration["reason"], str) or not declaration["reason"].strip():
        raise ValueError("An explicit reason for the declared floor is required")
    if declaration["loss"] != "nmae" or protocol.get("loss", "nmae") != "nmae":
        raise ValueError("This revision supports declared normalized MAE floors only")
    scopes = declaration["scopes"]
    if not isinstance(scopes, list) or not scopes:
        raise ValueError("At least one explicit dataset/level/group scope is required")
    changes, seen = [], set()
    for scope in scopes:
        _keys(scope, {"dataset", "level"}, {"groups", "floor", "floors"}, name="scope")
        dataset, level = scope["dataset"], scope["level"]
        if not isinstance(dataset, str) or dataset not in protocol["thresholds"]:
            raise ValueError(f"Unknown dataset scope: {dataset!r}")
        if not isinstance(level, str) or level not in protocol["thresholds"][dataset]:
            raise ValueError(f"Unknown threshold level: {level!r}")
        if "floors" in scope:
            if "groups" in scope or "floor" in scope:
                raise ValueError("Use either group floors or a scalar floor with explicit groups")
            floors = scope["floors"]
            if not isinstance(floors, dict) or not floors:
                raise ValueError("Group floors must be a nonempty mapping")
        else:
            if "groups" not in scope or "floor" not in scope:
                raise ValueError("A scalar floor requires explicit groups")
            groups = scope["groups"]
            if (not isinstance(groups, list) or not groups
                    or any(not isinstance(group, str) for group in groups)
                    or len(set(groups)) != len(groups)):
                raise ValueError("Groups must be a nonempty list of unique names")
            floors = {group: scope["floor"] for group in groups}
        thresholds = protocol["thresholds"][dataset][level]
        for group, value in floors.items():
            if not isinstance(group, str) or group not in thresholds or group == "default":
                raise ValueError(f"Unknown group or forbidden default alias: {group!r}")
            key = (dataset, level, group)
            if key in seen:
                raise ValueError("Repeated group scope could conceal conflicting floor declarations")
            seen.add(key)
            floor = _positive(value, "Declared floor")
            original = _positive(thresholds[group], "Original epsilon")
            revised = max(original, floor)
            changes.append(dict(dataset=dataset, level=level, group=group,
                                original_epsilon=original, declared_floor=floor,
                                revised_epsilon=revised, changed=revised != original))
    return sorted(changes, key=lambda item: (item["dataset"], item["level"], item["group"]))


def revise_thresholds(protocol, declaration, *, source_provenance=None):
    """Return a new frozen protocol without modifying either argument.

    The sole rule is ``epsilon_new = max(epsilon_parent, declared_floor)``.
    This is a separately identified sensitivity contract, not evidence that the
    new tolerance improves an algorithm. It must be applied to all compared
    methods and selection must be rerun; relabeling old decisions is insufficient.
    """
    if not isinstance(protocol, dict):
        raise ValueError("The parent protocol must be an object")
    sources = protocol.get("selection_sources")
    if not isinstance(sources, dict) or any(not isinstance(source, dict) for source in sources.values()):
        raise ValueError("The parent requires development selection source objects")
    _validate_protocol(protocol)
    thresholds = protocol.get("thresholds")
    if not isinstance(thresholds, dict) or not thresholds:
        raise ValueError("The parent must contain explicit dataset thresholds")
    for dataset, levels in thresholds.items():
        source = protocol.get("selection_sources", {}).get(dataset)
        if (not isinstance(source, dict) or source.get("split") not in ("val", "train_nested")
                or not isinstance(source.get("ids"), list) or not source["ids"]
                or any(not isinstance(item, str) or not item for item in source["ids"])
                or len(set(source["ids"])) != len(source["ids"])):
            raise ValueError(f"Parent requires explicit development selection provenance: {dataset}")
        if not isinstance(levels, dict) or not levels:
            raise ValueError("Parent threshold levels must be nonempty")
        for group_map in levels.values():
            if not isinstance(group_map, dict) or "global" not in group_map:
                raise ValueError("Parent thresholds require a global group")
            for value in group_map.values():
                _positive(value, "Parent threshold")
            if "default" in group_map and group_map["default"] != group_map["global"]:
                raise ValueError("The parent default alias must equal its global threshold")
    changes = _checked_changes(protocol, declaration)
    provenance = {} if source_provenance is None else deepcopy(source_provenance)
    _keys(provenance, set(), {"protocol_file_sha256", "declaration_file_sha256", "protocol_key"},
          name="source provenance")
    for key in ("protocol_file_sha256", "declaration_file_sha256"):
        value = provenance.get(key)
        if value is not None and (not isinstance(value, str) or len(value) != 64
                                  or any(char not in "0123456789abcdef" for char in value)):
            raise ValueError("Source file provenance requires SHA256 digests")
    if "protocol_key" in provenance and not isinstance(provenance["protocol_key"], str):
        raise ValueError("Source protocol key must be a string")
    revised = deepcopy(protocol)
    for change in changes:
        group_map = revised["thresholds"][change["dataset"]][change["level"]]
        group_map[change["group"]] = change["revised_epsilon"]
        if change["group"] == "global" and "default" in group_map:
            group_map["default"] = change["revised_epsilon"]
    revised["threshold_revision"] = dict(
        schema=REVISION_SCHEMA, parent_protocol_hash=protocol["protocol_hash"],
        rule="max(parent_epsilon, declared_floor)", declaration=deepcopy(declaration),
        declaration_hash=digest(declaration), changes=changes,
        changed_group_count=sum(change["changed"] for change in changes),
        provenance=provenance, test_records_evaluated=0, residuals_used=False,
        purpose="separate_threshold_sensitivity_protocol",
        comparison_requirements=[
            "Apply this same frozen threshold contract to every compared method.",
            "Rerun acquisition because thresholds can change purchase decisions.",
            "Retain the parent protocol and its results as a separate condition.",
            "Declared floors are not performance-selected or validated by this tool.",
        ])
    revised.pop("protocol_hash")
    revised["protocol_hash"] = digest(revised)
    _validate_protocol(revised)
    return revised


def _unique_json(path):
    def pairs_hook(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Repeated JSON field: {key}")
            result[key] = value
        return result
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=pairs_hook)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        'Declaration JSON: {"schema":"collectbench-threshold-floor-declaration-v1", '
        '"basis":"development_sensitivity", "reason":"Declared sensitivity contract", '
        '"loss":"nmae", "scopes":[{"dataset":"DATASET", "level":"medium", '
        '"floors":{"GROUP":POSITIVE_FLOOR}}]}. A scope may instead use '
        '"groups":["GROUP"], "floor":POSITIVE_FLOOR. No floor is chosen by the tool.'))
    parser.add_argument("--protocol", required=True, type=Path, help="Existing frozen protocol or bundle")
    parser.add_argument("--protocol-key", help="Required when a bundle contains more than one protocol")
    parser.add_argument("--declaration", required=True, type=Path, help="Explicit floor declaration JSON")
    parser.add_argument("--output", required=True, type=Path, help="New protocol file; must not exist")
    args = parser.parse_args(argv)
    if args.output.resolve() in (args.protocol.resolve(), args.declaration.resolve()):
        parser.error("The new protocol must not overwrite an input")
    if args.output.exists():
        parser.error("The new protocol output already exists; use a new output path")
    try:
        # Reject ambiguous duplicate keys before using the shared bundle loader.
        _unique_json(args.protocol)
        declaration = _unique_json(args.declaration)
        protocols = load_protocols(args.protocol, args.protocol_key)
        if len(protocols) != 1:
            parser.error("Select exactly one parent using --protocol-key")
        key, protocol = next(iter(protocols.items()))
        revised = revise_thresholds(protocol, declaration, source_provenance=dict(
            protocol_file_sha256=file_hash(args.protocol),
            declaration_file_sha256=file_hash(args.declaration), protocol_key=key))
        serialized = json.dumps(revised, sort_keys=True, indent=2, allow_nan=False) + "\n"
        args.output.parent.mkdir(parents=True, exist_ok=True)
        # Exclusive creation also prevents replacement if another writer wins a race.
        with args.output.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(serialized)
            handle.flush()
            os.fsync(handle.fileno())
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(dict(output=str(args.output), protocol_hash=revised["protocol_hash"],
                          parent_protocol_hash=protocol["protocol_hash"],
                          changed_groups=revised["threshold_revision"]["changed_group_count"])))
    return revised


if __name__ == "__main__":
    main()
