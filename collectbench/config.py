from __future__ import annotations
from copy import deepcopy
from itertools import product
from pathlib import Path
import yaml
from .utils import ROOT, digest, read_json
from .data import DATASETS

def merge(base, overlay):
    result = deepcopy(base)
    for key, value in overlay.items():
        result[key] = merge(result[key], value) if key in result and isinstance(result[key], dict) and isinstance(value, dict) and value else deepcopy(value)
    return result

def load_suite(path, _seen=None):
    path = Path(path).resolve()
    seen = set() if _seen is None else _seen
    if path in seen: raise ValueError("Cyclic suite inheritance")
    seen.add(path)
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict): raise ValueError("Suite must be a YAML mapping")
    parent = data.pop("extends", None)
    if parent: data = merge(load_suite(path.parent/parent, seen), data)
    if data.get("protocol") != "quality-acquisition-v1": raise ValueError("Unsupported protocol")
    if data.get("mode") not in ("fixed_quality", "fixed_budget", "exact", "audit_calibration", "preflight"):
        raise ValueError("Unknown collection protocol mode")
    if any(d not in DATASETS for d in data.get("datasets", [])): raise ValueError("Unknown dataset")
    if data.get("strict") and data.get("loss", "nmae")=="nmae" and any(d!="bsds500" for d in data.get("datasets", [])):
        raise ValueError("Strict MAE suite includes data without declared known bounds")
    if data.get("strict") and ("no_audit" in data.get("methods", []) or not data.get("verifier", {}).get("enabled", True)):
        raise ValueError("Strict suite disables its required verifier")
    if any(not isinstance(s, int) or s<0 for s in data.get("master_seeds", [0])):
        raise ValueError("Master seeds must be nonnegative integers")
    for key in ("budget_fraction","initial_fraction"):
        if key in data and not 0.<=float(data[key])<=1.: raise ValueError(f"{key} must lie in [0,1]")
    for key in ("count","max_regenerations"):
        if key in data.get("candidates",{}) and int(data["candidates"][key])<(0 if key=="max_regenerations" else 1): raise ValueError(f"Invalid candidate {key}")
    for key in ("lookahead_depth","action_limit","batch_size"):
        if key in data.get("policy",{}) and int(data["policy"][key])<1: raise ValueError(f"Invalid policy {key}")
    if any(m in ("pga_dps","physense","dspo","sgp_aipp","asts") for m in data.get("methods",[])) and (data.get("cost_model","unit")!="unit" or data.get("bundle_size",1)!=1):
        raise ValueError("Native reference selectors retain unit costs and native purchase units")
    from methods.joint_acquisition import METHODS as JOINT_METHODS, MODEL_KINDS
    if any(m in JOINT_METHODS for m in data.get("methods", [])):
        if any(k not in MODEL_KINDS for k in data.get("reconstructors", [])):
            raise ValueError("Joint selectors require joint reconstructors; use separate suites for historical/native comparisons")
        if data.get("mode") == "exact":
            raise ValueError("Joint selectors do not implement finite-model exact planning")
    if "jar_frozen_order" in data.get("methods", []) and data.get("mode") != "fixed_budget":
        raise ValueError("Frozen-order diagnostic requires fixed-budget mode")
    data["suite_path"] = str(path)
    return data

def set_dotted(mapping, key, value):
    pieces = key.split(".")
    target = mapping
    for piece in pieces[:-1]: target = target.setdefault(piece, {})
    target[pieces[-1]] = value

def variants(config):
    if config.get("_resolved_variant"):
        return [deepcopy(config)]
    scans = config.get("scans", {})
    grid = config.get("cartesian_grid", {})
    base = deepcopy(config)
    for key in ("scans", "cartesian_grid", "joint_configs"): base.pop(key, None)
    bases = []
    for values in product(*grid.values()) if grid else [()]:
        variant = deepcopy(base)
        assignments = dict(zip(grid, values))
        for name, value in assignments.items(): set_dotted(variant, name, value)
        variant["grid_assignments"] = assignments
        bases.append(variant)
    result = []
    for variant in bases:
        if not scans:
            variant["variant_id"] = digest(variant.get("grid_assignments", {}))[:12]
            result.append(variant)
        else:
            for name, values in scans.items():
                for value in values:
                    item = deepcopy(variant)
                    set_dotted(item, name, value)
                    item["variant_id"] = digest([item.get("grid_assignments"), name, value])[:12]
                    item["scan"] = dict(parameter=name, value=value)
                    result.append(item)
    for overlay in config.get("joint_configs", []):
        variant = merge(base, overlay); variant["variant_id"] = digest(overlay)[:12]; variant["joint_intervention"] = deepcopy(overlay)
        result.append(variant)
    return result

def protocol_hash(config):
    ignored = {"suite_path", "output", "resume", "execution", "environment_paths"}
    return digest({k:v for k,v in config.items() if k not in ignored})

def frozen_protocol(path):
    value = read_json(path)
    if value.get("schema") != "collectbench-frozen-protocol-v1" or value.get("selection_split") not in ("val", "train_nested"):
        raise ValueError("A genuine train/validation-frozen protocol is required")
    recorded = value.pop("protocol_hash")
    if digest(value) != recorded:
        raise ValueError("Frozen protocol hash mismatch")
    value["protocol_hash"] = recorded
    return value
