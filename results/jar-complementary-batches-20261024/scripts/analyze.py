#!/usr/bin/env python3
"""Descriptive paired analysis; selection seeds are averaged within source record."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path

import numpy as np


def read(path):
    return json.loads(path.read_text())


def save(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def csv_write(path, rows):
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]) if rows else ["status"])
        writer.writeheader()
        writer.writerows(rows)


def flatten(root, profile):
    return [dict(row, dataset=task["dataset"], sample_id=task["sample_id"], seed=task["master_seed"])
        for task in read(root / profile / "results.json")["results"] for row in task["rows"]]


def evidence(row, root, profile):
    # Original JSON keeps the exact server paths. Resolve only within the
    # supplied evidence root, so restored verification cannot read server files.
    original = Path(row["trajectory_dir"])
    phase_parent = next(p for p in original.parents if p.name == profile)
    relative = original.relative_to(phase_parent)
    directory = root / profile / relative
    metrics = read(directory / "metrics.json")
    return np.load(directory / metrics["evidence_file"], allow_pickle=False)


def key(row):
    return row["dataset"], row["sample_id"], row["seed"], row["budget_fraction"], row["selector"]


def means_by_record(rows, fields, strata):
    # First average selection repeats, then give each source record equal weight.
    per_record = defaultdict(list)
    for row in rows:
        per_record[tuple(row[f] for f in strata) + (row["sample_id"],)].append(row)
    records = [dict(zip(strata, k[:-1]), sample_id=k[-1], selection_repeats=len(v),
        **{f: float(np.mean([r[f] for r in v])) for f in fields}) for k, v in sorted(per_record.items())]
    grouped = defaultdict(list)
    for row in records:
        grouped[tuple(row[f] for f in strata)].append(row)
    groups = [dict(zip(strata, k), source_records=len(v),
        **{f: float(np.mean([r[f] for r in v])) for f in fields}) for k, v in sorted(grouped.items())]
    return records, groups


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--reference", type=Path)
    args = parser.parse_args()
    root = args.root
    reference = args.reference or root / "historical_reference"
    output = root / "analysis"
    output.mkdir(exist_ok=True)
    audits, control_checks, failures, paired_rows = [], [], [], []
    for profile in ("smoke", "pilot"):
        rows, old = flatten(root, profile), {key(r): r for r in flatten(reference, profile)}
        panels = defaultdict(list)
        for row in rows:
            if row["status"] != "completed":
                failures.append(dict(profile=profile, **row))
                continue
            panels[key(row)[:-1]].append(row)
            if row["selector"] not in ("random", "jar_full"):
                continue
            prior = old[key(row)]
            with evidence(row, root, profile) as current, evidence(prior, reference, profile) as previous:
                equal = {name: bool(np.array_equal(current[name], previous[name], equal_nan=True))
                    for name in ("predictions", "purchased", "masks", "costs", "reference", "scales")}
                delta = float(np.max(np.abs(current["predictions"] - previous["predictions"])))
            scalar_equal = {name: row[name] == prior[name] for name in ("fixed_nmae", "rho", "cost_total",
                "mask_hash", "prediction_hash", "max_group_loss", "initial_prediction_hash", "checkpoint_hash")}
            control_checks.append(dict(profile=profile, key=list(key(row)), arrays_equal=equal,
                metrics_equal=scalar_equal, max_prediction_difference=delta))
        for panel, selected in sorted(panels.items()):
            counts, entries, costs = [], [], []
            for row in selected:
                with evidence(row, root, profile) as data:
                    counts.append(int(data["purchased"][-1].sum()))
                    entries.append(int(data["masks"][-1].sum()))
                    costs.append(float(data["costs"][-1]))
                    assert np.all(data["unit_costs"] == 1.)
            audits.append(dict(profile=profile, dataset=panel[0], sample_id=panel[1], seed=panel[2],
                budget_fraction=panel[3], arms=[r["selector"] for r in selected], purchased_counts=counts,
                observed_entry_counts=entries, costs=costs, equal=(len(set(counts)) == len(set(entries)) == len(set(costs)) == 1)))
            if profile == "pilot" and len(selected) == 3:
                by_arm = {r["selector"]: r for r in selected}
                random, full, new = [by_arm[a] for a in ("random", "jar_full", "jar_full_complementary")]
                paired_rows.append(dict(dataset=panel[0], sample_id=panel[1], seed=panel[2], budget_fraction=panel[3],
                    random_nmae=random["fixed_nmae"], full_nmae=full["fixed_nmae"], complementary_nmae=new["fixed_nmae"],
                    delta_nmae_vs_full=new["fixed_nmae"]-full["fixed_nmae"], delta_nmae_vs_random=new["fixed_nmae"]-random["fixed_nmae"],
                    delta_rho_vs_full=new["rho"]-full["rho"], delta_rho_vs_random=new["rho"]-random["rho"],
                    delta_direct_vs_full=new["cumulative_direct_removal"]-full["cumulative_direct_removal"],
                    delta_remaining_vs_full=new["cumulative_remaining_change"]-full["cumulative_remaining_change"],
                    same_final_mask_as_full=int(new["mask_hash"] == full["mask_hash"])))
    assert all(r["equal"] and len(r["arms"]) == 3 for r in audits)
    assert all(all(r["arrays_equal"].values()) and all(r["metrics_equal"].values()) for r in control_checks)
    save(output / "purchase_audit.json", dict(status="passed", paired_panels=len(audits), panels=audits))
    save(output / "historical_control_comparison.json", dict(status="identical", reference_bundle="historical_reference",
        reference_code_commit="929cdaaf3230c66a784ff855b557474ed6ddd667", checked_trajectories=len(control_checks), checks=control_checks))
    save(output / "failures.json", failures)
    csv_write(output / "paired_seed_rows.csv", paired_rows)
    completed = [r for r in flatten(root, "pilot") if r["status"] == "completed"]
    fields = ["fixed_nmae", "rho", "max_group_loss", "cumulative_direct_removal", "cumulative_remaining_change",
              "column_coverage_range", "spatial_bin_hhi", "cost_total"]
    record_rows, groups = means_by_record(completed, fields, ["dataset", "budget_fraction", "selector"])
    csv_write(output / "trajectory_record_means.csv", record_rows)
    csv_write(output / "trajectory_dataset_means.csv", groups)
    pair_fields = [f for f in paired_rows[0] if f not in ("dataset", "sample_id", "seed", "budget_fraction")]
    pair_records, pair_groups = means_by_record(paired_rows, pair_fields, ["dataset", "budget_fraction"])
    csv_write(output / "paired_record_means.csv", pair_records)
    csv_write(output / "paired_dataset_means.csv", pair_groups)
    probe_rows = []
    probe_results = read(root / "pilot/matched_state_probes/results.json")["results"]
    for task in probe_results:
        for state in task["states"]:
            good = [a for a in state["actions"] if a["status"] == "completed"]
            random = [a for a in good if a["arm"] == "random"]
            assert len(random) == 4 and len(good) == 6
            assert len({len(a["units"]) for a in good}) == len({a["cost"] for a in good}) == 1
            baseline = {name: float(np.mean([a[name] for a in random]))
                for name in ("direct_removal", "remaining_change", "nmae_improvement", "rho_improvement")}
            baseline_nmae = float(np.mean([a["metrics"]["fixed_nmae"] for a in random]))
            seen = set()
            for membership in state["memberships"]:
                source = "initial" if membership["requested_fraction"] == 0 else membership["selector"]
                if source in seen:
                    continue
                seen.add(source)
                for action in good:
                    if action["arm"] == "random":
                        continue
                    row = dict(dataset=task["dataset"], sample_id=task["sample_id"], seed=task["master_seed"],
                        source=source, requested_fraction=membership["requested_fraction"], actual_fraction=state["actual_fraction"],
                        state_id=state["state_id"], selector=action["arm"], before_nmae=state["before"]["fixed_nmae"],
                        after_nmae=action["metrics"]["fixed_nmae"], random_after_nmae=baseline_nmae,
                        delta_nmae_vs_random=action["metrics"]["fixed_nmae"]-baseline_nmae,
                        direct_removal=action["direct_removal"], remaining_change=action["remaining_change"],
                        direct_advantage=action["direct_removal"]-baseline["direct_removal"],
                        remaining_advantage=action["remaining_change"]-baseline["remaining_change"],
                        rho_improvement_advantage=action["rho_improvement"]-baseline["rho_improvement"],
                        wins_vs_random_mean=float(action["metrics"]["fixed_nmae"] < baseline_nmae))
                    assert np.isclose(-row["delta_nmae_vs_random"], row["direct_advantage"]+row["remaining_advantage"])
                    probe_rows.append(row)
    csv_write(output / "matched_state_rows.csv", probe_rows)
    probe_fields = ["actual_fraction", "before_nmae", "after_nmae", "random_after_nmae", "delta_nmae_vs_random",
        "direct_removal", "remaining_change", "direct_advantage", "remaining_advantage", "rho_improvement_advantage", "wins_vs_random_mean"]
    probe_records, probe_groups = means_by_record(probe_rows, probe_fields, ["dataset", "source", "requested_fraction", "selector"])
    csv_write(output / "matched_record_means.csv", probe_records)
    csv_write(output / "matched_dataset_means.csv", probe_groups)
    save(output / "summary.json", dict(code_commit=read(root / "run-status.json")["code_commit"],
        pilot_verification=read(root / "pilot/verification.json"), smoke_verification=read(root / "smoke/verification.json"),
        control_trajectories_identical=len(control_checks), paired_panels=len(audits), failure_count=len(failures),
        trajectory_means=groups, paired_means=pair_groups, matched_means=probe_groups,
        aggregation="selection seeds within source record, then equal-weight records; four random actions averaged within matched state",
        timing=read(root / "timing.json")))
    # This report contains descriptive measurements; interpretation is written separately.
    lines = ["# JAR complementary batch development comparison", "",
        "R = Random, F = original Full-JAR, C = JAR with conditional-covariance batch construction.", "",
        "Each cell averages selection seeds 0/1 within each of two development records, then averages records. Lower NMAE and rho are better.", "",
        "| Dataset | Budget | R NMAE | F NMAE | C NMAE | C vs F | C vs R | R rho | F rho | C rho |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    by_group = {(g["dataset"], g["budget_fraction"], g["selector"]): g for g in groups}
    for pair in pair_groups:
        d, b = pair["dataset"], pair["budget_fraction"]
        r, f, c = [by_group[d, b, a] for a in ("random", "jar_full", "jar_full_complementary")]
        lines.append(f"| {d} | {b:.0%} | {r['fixed_nmae']:.6f} | {f['fixed_nmae']:.6f} | {c['fixed_nmae']:.6f} | "
            f"{(c['fixed_nmae']/f['fixed_nmae']-1)*100:+.2f}% | {(c['fixed_nmae']/r['fixed_nmae']-1)*100:+.2f}% | "
            f"{r['rho']:.4g} | {f['rho']:.4g} | {c['rho']:.4g} |")
    lines += ["", "## Matched-state gains relative to the four-random-batch mean", "",
        "All rows below compare C with random actions from the identical pre-action state. Positive direct/remaining advantage improves NMAE; negative delta NMAE is better. Source strata are kept separate.", "",
        "| Dataset | Source | Target fraction | C minus random NMAE | Direct advantage | Remaining advantage |",
        "|---|---|---:|---:|---:|---:|"]
    for row in probe_groups:
        if row["selector"] == "jar_full_complementary":
            lines.append(f"| {row['dataset']} | {row['source']} | {row['requested_fraction']:.0%} | "
                f"{row['delta_nmae_vs_random']:+.6f} | {row['direct_advantage']:+.6f} | {row['remaining_advantage']:+.6f} |")
    lines += ["", "These are local development observations with one frozen trained model per dataset; they do not establish final test or SOTA superiority.", ""]
    (output / "MEASUREMENTS.md").write_text("\n".join(lines))
    print(json.dumps(dict(status="passed", paired_panels=len(audits), unchanged_control_trajectories=len(control_checks),
        pilot_trajectories=len(completed), matched_states=sum(len(t["states"]) for t in probe_results)), indent=2))


if __name__ == "__main__":
    main()
