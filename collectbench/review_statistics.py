"""Post-selection descriptive audit of the fixed JAR development panel.

No model fitting or outcome selection happens here. Repeated seeds are averaged
before statistical summaries; natural source clusters remain identifiable.
"""
from __future__ import annotations

import csv
import hashlib
import json
from collections import defaultdict
from itertools import product
from pathlib import Path

import numpy as np
from scipy.stats import rankdata


KEY = ("dataset", "sample_id", "selection_seed", "selector", "decoder_condition", "adaptation_seed")
NUMERIC = ("fixed_nmae", "rho", "max_group_loss", "cost_total", "paid_units", "paid_entries",
           "cumulative_direct_removal", "cumulative_remaining_change")
NOTICE = ("Post-selection descriptive analysis of the development panel used to choose the method. "
          "P-values and percentile bootstrap intervals are not independent confirmatory evidence. "
          "Adaptation seeds continue one pretrained checkpoint; they are not independent original training runs.")


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _number(row, key):
    value = float(row[key])
    if not np.isfinite(value):
        raise ValueError(f"Nonfinite {key}: {row}")
    return value


def _mean(values):
    return float(np.mean(list(values)))


def exact_signed_rank(differences):
    """Two-sided conditional sign-permutation Wilcoxon, including ties/zeros.

    Difference is treatment minus control (negative is better). Zero differences
    are omitted (Wilcox convention). Average ranks of ties are retained; the DP
    enumerates all sign assignments exactly rather than invoking asymptotics.
    """
    differences = np.asarray(differences, dtype=float)
    if differences.ndim != 1 or not np.isfinite(differences).all():
        raise ValueError("Expected finite one-dimensional paired differences")
    nz = differences[differences != 0]
    if not len(nz):
        return dict(n=len(differences), nonzero=0, zeros=len(differences), statistic=0.,
                    p_two_sided=1., rank_biserial_improvement=0., w_positive=0., w_negative=0.)
    ranks = rankdata(np.abs(nz), method="average")
    ranks2 = np.rint(2 * ranks).astype(int)
    counts = {0: 1}
    for rank in ranks2:
        updated = dict(counts)
        for subtotal, count in counts.items():
            updated[subtotal + int(rank)] = updated.get(subtotal + int(rank), 0) + count
        counts = updated
    total = int(ranks2.sum())
    positive2 = int(ranks2[nz > 0].sum())
    distance = abs(2 * positive2 - total)
    extreme = sum(count for subtotal, count in counts.items() if abs(2 * subtotal - total) >= distance)
    positive, negative = positive2 / 2., (total - positive2) / 2.
    return dict(n=len(differences), nonzero=len(nz), zeros=len(differences) - len(nz),
                statistic=min(positive, negative), p_two_sided=extreme / (2 ** len(nz)),
                rank_biserial_improvement=(negative - positive) / (negative + positive),
                w_positive=positive, w_negative=negative,
                assumptions="Conditional sign symmetry; dependence and post-selection invalidate confirmatory interpretation.")


def paired_summary(differences, *, draws=20000, seed=0):
    values = np.asarray(differences, dtype=float)
    if len(values) == 0 or draws < 100:
        raise ValueError("At least one pair and 100 bootstrap draws required")
    rng = np.random.default_rng(seed)
    boot = values[rng.integers(len(values), size=(draws, len(values)))].mean(axis=1)
    return dict(n=len(values), wins=int((values < 0).sum()), ties=int((values == 0).sum()),
                losses=int((values > 0).sum()), mean_delta=float(values.mean()), median_delta=float(np.median(values)),
                bootstrap_mean_ci95=np.quantile(boot, [.025, .975]).tolist(), bootstrap_draws=draws,
                signed_rank=exact_signed_rank(values))


