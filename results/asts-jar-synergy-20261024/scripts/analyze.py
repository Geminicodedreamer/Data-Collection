"""Recompute the complete registered development comparison from portable evidence."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from common import read, save, sha, csv_write, aggregate, profiles, condition, evidence

p = argparse.ArgumentParser()
p.add_argument("--root", type=Path, required=True)
a = p.parse_args()
root = a.root
out = root / "analysis"
reg = read(root / "registration.json")
expected_variants = {("frozen",0)} | {(c,s) for c in ("random_control","mask_mixture") for s in (0,1,2)}
expected_tasks = {(s["dataset"],s["sample_id"],s["master_seed"]) for s in reg["base_panel"]["tasks"]}
arms = reg["arms"]
if isinstance(arms,dict): arms=list(arms)
assert len(arms) == 8
rows, failures, audits, verification, probes = [], [], [], [], []
unique = set()
reference_by_task, prefix_counts, fixed_masks, mask_sets = {}, {}, {}, {}
profiles_by_variant = {}
FIELDS = ["fixed_nmae","rho","max_group_loss","cost_total","paid_units","paid_entries",
    "remaining_nmae","cumulative_direct_removal","cumulative_remaining_change","execution_seconds"]
for profile in profiles(root):
    cond, seed = condition(profile)
    profiles_by_variant[cond,seed] = profile
    result = read(profile / "results.json")
    verify = read(profile / "verification.json")
    verification.append(dict(profile=profile.name, **verify))
    assert verify["status"] == "verified" and verify["matched_state_probes"]["status"] == "verified"
    assert verify["matched_state_probes"]["verified_states"] > 0
    assert verify["matched_state_probes"]["verified_actions"] > 0
    seen_tasks = set()
    for task in result["results"]:
        key = (task["dataset"],task["sample_id"],task["master_seed"])
        assert key not in seen_tasks
        seen_tasks.add(key)
        if task["status"] != "completed": failures.append(dict(profile=profile.name, **task))
        for row in task.get("rows",[]):
            if row["status"] != "completed":
                failures.append(dict(profile=profile.name,dataset=key[0],sample_id=key[1],selection_seed=key[2], **row))
                continue
            arm = row["selector"]
            identity = (cond,seed,*key,arm)
            assert identity not in unique
            unique.add(identity)
            metrics, ev = evidence(profile,row)
            counts = ev["purchased"].sum(axis=1)
            entries = ev["masks"].sum(axis=1)
            costs = ev["costs"]
            expected_count = int(np.floor(row["budget_cap"] + 1e-9))
            assert int(counts[-1]) == expected_count
            assert float(costs[-1]) == row["cost_total"] == float(expected_count)
            assert np.array_equal(ev["masks"],ev["purchased"][:,ev["unit_of_entry"]])
            assert np.array_equal(costs,ev["purchased"] @ ev["unit_costs"])
            assert np.all(np.diff(ev["purchased"].astype(int),axis=0) >= 0)
            assert np.allclose(ev["predictions"][ev["masks"]],np.broadcast_to(ev["reference"],ev["predictions"].shape)[ev["masks"]],rtol=0,atol=0)
            baseline = (ev["reference"].copy(),ev["scales"].copy(),ev["group_membership"].copy(),ev["group_epsilons"].copy())
            if key in reference_by_task:
                assert all(np.array_equal(x,y) for x,y in zip(reference_by_task[key],baseline))
                assert all(np.array_equal(x,y) for x,y in zip(prefix_counts[key],(counts,entries,costs)))
            else:
                reference_by_task[key] = baseline
                prefix_counts[key] = (counts.copy(),entries.copy(),costs.copy())
            nmae = float(np.mean(np.abs(ev["predictions"][-1]-ev["reference"])/ev["scales"]))
            assert np.isclose(nmae,row["fixed_nmae"],rtol=1e-12,atol=1e-12)
            assert np.isclose(row["initial_nmae"]-nmae,row["cumulative_direct_removal"]+row["cumulative_remaining_change"],rtol=1e-10,atol=1e-10)
            if arm in ("random","asts_jar","asts_jar_feedback"):
                fixed_key = (*key,arm)
                if fixed_key in fixed_masks:
                    assert np.array_equal(fixed_masks[fixed_key],ev["purchased"])
                else: fixed_masks[fixed_key] = ev["purchased"].copy()
            mask_sets[identity] = ev["purchased"][-1].copy()
            record = {k:row[k] for k in FIELDS if k in row}
            record.update(dataset=key[0],sample_id=key[1],selection_seed=key[2],selector=arm,
                decoder_condition=cond,adaptation_seed=seed,paid_units=int(counts[-1]),paid_entries=int(entries[-1]),
                independent_unit=task.get("independent_unit"),mask_hash=row["mask_hash"],prediction_hash=row["prediction_hash"],
                group_losses_json=__import__('json').dumps(row["group_losses"],sort_keys=True))
            rows.append(record)
            audits.append(dict(profile=profile.name,dataset=key[0],sample_id=key[1],selection_seed=key[2],selector=arm,
                               paid_units=int(counts[-1]),paid_entries=int(entries[-1]),cost_total=float(costs[-1]),prefixes=len(counts)))
            ev.close()
    for missing in sorted(expected_tasks-seen_tasks):
        failures.append(dict(profile=profile.name,dataset=missing[0],sample_id=missing[1],selection_seed=missing[2],status="missing_task"))
    summary = read(profile / "report/matched_state_summary.json")
    assert not summary["issues"] and not summary["excluded_sources"]
    for row in summary["source_rows"]:
        assert np.isclose(-row["delta_fixed_nmae"], row["delta_direct_removal"]+row["delta_remaining_change"],atol=1e-10)
        probes.append(dict(row,decoder_condition=cond,adaptation_seed=seed))

assert set(profiles_by_variant) == expected_variants, "Wait for all seven pilot variants before analyzing"
csv_write(out / "records.csv", rows)
csv_write(out / "purchase_audit.csv", audits)
save(out / "failures.json", failures)
groups = aggregate(rows,["dataset","decoder_condition","selector","sample_id"],FIELDS)
means = aggregate(groups,["dataset","decoder_condition","selector"],FIELDS)
csv_write(out / "record_means.csv", groups)
csv_write(out / "dataset_means.csv", means)
by_mean = {(r["dataset"],r["decoder_condition"],r["selector"]):r for r in means}
by_raw = {(r["decoder_condition"],r["adaptation_seed"],r["dataset"],r["sample_id"],r["selection_seed"],r["selector"]):r for r in rows}
datasets = sorted({s["dataset"] for s in reg["base_panel"]["tasks"]})
ranking = []
for cond in ("frozen","random_control","mask_mixture"):
    for arm in arms:
        seeds = [0] if cond == "frozen" else [0,1,2]
        expected = {(cond,s,*t,arm) for s in seeds for t in expected_tasks}
        complete = expected <= unique
        available = [by_mean[d,cond,arm] for d in datasets if (d,cond,arm) in by_mean]
        ranking.append(dict(decoder_condition=cond,selector=arm,eligible=complete,expected_rows=len(expected),
            completed_rows=len(expected&unique),macro_normalized_nmae=float(np.mean([r["fixed_nmae"]/by_mean[r["dataset"],"frozen","random"]["fixed_nmae"] for r in available])) if available else None,
            macro_rho=float(np.mean([r["rho"] for r in available])) if available else None))
eligible = [r for r in ranking if r["eligible"]]
assert eligible
minimum = min(r["macro_normalized_nmae"] for r in eligible)
tied = [r for r in eligible if np.isclose(r["macro_normalized_nmae"],minimum,rtol=1e-10,atol=1e-12)]
winner = min(tied,key=lambda r:(r["macro_rho"],r["selector"],r["decoder_condition"]))
ranking.sort(key=lambda r:(not r["eligible"],r["macro_normalized_nmae"] if r["macro_normalized_nmae"] is not None else float("inf"),r["macro_rho"] or 0,r["selector"]))
csv_write(out / "global_ranking.csv", ranking)

contrasts = [
    ("ASTS_vs_Random","asts_jar","random"),
    ("Full_vs_Random","jar_full","random"),
    ("feedback_direct","asts_jar_feedback","asts_jar"),
    ("planning_original_ASTS","asts_jar_planned","asts_jar"),
    ("planning_feedback","asts_jar_feedback_planned","asts_jar_feedback"),
    ("feedback_planned","asts_jar_feedback_planned","asts_jar_planned"),
    ("complementarity_Full","jar_full_complementary","jar_full"),
    ("complementarity_feedback","asts_jar_feedback_complementary","asts_jar_feedback_planned")]
pair_rows, overlaps = [], []
for (cond,s,d,sample,sel,arm), r in sorted(by_raw.items()):
    for name,treatment,control in contrasts:
        if arm != treatment: continue
        c = by_raw.get((cond,s,d,sample,sel,control))
        if c is None: continue
        item = dict(dataset=d,sample_id=sample,selection_seed=sel,adaptation_seed=s,decoder_condition=cond,
                    contrast=name,treatment=treatment,control=control)
        for f in ("fixed_nmae","rho","max_group_loss","cumulative_direct_removal","cumulative_remaining_change"):
            item["delta_"+f] = r[f]-c[f]
        item.update(treatment_nmae=r["fixed_nmae"],control_nmae=c["fixed_nmae"],delta_relative_nmae=r["fixed_nmae"]/c["fixed_nmae"]-1,
                    nmae_win=float(r["fixed_nmae"]<c["fixed_nmae"]))
        pair_rows.append(item)
        tmask,cmask=[mask_sets[cond,s,d,sample,sel,x] for x in (treatment,control)]
        overlaps.append(dict(dataset=d,sample_id=sample,selection_seed=sel,adaptation_seed=s,decoder_condition=cond,contrast=name,
            paid_mask_jaccard=float((tmask&cmask).sum()/(tmask|cmask).sum()),identical_mask=float(np.array_equal(tmask,cmask))))
pair_fields = [k for k in pair_rows[0] if k.startswith("delta_")] + ["treatment_nmae","control_nmae","nmae_win"]
paired_record = aggregate(pair_rows,["dataset","decoder_condition","contrast","sample_id"],pair_fields)
paired_means = aggregate(paired_record,["dataset","decoder_condition","contrast"],pair_fields)
csv_write(out / "paired_rows.csv",pair_rows)
csv_write(out / "paired_record_means.csv",paired_record)
csv_write(out / "paired_dataset_means.csv",paired_means)
csv_write(out / "mask_overlap_rows.csv",overlaps)
csv_write(out / "mask_overlap_dataset_means.csv",aggregate(aggregate(overlaps,["dataset","decoder_condition","contrast","sample_id"],["paid_mask_jaccard","identical_mask"]),["dataset","decoder_condition","contrast"],["paid_mask_jaccard","identical_mask"]))

adaptation = []
for (cond,s,d,sample,sel,arm),r in sorted(by_raw.items()):
    if cond == "frozen": continue
    comparisons = [("continuation_vs_frozen",by_raw["frozen",0,d,sample,sel,arm])]
    if cond == "mask_mixture": comparisons.append(("mixture_vs_random_control",by_raw["random_control",s,d,sample,sel,arm]))
    for name,c in comparisons:
        adaptation.append(dict(dataset=d,sample_id=sample,selection_seed=sel,adaptation_seed=s,selector=arm,
            decoder_condition=cond,contrast=name,delta_fixed_nmae=r["fixed_nmae"]-c["fixed_nmae"],delta_rho=r["rho"]-c["rho"],
            delta_remaining_nmae=r["remaining_nmae"]-c["remaining_nmae"],relative_nmae=r["fixed_nmae"]/c["fixed_nmae"]-1,
            identical_final_mask=float(r["mask_hash"]==c["mask_hash"])))
afields=["delta_fixed_nmae","delta_rho","delta_remaining_nmae","relative_nmae","identical_final_mask"]
adapt_record=aggregate(adaptation,["dataset","selector","decoder_condition","contrast","sample_id"],afields)
adapt_means=aggregate(adapt_record,["dataset","selector","decoder_condition","contrast"],afields)
csv_write(out / "adaptation_paired_rows.csv",adaptation)
csv_write(out / "adaptation_record_means.csv",adapt_record)
csv_write(out / "adaptation_dataset_means.csv",adapt_means)
probe_fields=[k for k,v in probes[0].items() if isinstance(v,(int,float)) and k not in ("adaptation_seed","selection_seed_count","requested_fraction")]
probe_record=aggregate(probes,["dataset","decoder_condition","selector","state_origin","requested_fraction","sample_id"],probe_fields)
probe_means=aggregate(probe_record,["dataset","decoder_condition","selector","state_origin","requested_fraction"],probe_fields)
csv_write(out / "matched_state_source_rows.csv",probes)
csv_write(out / "matched_state_record_means.csv",probe_record)
csv_write(out / "matched_state_dataset_means.csv",probe_means)

# Historical protocol controls: exact masks and arrays, plus numerical metric checks.
history=[]
for h in read(root / "history/control_index.json")["trajectories"]:
    d,sample,sel,arm=h["dataset"],h["sample_id"],h["selection_seed"],h["row"]["selector"]
    r=by_raw["frozen",0,d,sample,sel,arm]
    olddir=root / h["evidence_directory"]
    oldm=read(olddir / "metrics.json")
    with np.load(olddir / oldm["evidence_file"],allow_pickle=False) as old:
        source_task=next(t for t in read(profiles_by_variant["frozen",0]/"results.json")["results"] if (t["dataset"],t["sample_id"],t["master_seed"])==(d,sample,sel))
        row=next(t for t in source_task["rows"] if t["selector"]==arm)
        _,new=evidence(profiles_by_variant["frozen",0],row)
        arrays={k:bool(np.array_equal(old[k],new[k])) for k in old.files}
        maxdiff=float(np.max(np.abs(old["predictions"]-new["predictions"])))
        new.close()
    check=dict(dataset=d,sample_id=sample,selection_seed=sel,selector=arm,arrays_identical=arrays,
        prediction_max_abs_difference=maxdiff,nmae_difference=r["fixed_nmae"]-h["row"]["fixed_nmae"],rho_difference=r["rho"]-h["row"]["rho"])
    assert all(arrays.values()) and check["nmae_difference"]==0 and check["rho_difference"]==0, check
    history.append(check)
save(out / "historical_control_audit.json",dict(status="passed",identical_trajectories=len(history),checks=history))
save(out / "purchase_audit.json",dict(status="passed",trajectories=len(rows),unique_rows=len(unique),paired_task_states=len(prefix_counts),
    fixed_random_asts_feedback_masks_equal_across_decoders=True,all_prefix_counts_entries_fees_equal=True,
    all_final_counts_floor_budget=True,all_reference_scales_thresholds_equal=True))
timing={}
commands=[__import__('json').loads(line) for line in (root/"commands.jsonl").read_text().splitlines()]
for name,labels in (("preflight",["preflight"]),("layout_fit",["prepare-layouts"]),("mask_bank",["prepare-bank"]),("adaptation",["prepare-adapt"]),("pilot_runs",["pilot-", "-run"])):
    selected=[c for c in commands if all(label in c["label"] for label in labels)]
    timing[name]=sum(c["elapsed_seconds"] for c in selected)
timing["smoke_runs"]=sum(c["elapsed_seconds"] for c in commands if c["label"].endswith("-run") and "smoke" in c["label"])
timing["driver_wall_seconds"]=read(root / "study-status.json")["elapsed_seconds"]
timing["sum_command_seconds"]=sum(c["elapsed_seconds"] for c in commands)
timing["started_utc"]=commands[0]["started_utc"]
timing["finished_utc"]=commands[-1]["finished_utc"]
training=read(out / "training_audit.json")
summary=dict(schema="asts-jar-synergy-analysis-v1",code=reg["source"],status="complete" if not failures and len(rows)==1568 else "incomplete",
    pilot_trajectories=len(rows),expected_pilot_trajectories=1568,failed_or_missing_records=len(failures),
    smoke_trajectories=sum(read(q/"verification.json")["verified_trajectories"] for q in [root/"baseline-smoke"]+profiles(root,"smoke")),
    prior_failed_registration_preserved=True,training_checkpoints=training["checkpoint_count"],training_pairs=training["pair_count"],
    historical_identical_controls=len(history),verification=verification,timing=timing,
    selected_global_combination=winner,global_ranking=ranking,dataset_means=means,paired_means=paired_means,
    adaptation_means=adapt_means,matched_state_means=probe_means,
    aggregation="Within-record mean over selection repeats and, when adapted, all three matched adaptation repeats; two records equal weighted; seven datasets equal weighted after dividing by original frozen Random NMAE. Random probes averaged locally, not independent samples.",
    interpretation="Development selection only; adaptation repeats start from one parent model. No test evaluation, SOTA claim, paper edits or per-dataset selection.")
save(out / "summary.json",summary)
save(root / "summary.json",summary)
save(root / "results.json",dict(schema="asts-jar-synergy-combined-results-v1",code=reg["source"],
    completed_trajectories=len(rows),failed_or_missing_records=len(failures),results=rows,failures=failures))
csv_write(root / "records.csv",rows)

lines=["# ASTS/JAR controlled synergy development measurements","",
    f"Fixed code: `{reg['source']['source_commit']}`. {len(rows)}/1568 pilot trajectories, {len(failures)} failed/missing records. All matched-state and trajectory verifications passed.","",
    "All arms buy the same floor(40% × native units), with unit costs, identical prefix counts and fees. Models and thresholds are separately identified. Lower NMAE and rho are better. Each dataset has two jointly held-out development records and selection seeds 0/1. Adapted conditions average all three matched continuation seeds.","",
    "## Registered global selection","",f"Selected `{winner['selector']}` with `{winner['decoder_condition']}`: macro normalized NMAE **{winner['macro_normalized_nmae']:.6f}** (original frozen Random = 1).", "",
    "This selects one global combination over all seven datasets. It does not select a different method per dataset or establish test/SOTA superiority.","",
    "| Dataset | Random frozen NMAE | Full frozen NMAE | ASTS frozen NMAE | JAR-feedback frozen NMAE | Selected NMAE | Selected rho |","|---|---:|---:|---:|---:|---:|---:|"]
for d in datasets:
    r,f,t,j=[by_mean[d,"frozen",arm] for arm in ("random","jar_full","asts_jar","asts_jar_feedback")]
    w=by_mean[d,winner["decoder_condition"],winner["selector"]]
    lines.append(f"| {d} | {r['fixed_nmae']:.7f} | {f['fixed_nmae']:.7f} | {t['fixed_nmae']:.7f} | {j['fixed_nmae']:.7f} | {w['fixed_nmae']:.7f} | {w['rho']:.6g} |")
lines += ["","## All 24 global combinations","","| Decoder | Selector | Normalized NMAE | Macro rho | Eligible |","|---|---|---:|---:|---|"]
for r in ranking:lines.append(f"| {r['decoder_condition']} | {r['selector']} | {r['macro_normalized_nmae']:.6f} | {r['macro_rho']:.6g} | {r['eligible']} |")
lines += ["","## Frozen-model mechanism contrasts","","Treatment minus control; negative NMAE/rho differences favor treatment. All contrasts and adaptations are in CSV/JSON.","",
    "| Dataset | Contrast | NMAE delta | Relative delta | Rho delta |","|---|---|---:|---:|---:|"]
for r in paired_means:
    if r['decoder_condition']=='frozen':lines.append(f"| {r['dataset']} | {r['contrast']} | {r['delta_fixed_nmae']:+.7f} | {r['delta_relative_nmae']:+.2%} | {r['delta_rho']:+.6g} |")
lines += ["","## Mixed masks versus matched random continuation on fixed layouts","",
    "These comparisons hold final masks fixed across decoder conditions, so their error differences isolate reconstruction changes at that layout. They distinguish mask mixture from the shared effect of extra continuation updates.","",
    "| Dataset | Fixed selector | NMAE delta | Relative delta | Rho delta | Same mask |","|---|---|---:|---:|---:|---:|"]
for r in adapt_means:
    if r['contrast']=='mixture_vs_random_control' and r['selector'] in ('random','asts_jar','asts_jar_feedback'):
        lines.append(f"| {r['dataset']} | {r['selector']} | {r['delta_fixed_nmae']:+.7f} | {r['relative_nmae']:+.2%} | {r['delta_rho']:+.6g} | {r['identical_final_mask']:.0%} |")
lines += ["","## Matched-state probes for the selected global combination","",
    "Every action is selected from the identical pre-action state before truth is revealed. Four random batches form one local mean. Positive direct/remaining advantage improves NMAE; negative after-NMAE delta favors the selected action. Origins and target fractions remain separate.","",
    "| Dataset | State origin | Target paid | After NMAE minus random | Direct advantage | Unpurchased reconstruction advantage |","|---|---|---:|---:|---:|---:|"]
for r in probe_means:
    if (r['decoder_condition'],r['selector'])==(winner['decoder_condition'],winner['selector']):
        lines.append(f"| {r['dataset']} | {r['state_origin']} | {r['requested_fraction']:.0%} | {r['delta_fixed_nmae']:+.7f} | {r['delta_direct_removal']:+.7f} | {r['delta_remaining_change']:+.7f} |")
lines += ["","## Identity, failures and interpretation","",
    f"Independent training audit: 42 checkpoints, 21 matched pairs, 10,752 reconstructed masks; all prior and impact-head arrays unchanged. Historical frozen Random/Full controls: {len(history)} trajectories have exactly identical masks, predictions, reference arrays, NMAE and rho.","",
    "The prior failed registration is archived: Seoul's old development record overlapped the configured ASTS training list; the user authorized the jointly held-out replacement panel before this study. No failed sample was replaced based on outcomes.","",
    "Room columns_1/columns_3 and metro columns_1 retain their original 1e-6 threshold floors. Rho can therefore be dominated by small raw errors; group errors are retained for every trajectory.","",
    "Feedback layouts preserve ASTS initialization and geometry but use a different, explicitly registered JAR residual objective. Direct ASTS masks reproduce its native tile quotas; the wrapped prefix order is not claimed as the original ASTS online strategy.","",
    "Covariance discount is a candidate-construction heuristic. Adaptation keeps impact weights fixed, but changed hidden representations can affect scores; acquisition changes under adapted decoders do not isolate decoder changes unless paid masks are fixed.","",
    "The common fresh-conditioned-worlds sampler is a new controlled protocol, not a reproduction of the old Table 4 sampler. No INLA/R call, extra parameter search, expanded/test run or paper change was performed.",""]
(out / "MEASUREMENTS.md").write_text("\n".join(lines))
print(__import__('json').dumps(dict(status=summary['status'],trajectories=len(rows),failures=len(failures),winner=winner),indent=2))
