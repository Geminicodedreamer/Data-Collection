"""Read-only audit of frozen quality thresholds and development residuals.

Run ``python -m collectbench.threshold_audit --help`` for the standalone CLI.
This module never fits thresholds from test records and never writes a protocol.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from copy import deepcopy
from pathlib import Path

import numpy as np

from .utils import atomic_json, digest, file_hash, read_json


def _validate_protocol(protocol):
    if protocol.get("schema") != "collectbench-frozen-protocol-v1":
        raise ValueError("A frozen collection protocol is required")
    if protocol.get("selection_split") not in ("val", "train_nested"):
        raise ValueError("Threshold selection must use validation or nested training")
    payload = {key: value for key, value in protocol.items() if key != "protocol_hash"}
    if protocol.get("protocol_hash") != digest(payload):
        raise ValueError("Frozen protocol hash mismatch")
    for source in protocol.get("selection_sources", {}).values():
        if source.get("split") not in ("val", "train_nested"):
            raise ValueError("Frozen selection source includes a forbidden split")


def load_protocols(path, protocol_key=None):
    """Load one frozen protocol or the uploaded ``frozen_protocols.json`` bundle."""
    raw = read_json(path)
    if raw.get("schema") == "collectbench-frozen-protocol-v1":
        if protocol_key is not None:
            raise ValueError("--protocol-key is only valid for a protocol bundle")
        protocols = {"protocol": raw}
    else:
        protocols = {
            key: value["data"] for key, value in raw.items()
            if isinstance(value, dict) and isinstance(value.get("data"), dict)
            and value["data"].get("schema") == "collectbench-frozen-protocol-v1"
        }
        if protocol_key is not None:
            if protocol_key not in protocols:
                raise ValueError(f"Unknown protocol key: {protocol_key}")
            protocols = {protocol_key: protocols[protocol_key]}
    if not protocols:
        raise ValueError("No frozen protocols found")
    for protocol in protocols.values():
        _validate_protocol(protocol)
    return protocols


def _reference_trials(protocol, tuning_log):
    if tuning_log is None:
        return []
    if tuning_log.get("schema") != "collectbench-tuning-log-v1":
        raise ValueError("Expected a collection tuning log, not evaluation results")
    trials, seen = [], set()
    for trial in tuning_log.get("trials", []):
        if trial.get("phase") != "threshold_reference":
            continue
        if trial.get("split") not in ("val", "train_nested"):
            raise ValueError("Test/unknown-split residuals are forbidden in threshold audits")
        dataset = trial["dataset"]
        source = protocol.get("selection_sources", {}).get(dataset)
        if source is None:
            raise ValueError(f"No frozen selection provenance for {dataset}")
        if trial["split"] != source["split"] or trial["sample_id"] not in source["ids"]:
            raise ValueError("Reference trial is outside the frozen development source")
        if trial["level"] not in protocol["thresholds"].get(dataset, {}):
            raise ValueError("Reference trial has an unknown threshold level")
        key = (dataset, trial["level"], trial["sample_id"])
        if key in seen:
            raise ValueError("Duplicate reference trial would reweight development records")
        seen.add(key)
        trials.append(trial)
    return trials


def _distribution(values, floor):
    a = np.asarray(values, dtype=float)
    if not len(a):
        return None
    if not np.isfinite(a).all() or np.any(a < 0):
        raise ValueError("Development losses must be finite and nonnegative")
    quantiles = np.quantile(a, [0., .1, .25, .5, .75, .9, 1.])
    return dict(count=len(a), zero_count=int(np.count_nonzero(a == 0)),
                below_floor_count=int(np.count_nonzero(a < floor)),
                mean=float(a.mean()), minimum=float(quantiles[0]), p10=float(quantiles[1]),
                p25=float(quantiles[2]), median=float(quantiles[3]), p75=float(quantiles[4]),
                p90=float(quantiles[5]), maximum=float(quantiles[6]))


def audit_thresholds(protocol, *, tuning_log=None, minimum_threshold=1e-6):
    """Return an audit; ``protocol`` and its thresholds are never changed.

    ``minimum_threshold`` is the caller-declared historical floor. Older frozen
    protocols do not record it, so the report labels it explicitly. Residual
    distributions describe the supplied development log, which can be a subset;
    a different median is not by itself proof that the original freeze was wrong.
    """
    _validate_protocol(protocol)
    floor = float(minimum_threshold)
    if not np.isfinite(floor) or floor <= 0:
        raise ValueError("The historical floor must be positive and finite")
    residuals = defaultdict(list)
    for trial in _reference_trials(protocol, tuning_log):
        for name, loss in trial["metrics"]["group_losses"].items():
            residuals[(trial["dataset"], trial["level"], name)].append(float(loss))
    rows, levels = [], []
    for dataset, level_map in sorted(protocol["thresholds"].items()):
        for level, thresholds in sorted(level_map.items()):
            group_values = {name: float(value) for name, value in thresholds.items() if name != "default"}
            if not group_values or any(not np.isfinite(v) or v <= 0 for v in group_values.values()):
                raise ValueError("Every frozen group threshold must be positive and finite")
            largest = max(group_values.values())
            for name, epsilon in sorted(group_values.items()):
                distribution = _distribution(residuals[(dataset, level, name)], floor)
                row = dict(dataset=dataset, level=level, group=name, epsilon=epsilon,
                           at_or_below_declared_floor=bool(epsilon <= floor * (1 + 1e-12)),
                           risk_per_unit_group_error=1. / epsilon,
                           amplification_relative_to_largest_epsilon=largest / epsilon,
                           development_group_loss=distribution)
                if distribution is not None:
                    row["median_with_declared_floor"] = max(distribution["median"], floor)
                    row["matches_supplied_development_median"] = bool(np.isclose(
                        epsilon, row["median_with_declared_floor"], rtol=1e-8, atol=1e-12))
                rows.append(row)
            levels.append(dict(dataset=dataset, level=level, groups=len(group_values),
                               floor_groups=[name for name, value in group_values.items()
                                            if value <= floor * (1 + 1e-12)],
                               epsilon_ratio_max_to_min=largest / min(group_values.values())))
    return dict(schema="collectbench-threshold-audit-v1", protocol_hash=protocol["protocol_hash"],
                thresholds_modified=False, test_records_evaluated=0,
                declared_historical_floor=floor, historical_floor_source="caller_argument",
                development_log_supplied=tuning_log is not None,
                development_log_hash=digest(tuning_log) if tuning_log is not None else None,
                group_count=len(rows), floor_group_count=sum(r["at_or_below_declared_floor"] for r in rows),
                levels=levels, groups=rows,
                interpretation=[
                    "rho is max_g loss_g/epsilon_g. Small epsilon can change which group drives selection.",
                    "Inverse epsilon is sensitivity of a group's ratio; it is not necessarily sensitivity of the maximum.",
                    "A floor hit identifies a contract review point, not proof that the threshold is invalid.",
                    "The default threshold is an alias and is excluded from group counts.",
                    "Residual summaries use only the supplied development trials; a subset may not reproduce the frozen median.",
                    "Select any revised tolerance rule using application needs and train/validation data, then freeze a separate protocol for all methods before testing.",
                    "Changing reported metrics does not undo decisions already made using these thresholds.",
                ])


def recompute_development_log(protocol, suite, *, data_root=None, limit=None):
    """Re-evaluate the existing interpolation/mean reference on development only.

    This is a new diagnostic run, not an assertion of exact historical replay.
    The supplied suite declares the tuning seed, reference and record limit.
    No checkpoint is trained, selected, or modified.
    """
    from .config import merge, protocol_hash
    from .data import SparseDataset, build_task
    from .development import partition_training
    from .oracle import ObservationOracle
    from .quality import evaluate
    from .utils import seed_for
    from .workflows import data_root_for, reference_reconstruction

    _validate_protocol(protocol)
    if limit is not None and limit < 1:
        raise ValueError("Record limit must be positive")
    root = data_root_for(suite, data_root)
    seed = int(suite.get("tuning_seed", 20261020))
    reference_kind = suite.get("threshold_reference", "interpolation")
    if reference_kind not in ("interpolation", "mean"):
        raise ValueError("Only existing interpolation/mean threshold references are supported")
    trials, provenance = [], {}
    datasets = suite.get("datasets", list(protocol["thresholds"]))
    for dataset in datasets:
        if dataset not in protocol["thresholds"]:
            raise ValueError(f"Dataset not present in frozen protocol: {dataset}")
        selection = protocol.get("selection_sources", {}).get(dataset)
        if selection is None:
            raise ValueError("Development recomputation requires frozen selection IDs")
        split = selection["split"]
        source = SparseDataset(dataset, "val" if split == "val" else "train", root,
                               suite.get("data_layout", "current"))
        if split == "train_nested":
            _, records = partition_training(source.records)
            source.records = records
            source.by_id = {r["sample_id"]: r for r in records}
        if not set(selection["ids"]).issubset(source.by_id):
            raise ValueError("Frozen selection IDs are outside the safe development partition")
        expected_files = protocol.get("data_identities", {}).get(dataset, {}).get("files", {})
        for filename in ("index.jsonl", "normalization.json"):
            if filename in expected_files and file_hash(source.directory / filename) != expected_files[filename]:
                raise ValueError(f"Development provenance mismatch: {dataset}/{filename}")
        records = sorted((source.by_id[s] for s in selection["ids"]),
                         key=lambda record: digest([seed, record["sample_id"]]))
        effective_limit = limit if limit is not None else suite.get("tuning_records")
        if effective_limit is not None:
            if int(effective_limit) < 1:
                raise ValueError("Record limit must be positive")
            records = records[:int(effective_limit)]
        if not records:
            raise ValueError("No safe development records")
        provenance[dataset] = dict(split=split, ids=[r["sample_id"] for r in records])
        for record in records:
            for level, fraction in (("loose", .2), ("medium", .4), ("strict", .6)):
                if level not in protocol["thresholds"][dataset]:
                    continue
                cfg = merge(suite, dict(mode="fixed_budget", strict=False, budget_fraction=fraction,
                                       initial_fraction=0., groups=deepcopy(protocol.get("quality_groups", {})),
                                       loss=protocol.get("loss", "nmae"), tolerance=protocol.get("tolerance", 1.)))
                task, reference, _ = build_task(source, record["sample_id"], 1., cfg, seed)
                oracle = ObservationOracle(task, reference)
                order = np.random.default_rng(seed_for(seed, task.task_id, "reference")).permutation(task.n_units)
                chosen, remaining = [], oracle.remaining_budget
                for unit in order:
                    if task.unit_costs[unit] <= remaining + 1e-9:
                        chosen.append(int(unit))
                        remaining -= task.unit_costs[unit]
                if chosen:
                    oracle.acquire(np.asarray(chosen, dtype=int), "acquisition")
                state = oracle.state()
                prediction = reference_reconstruction(task, state, reference_kind)
                trials.append(dict(phase="threshold_reference", dataset=dataset,
                                   sample_id=record["sample_id"], level=level, split=split,
                                   cost=state.cost_total, metrics=evaluate(prediction, reference, task, state)))
    return dict(schema="collectbench-tuning-log-v1", purpose="read_only_threshold_diagnostic",
                protocol_hash=protocol["protocol_hash"], tuning_config_hash=protocol_hash(suite),
                matches_historical_tuning_config=protocol_hash(suite) == protocol.get("tuning_config_hash"),
                threshold_reference=reference_kind, tuning_seed=seed, selection_sources=provenance,
                test_records_evaluated=0, trials=trials)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", required=True, type=Path)
    parser.add_argument("--protocol-key", help="Select one entry of an uploaded protocol bundle")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--minimum-threshold", type=float, default=1e-6,
                        help="Historical floor to audit; does not change frozen epsilon")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--tuning-log", type=Path, help="Existing train/validation tuning_log.json")
    source.add_argument("--recompute", action="store_true", help="Recompute development reference residuals")
    parser.add_argument("--suite", type=Path, help="Existing YAML suite required for --recompute")
    parser.add_argument("--data-root", type=Path)
    parser.add_argument("--limit", type=int, help="Explicit development subset size per dataset")
    args = parser.parse_args(argv)
    if args.recompute and args.suite is None:
        parser.error("--recompute requires --suite")
    if not args.recompute and any(x is not None for x in (args.suite, args.data_root, args.limit)):
        parser.error("--suite, --data-root and --limit require --recompute")
    if args.output.resolve() in {p.resolve() for p in (args.protocol, args.tuning_log, args.suite) if p}:
        parser.error("Audit output must not overwrite its input")
    protocols = load_protocols(args.protocol, args.protocol_key)
    log = read_json(args.tuning_log) if args.tuning_log else None
    if log is not None and len(protocols) != 1:
        parser.error("Select one --protocol-key when supplying a tuning log")
    suite = None
    if args.recompute:
        from .config import load_suite
        suite = load_suite(args.suite)
    reports = {}
    for key, protocol in protocols.items():
        current_log = recompute_development_log(protocol, suite, data_root=args.data_root,
                                               limit=args.limit) if args.recompute else log
        report = audit_thresholds(protocol, tuning_log=current_log, minimum_threshold=args.minimum_threshold)
        if args.recompute:
            report["recomputed_development_log"] = current_log
        reports[key] = report
    atomic_json(args.output, dict(schema="collectbench-threshold-audit-bundle-v1",
                                  input_sha256=file_hash(args.protocol), reports=reports))
    print(f"Wrote {len(reports)} read-only threshold audit(s) to {args.output}")


if __name__ == "__main__":
    main()