def validate_records(rows, registration):
    """Reject duplicates/missing cells even if the apparent total count matches."""
    base = registration["base_panel"]
    tasks = {(str(t["dataset"]), str(t["sample_id"]), str(t["master_seed"])) for t in base["tasks"]}
    seeds = [str(s) for s in registration["adaptation"]["training_seeds"]]
    conditions = [(c, "0") for c in registration["decoder_conditions"] if c == "frozen"]
    conditions += [(c, s) for c in registration["decoder_conditions"] if c != "frozen" for s in seeds]
    expected = {(d, r, s, arm, c, a) for (d, r, s), arm, (c, a) in product(tasks, registration["arms"], conditions)}
    index, units = {}, {}
    for row in rows:
        key = tuple(str(row[k]) for k in KEY)
        if key in index:
            raise ValueError(f"Duplicate trajectory cell: {key}")
        for name in NUMERIC:
            value = _number(row, name)
            if name in ("paid_units", "paid_entries") and (value < 0 or not value.is_integer()):
                raise ValueError(f"Invalid integer count {name}: {value}")
            if name in ("fixed_nmae", "cost_total") and value < 0:
                raise ValueError(f"Negative {name}: {value}")
        record = key[:2]
        if not row.get("independent_unit"):
            raise ValueError(f"Missing source unit: {key}")
        if record in units and units[record] != row["independent_unit"]:
            raise ValueError(f"Conflicting source unit: {record}")
        units[record] = row["independent_unit"]
        index[key] = row
    missing, unexpected = expected - index.keys(), index.keys() - expected
    if missing or unexpected:
        raise ValueError(f"Incomplete trajectory grid: {len(missing)} missing {sorted(missing)[:2]}; "
                         f"{len(unexpected)} unexpected {sorted(unexpected)[:2]}")
    if len(expected) != int(registration["expected_pilot_trajectories"]):
        raise ValueError("Registration count disagrees with its factorial grid")
    selection_seeds = sorted({s for _, _, s in tasks})
    records = sorted(units)
    return index, dict(trajectories=len(rows), records=len(records), datasets=len({d for d, _ in records}),
                       natural_source_units=len({(d, u) for (d, _), u in units.items()}),
                       selection_repeats=len(selection_seeds), selectors=len(registration["arms"]),
                       decoder_instances_per_dataset=len(conditions),
                       decoder_instances=conditions, adaptation_seeds=seeds,
                       factorization=f"{len(records)} records x {len(selection_seeds)} selection repeats x "
                                     f"{len(registration['arms'])} selectors x {len(conditions)} decoder instances",
                       scope="Final trajectory records, not seven evaluation checkpoints or independent samples.")


def aggregate_pairs(index, *, treatment="asts_jar", control="random", condition="random_control"):
    cells = defaultdict(list)
    pairs = []
    for key, row in sorted(index.items()):
        d, record, selection, arm, c, adaptation = key
        if arm != treatment or c != condition:
            continue
        other_key = (d, record, selection, control, c, adaptation)
        if other_key not in index:
            raise ValueError(f"Missing matched control: {other_key}")
        other = index[other_key]
        for field in ("paid_units", "paid_entries", "cost_total"):
            if not np.isclose(_number(row, field), _number(other, field), rtol=0, atol=1e-10):
                raise ValueError(f"Unequal treatment/control {field}: {key}")
        p = dict(dataset=d, sample_id=record, independent_unit=row["independent_unit"],
                 selection_seed=selection, adaptation_seed=adaptation,
                 treatment_nmae=_number(row, "fixed_nmae"), control_nmae=_number(other, "fixed_nmae"),
                 delta_nmae=_number(row, "fixed_nmae") - _number(other, "fixed_nmae"),
                 delta_rho=_number(row, "rho") - _number(other, "rho"),
                 delta_direct_removal=_number(row, "cumulative_direct_removal") - _number(other, "cumulative_direct_removal"),
                 delta_remaining_change=_number(row, "cumulative_remaining_change") - _number(other, "cumulative_remaining_change"))
        pairs.append(p)
        cells[(d, record)].append(p)
    if not pairs:
        raise ValueError("Requested treatment/control/condition has no pairs")
    result = []
    for (d, record), values in sorted(cells.items()):
        item = dict(dataset=d, sample_id=record, independent_unit=values[0]["independent_unit"], repeats=len(values))
        for name in ("treatment_nmae", "control_nmae", "delta_nmae", "delta_rho", "delta_direct_removal", "delta_remaining_change"):
            item[name] = _mean(v[name] for v in values)
        result.append(item)
    return result, pairs


def hierarchical_interval(records, value, *, draws, seed, resample_datasets):
    """Resample dataset -> source cluster -> record after repeat averaging.

    Fixed-dataset mode omits the first resampling level. Sparse clusters mean
    both intervals are empirical sensitivity analyses, not coverage guarantees.
    """
    nested = defaultdict(lambda: defaultdict(list))
    for row in records:
        nested[row["dataset"]][row["independent_unit"]].append(float(value(row)))
    datasets = list(nested)
    arrays = [[np.asarray(v) for v in nested[d].values()] for d in datasets]
    rng = np.random.default_rng(seed)
    boot = []
    for _ in range(draws):
        chosen = rng.integers(len(arrays), size=len(arrays)) if resample_datasets else range(len(arrays))
        means = []
        for di in chosen:
            clusters = arrays[di]
            sampled = []
            for ci in rng.integers(len(clusters), size=len(clusters)):
                values = clusters[ci]
                sampled.extend(values[rng.integers(len(values), size=len(values))])
            means.append(np.mean(sampled))
        boot.append(np.mean(means))
    return dict(estimate=_mean(_mean(value(r) for r in records if r["dataset"] == d) for d in datasets),
                ci95=np.quantile(boot, [.025, .975]).tolist(), draws=draws,
                hierarchy="dataset/source-unit/record" if resample_datasets else "fixed-dataset/source-unit/record",
                clusters_by_dataset={d: len(nested[d]) for d in datasets},
                caveat="Only 1-2 source units per dataset here; no population coverage claim. Seeds already averaged.")


def audit_matched_replay(rows, *, treatment, condition, expected_records, adaptation_seeds):
    selected = [r for r in rows if r["selector"] == treatment and r["decoder_condition"] == condition]
    keys, records = set(), defaultdict(list)
    residual = 0.
    for row in selected:
        key = (row["dataset"], row["sample_id"], row["state_origin"], row["requested_fraction"], row["adaptation_seed"])
        if key in keys:
            raise ValueError(f"Duplicate matched-state cell: {key}")
        keys.add(key)
        if int(row["selection_seed_count"]) != 2:
            raise ValueError("Matched-state export does not contain both selection repeats")
        delta = _number(row, "delta_fixed_nmae")
        direct = _number(row, "delta_direct_removal")
        remaining = _number(row, "delta_remaining_change")
        residual = max(residual, abs(delta + direct + remaining))
        records[key[:4]].append((delta, direct, remaining))
    states = [("common_initial", "0.0"), ("random", "0.2"), ("jar_full", "0.2")]
    expected = {(d, r, o, f, a) for (d, r), (o, f), a in product(expected_records, states, adaptation_seeds)}
    if keys != expected:
        raise ValueError(f"Matched-state grid missing {len(expected - keys)} or unexpected {len(keys - expected)} cells")
    if residual > 1e-9:
        raise ValueError(f"Matched-state decomposition fails: max residual {residual}")
    strata = []
    for origin, fraction in states:
        averaged = [np.mean(values, axis=0) for key, values in records.items() if key[2:] == (origin, fraction)]
        values = np.asarray(averaged)
        strata.append(dict(state_origin=origin, requested_fraction=float(fraction), records=len(values),
                           mean_delta_nmae=float(values[:, 0].mean()), wins=int((values[:, 0] < 0).sum()),
                           mean_delta_direct_removal=float(values[:, 1].mean()),
                           mean_delta_remaining_change=float(values[:, 2].mean())))
    return dict(status="complete_exported_summary", source_rows=len(selected), record_state_means=len(records),
                max_decomposition_residual=residual, strata=strata,
                interpretation="Positive direct/remaining deltas mean greater improvement; their sum is minus final NMAE delta.",
                equality_evidence="Export contains treatment root_cost but no random root cost/count or state/mask hashes. "
                                  "Equal cost/count and identical paid state cannot be independently certified from this CSV; "
                                  "restore raw matched-state evidence to verify them. Four random probes are locally averaged.")


def analyze_study(study_root, output, *, draws=20000, seed=20261025, treatment="asts_jar", control="random", condition="random_control"):
    study_root, output = Path(study_root), Path(output)
    analysis = study_root / "analysis" if (study_root / "analysis").is_dir() else study_root
    registration_path = study_root / "registration.json"
    if not registration_path.exists():
        registration_path = study_root.parent / "registration.json"
    registration = json.loads(registration_path.read_text(encoding="utf-8"))
    records_path = analysis / "records.csv"
    rows = read_csv(records_path)
    index, completeness = validate_records(rows, registration)
    record_means, pairs = aggregate_pairs(index, treatment=treatment, control=control, condition=condition)
    by_cluster, by_dataset = defaultdict(list), defaultdict(list)
    for row in record_means:
        by_cluster[(row["dataset"], row["independent_unit"])].append(row["delta_nmae"])
        by_dataset[row["dataset"]].append(row)
    # Original published score uses one fixed per-dataset denominator: the
    # original frozen Random dataset mean, not the current decoder's Random.
    denominators = {}
    for dataset in by_dataset:
        vals = [float(r["fixed_nmae"]) for r in rows if r["dataset"] == dataset and
                r["decoder_condition"] == "frozen" and r["selector"] == control]
        denominators[dataset] = _mean(vals)
        if denominators[dataset] <= 0:
            raise ValueError(f"Nonpositive frozen control normalization: {dataset}")
    for row in record_means:
        row["normalized_delta"] = row["delta_nmae"] / denominators[row["dataset"]]
    dataset_rows = []
    for dataset, records in sorted(by_dataset.items()):
        dataset_rows.append(dict(dataset=dataset, records=len(records), source_units=len({r["independent_unit"] for r in records}),
                                 treatment_nmae=_mean(r["treatment_nmae"] for r in records),
                                 control_nmae=_mean(r["control_nmae"] for r in records),
                                 mean_delta_nmae=_mean(r["delta_nmae"] for r in records),
                                 frozen_random_denominator=denominators[dataset],
                                 normalized_delta=_mean(r["normalized_delta"] for r in records)))
    seed_rows, dataset_seed_rows = [], []
    for adaptation in sorted({p["adaptation_seed"] for p in pairs}):
        matched = [p for p in pairs if p["adaptation_seed"] == adaptation]
        for dataset in sorted(by_dataset):
            values = [p for p in matched if p["dataset"] == dataset]
            dataset_seed_rows.append(dict(dataset=dataset, adaptation_seed=adaptation,
                treatment_nmae=_mean(p["treatment_nmae"] for p in values),
                control_nmae=_mean(p["control_nmae"] for p in values),
                delta_nmae=_mean(p["delta_nmae"] for p in values)))
        seed_rows.append(dict(adaptation_seed=adaptation,
            macro_treatment_score=_mean(_mean(p["treatment_nmae"] for p in matched if p["dataset"] == d) / denominators[d] for d in by_dataset),
            macro_control_score=_mean(_mean(p["control_nmae"] for p in matched if p["dataset"] == d) / denominators[d] for d in by_dataset),
            macro_delta_nmae=_mean(_mean(p["delta_nmae"] for p in matched if p["dataset"] == d) for d in by_dataset)))
    seed_summary = dict(n=len(seed_rows), interpretation="Adaptation replicates only; original pretrained checkpoint shared.")
    for name in ("macro_treatment_score", "macro_control_score", "macro_delta_nmae"):
        a = np.array([r[name] for r in seed_rows])
        seed_summary[name] = dict(mean=float(a.mean()), sample_sd=float(a.std(ddof=1)) if len(a) > 1 else None)
    dataset_seed_summary = []
    for dataset in sorted(by_dataset):
        values = [r for r in dataset_seed_rows if r["dataset"] == dataset]
        item = dict(dataset=dataset, adaptation_seeds=len(values))
        for name in ("treatment_nmae", "control_nmae", "delta_nmae"):
            a = np.array([r[name] for r in values])
            item[name + "_mean"] = float(a.mean())
            item[name + "_sample_sd"] = float(a.std(ddof=1)) if len(a) > 1 else None
        dataset_seed_summary.append(item)
    summary = dict(schema="jar-review-statistics-v1", interpretation=NOTICE,
        contrast=dict(treatment=treatment, control=control, decoder_condition=condition, direction="negative NMAE delta favors treatment"),
        completeness=completeness, matched_final_cost_count=dict(pairs=len(pairs), equal_paid_units=True, equal_paid_entries=True, equal_cost_total=True),
        record_level=paired_summary([r["delta_nmae"] for r in record_means], draws=draws, seed=seed),
        source_cluster_sensitivity=paired_summary([_mean(v) for v in by_cluster.values()], draws=draws, seed=seed + 1),
        dataset_macro_delta=hierarchical_interval(record_means, lambda r: r["delta_nmae"], draws=draws, seed=seed + 2, resample_datasets=True),
        dataset_macro_normalized_delta=hierarchical_interval(record_means, lambda r: r["normalized_delta"], draws=draws, seed=seed + 3, resample_datasets=True),
        fixed_dataset_normalized_delta=hierarchical_interval(record_means, lambda r: r["normalized_delta"], draws=draws, seed=seed + 4, resample_datasets=False),
        normalization="Each dataset divided by its original frozen Random mean; same denominator for both arms. Equal dataset weighting.",
        adaptation_seed_summary=seed_summary, bootstrap_seed=seed,
        relative_macro_score_reduction=1 - seed_summary["macro_treatment_score"]["mean"] / seed_summary["macro_control_score"]["mean"],
        limitations=["Candidate selected on this same development panel across 24 combinations.",
                     "Four datasets each contribute two records from one natural source unit.",
                     "Only one pretrained parent per dataset; three continuations do not measure full training variability.",
                     "Existing primary trajectories cover 40% budget only."])
    replay_path = analysis / "matched_state_source_rows.csv"
    if replay_path.exists():
        summary["matched_state"] = audit_matched_replay(read_csv(replay_path), treatment=treatment, condition=condition,
            expected_records={(r["dataset"], r["sample_id"]) for r in record_means},
            adaptation_seeds=sorted({p["adaptation_seed"] for p in pairs}))
    else:
        summary["matched_state"] = dict(status="not_supplied")
    inputs = [registration_path, records_path] + ([replay_path] if replay_path.exists() else [])
    summary["input_files"] = [dict(path=str(p.resolve()), sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in inputs]
    output.mkdir(parents=True, exist_ok=True)
    for name, table in (("record_pairs.csv", record_means), ("dataset_pairs.csv", dataset_rows),
                        ("adaptation_seeds.csv", seed_rows), ("dataset_adaptation_seeds.csv", dataset_seed_rows),
                        ("dataset_seed_summary.csv", dataset_seed_summary)):
        with (output / name).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(table[0])); writer.writeheader(); writer.writerows(table)
    (output / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    (output / "REPORT.md").write_text(render_report(summary), encoding="utf-8")
    return summary


def render_report(summary):
    lines = ["# JAR reviewer statistical audit", "", summary["interpretation"], "",
             "## Repeated runs and source units", "", summary["completeness"]["factorization"] + ".",
             f"Natural source units: {summary['completeness']['natural_source_units']}. "
             "Final matched spend, paid-unit count and payload-entry count are equal.", "",
             "## Paired NMAE (treatment minus control)", "",
             "| Aggregation | n | Wins | Mean delta | Median delta | Exact two-sided p | Rank-biserial improvement |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for label, key in (("Record (descriptive)", "record_level"), ("Natural-unit means (sensitivity)", "source_cluster_sensitivity")):
        s = summary[key]; w = s["signed_rank"]
        lines.append(f"| {label} | {s['n']} | {s['wins']} | {s['mean_delta']:.8f} | {s['median_delta']:.8f} | {w['p_two_sided']:.8f} | {w['rank_biserial_improvement']:.6f} |")
    lines += ["", "These p-values are descriptive diagnostics, not evidence of independent statistical significance.", "",
              "## Bootstrap sensitivity", ""]
    for key in ("dataset_macro_delta", "dataset_macro_normalized_delta", "fixed_dataset_normalized_delta"):
        s = summary[key]
        lines.append(f"- {key}: {s['estimate']:.8f}; empirical 95% interval [{s['ci95'][0]:.8f}, {s['ci95'][1]:.8f}]; {s['hierarchy']}.")
    lines += ["", summary["normalization"], "", "## Adaptation seeds", "", json.dumps(summary["adaptation_seed_summary"], indent=2), "",
              "## Matched-state decomposition", "", json.dumps(summary["matched_state"], indent=2), "", "## Limits", ""]
    lines += ["- " + item for item in summary["limitations"]]
    return "\n".join(lines) + "\n"
