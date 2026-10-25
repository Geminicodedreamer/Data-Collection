"""Run final same-quota controls and exact-count matched-state replay."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
import traceback
import numpy as np

from collectbench.asts_jar import load_asts, ranked_completion
from collectbench.contracts import ObservedState
from collectbench.data import build_task
from collectbench.review_artifacts import StudyArtifacts, selected_specs
from collectbench.review_selection import batch_cap, evaluate_order, quota_order, replay, verify_order, tile_candidates
from collectbench.selection_value_diagnostics import _load_model, _load_source, runtime_identity, verify_trajectory
from collectbench.selection_value_probes import verify_probe
from collectbench.utils import array_hash, atomic_json, digest, file_hash, read_json, seed_for, source_identity


def archived_order(artifacts, spec, selector, seed):
    directory=artifacts.trajectory(spec,selector,seed)
    verify_trajectory(directory)
    row=read_json(directory/"metrics.json")
    order=[int(u) for step in row["steps"][1:] for u in step["decision"]["units"]]
    return order,row,directory


def verify_job(directory):
    """Recompute pairing and summary fields, including all three replay states."""
    directory=Path(directory)
    saved=read_json(directory/"verification.json")
    orders=read_json(directory/"all_orders.json")
    results={}
    for label in ("layout","random","quota_random"):
        verify_order(directory/label)
        plan=read_json(directory/label/"plan.json")
        if plan["order"] != orders["orders"][label]:
            raise ValueError("Trajectory differs from sealed complete order")
        results[label]=read_json(directory/label/"result.json")
    groups=orders["tile_groups"]
    for label in ("layout","quota_random"):
        counts=[sum(u in set(ids) for u in orders["orders"][label]) for ids in groups]
        if counts != orders["tile_quotas"] or counts != orders["random_quotas"]:
            raise ValueError("Purchased tile counts differ from declared quotas")
    finals=[r["rows"][-1] for r in results.values()]
    if len({(r["count"],r["cost_total"]) for r in finals}) != 1:
        raise ValueError("Final counts or expense differ")
    paths={p.parent.name:p for p in (directory/"replay").glob("*/result.json")}
    if set(paths) != {"layout-0.0","layout-0.2","random-0.2"}:
        raise ValueError("Missing or unexpected registered replay state")
    intermediate=[]
    for name,path in paths.items():
        checked=verify_probe(path.parent)
        r=read_json(path)
        if checked["failed_actions"] or r["status"] != "completed":
            raise ValueError("Incomplete replay actions")
        source,fraction=name.rsplit("-",1)
        with np.load(path.parent/"evidence.npz",allow_pickle=False) as a:
            count=int(np.floor(float(fraction)*len(a["state_purchased"])+1e-9))
            expected=np.zeros_like(a["state_purchased"])
            expected[orders["orders"][source][:count]]=True
            cost=float(expected @ a["unit_costs"])
            if (not np.array_equal(expected,a["state_purchased"])
                    or r["actual_report_count"] != count
                    or not np.isclose(cost,r["cost_before"],atol=1e-10)):
                raise ValueError("Replay does not use the exact sealed prefix")
        if float(fraction):intermediate.append((count,cost))
    if len(set(intermediate)) != 1:
        raise ValueError("Intermediate source states differ in count or expense")
    recomputed=dict(paid_cost_and_count_equal=True,quota_counts_equal=True,
        exact_intermediate_count_equal=True,source_unit=results["layout"]["identity"]["source_unit"],
        final_nmae={k:r["rows"][-1]["fixed_nmae"] for k,r in results.items()},
        initial_selected_difficulty={k:r["initial_selected_difficulty"] for k,r in results.items()},
        direct={k:r["cumulative_direct_removal"] for k,r in results.items()},
        remaining={k:r["cumulative_remaining_change"] for k,r in results.items()})
    if digest(saved) != digest(recomputed):
        raise ValueError("Selection summary differs from verified evidence")
    return recomputed


def verify_results(output):
    output=Path(output);result=read_json(output/"results.json")
    checked=0
    for row in result["jobs"]:
        if row["status"]!="completed":continue
        directory=output/row["directory"]
        verification=verify_job(directory)
        if any(row.get(k) != v for k,v in verification.items()):
            raise ValueError("Selection index differs from verified case")
        checked+=1
    status="verified" if checked==result["expected_jobs"] else "incomplete"
    report=dict(status=status,verified_jobs=checked,expected_jobs=result["expected_jobs"])
    atomic_json(output/"verification.json",report)
    return report


def run(args):
    artifacts=StudyArtifacts(args.study_root,args.data_root)
    output=Path(args.output).resolve();output.mkdir(parents=True,exist_ok=True)
    seeds=[0] if args.profile=="smoke" else [0,1,2]
    repeats=4 if args.profile=="smoke" else 16
    manifests=[artifacts.manifest(s) for s in seeds]
    identity=dict(schema="jar-review-selection-v1",source=source_identity(),runtime=runtime_identity(args.device),
        runner_hash=file_hash(Path(__file__)),
        profile=args.profile,study_root=str(artifacts.root),data_root=str(artifacts.data_root),
        manifest_hashes=[digest(m) for m in manifests],seeds=seeds,random_repeats=repeats,
        requested_state_fractions=[0.,.2],state_sources=["layout","random"],
        objective="fixed-budget NMAE; unchanged quality thresholds and all outcomes retained")
    if (output/"registration.json").exists():
        if not args.resume or read_json(output/"registration.json")!=identity:
            raise ValueError("Existing output: resume requires identical registration/code/runtime")
    else:atomic_json(output/"registration.json",identity)
    jobs=[]
    for seed,manifest in zip(seeds,manifests):
        for original in selected_specs(manifest,args.profile):
            label=f"s{seed}/{original['dataset']}/{digest([original['sample_id'],original['master_seed']])[:24]}"
            directory=output/label;directory.mkdir(parents=True,exist_ok=True)
            job=dict(dataset=original["dataset"],sample_id=original["sample_id"],selection_seed=original["master_seed"],
                adaptation_seed=seed,directory=label)
            print("START "+label,flush=True)
            try:
                if args.resume and (directory/"verification.json").exists():
                    job.update(status="completed",**verify_job(directory))
                    jobs.append(job);continue
                spec=artifacts.relocate(original)
                source=_load_source(spec)
                task,reference,provenance=build_task(source,spec["sample_id"],spec["thresholds"],spec["config"],spec["master_seed"])
                model,hashes=_load_model(spec,task,args.device);layout,layout_hashes=load_asts(spec,task)
                empty=ObservedState(np.full(task.n_entries,np.nan),np.zeros(task.n_units,bool),0.,0)
                orders={};archived={}
                for name,selector in (("layout","asts_jar"),("random","random")):
                    orders[name],archived[name],old_dir=archived_order(artifacts,original,selector,seed)
                    with np.load(old_dir/archived[name]["evidence_file"],allow_pickle=False) as evidence:
                        if not np.array_equal(reference,evidence["reference"]) or not np.array_equal(task.scales,evidence["scales"]):
                            raise ValueError("Prepared task differs from archived trajectory")
                rank,total,quotas=ranked_completion(task,empty,layout,task.budget_cap)
                if orders["layout"]!=rank[:total].tolist():raise ValueError("Current historical layout differs from archived order")
                orders["quota_random"],random_quotas=quota_order(task,empty,layout,seed_for(spec["master_seed"],spec["sample_id"],"review_quota"))
                if list(quotas)!=list(random_quotas):raise ValueError("Tile quota mismatch")
                atomic_json(directory/"all_orders.json",dict(orders=orders,tile_quotas=quotas,random_quotas=random_quotas,
                    tile_groups=[ids.tolist() for ids in tile_candidates(task,empty,layout)],
                    old_evidence_hashes={k:v["evidence_hash"] for k,v in archived.items()},
                    boundary="all complete orders fixed before any new inference or reveal"))
                results={}
                task_identity=dict(job,task_hash=task.hash,source_unit=provenance["independent_unit"],**hashes,**layout_hashes)
                for arm,order in orders.items():
                    results[arm]=evaluate_order(task,reference,model,order,batch_cap(task,spec["config"]),directory/arm,
                        dict(task_identity,selector=arm))
                    if arm in archived and not np.isclose(results[arm]["rows"][-1]["fixed_nmae"],archived[arm]["final"]["fixed_nmae"],atol=1e-7,rtol=1e-6):
                        raise ValueError("Frozen decoder/order replay does not reproduce archived NMAE")
                finals=[r["rows"][-1] for r in results.values()]
                equal=len({(r["count"],r["cost_total"]) for r in finals})==1
                if not equal:raise ValueError("Final report count or expense mismatch")
                # Only one empty state; at 20% both source orders give EXACTLY the same paid count/cost.
                replay_rows=[]
                for source_name,fraction in (("layout",0.),("layout",.2),("random",.2)):
                    name=f"{source_name}-{fraction:.1f}"
                    replay_rows.append(replay(task,reference,model,layout,orders[source_name],fraction,
                        batch_cap(task,spec["config"]),repeats,seed_for(spec["master_seed"],spec["sample_id"],"review_replay",fraction),
                        directory/"replay"/name,dict(task_identity,state_source=source_name)))
                if any(r["status"]!="completed" for r in replay_rows):raise ValueError("Matched action failure")
                if len({(r["actual_report_count"],r["cost_before"]) for r in replay_rows[1:]})!=1:
                    raise ValueError("Intermediate source states differ in count or expense")
                verification=dict(paid_cost_and_count_equal=equal,quota_counts_equal=True,
                    exact_intermediate_count_equal=True,source_unit=provenance["independent_unit"],
                    final_nmae={k:r["rows"][-1]["fixed_nmae"] for k,r in results.items()},
                    initial_selected_difficulty={k:r["initial_selected_difficulty"] for k,r in results.items()},
                    direct={k:r["cumulative_direct_removal"] for k,r in results.items()},
                    remaining={k:r["cumulative_remaining_change"] for k,r in results.items()})
                atomic_json(directory/"verification.json",verification)
                job.update(status="completed",**verification)
            except Exception as exc:
                job.update(status="failed",error=f"{type(exc).__name__}: {exc}",traceback=traceback.format_exc())
                atomic_json(directory/"failure.json",job)
            jobs.append(job)
            atomic_json(output/"results.json",dict(identity=identity,expected_jobs=sum(len(selected_specs(m,args.profile)) for m in manifests),jobs=jobs))
            print("END "+label+" "+job["status"],flush=True)
            if args.profile=="smoke" and job["status"]!="completed":break
    atomic_json(output/"results.json",dict(identity=identity,expected_jobs=sum(len(selected_specs(m,args.profile)) for m in manifests),jobs=jobs))
    report=verify_results(output)
    if report["status"]!="verified":return 1
    summary=[]
    for job in jobs:
        for selector,nmae in job["final_nmae"].items():
            summary.append(dict(dataset=job["dataset"],sample_id=job["sample_id"],source_unit=job["source_unit"],
                selection_seed=job["selection_seed"],adaptation_seed=job["adaptation_seed"],selector=selector,nmae=nmae,
                initial_selected_difficulty=job["initial_selected_difficulty"][selector],direct=job["direct"][selector],remaining=job["remaining"][selector]))
    with (output/"final_records.csv").open("w",newline="",encoding="utf8") as handle:
        writer=csv.DictWriter(handle,fieldnames=list(summary[0]));writer.writeheader();writer.writerows(summary)
    replay_summary=[]
    for job in jobs:
        for path in (output/job["directory"]/"replay").glob("*/result.json"):
            result=read_json(path)
            for action in result["actions"]:
                replay_summary.append(dict(dataset=job["dataset"],sample_id=job["sample_id"],source_unit=job["source_unit"],
                    adaptation_seed=job["adaptation_seed"],selection_seed=job["selection_seed"],
                    state_source=result["identity"]["state_source"],state_hash=result["state_hash"],
                    fraction_requested=result["target_fraction"],actual_fraction=result["actual_fraction"],
                    paid_reports=result["actual_report_count"],cost_before=result["cost_before"],
                    action=action["selector"],batch_count=len(action["units"]),batch_cost=action["cost"],
                    nmae_before=result["before"]["fixed_nmae"],nmae_after=action["metrics"]["fixed_nmae"],
                    direct=action["direct_removal"],remaining=action["remaining_change"],
                    gain=action["nmae_improvement"]))
    with (output/"replay_records.csv").open("w",newline="",encoding="utf8") as handle:
        writer=csv.DictWriter(handle,fieldnames=list(replay_summary[0]));writer.writeheader();writer.writerows(replay_summary)
    lines=["# JAR selection controls", "", "Fixed decoder, original 40% budget, unchanged quality thresholds. "
        "All root choices are sealed before replay. Repeat seeds are not independent source records.","",
        "| Dataset | Selector | NMAE | Initial selected difficulty | Direct | Remaining |",
        "|---|---|---:|---:|---:|---:|"]
    for dataset in sorted({r['dataset'] for r in summary}):
        for arm in ("layout","quota_random","random"):
            group=[r for r in summary if r['dataset']==dataset and r['selector']==arm]
            lines.append("| "+dataset+" | "+arm+" | "+" | ".join(f"{np.mean([r[k] for r in group]):.8f}" for k in
                ("nmae","initial_selected_difficulty","direct","remaining"))+" |")
    lines.extend(["", "replay_records.csv reports each sealed action, its identical starting state hash, "
        "exact paid count/cost, action count/cost and direct/remaining gains. Average local random probes "
        "within a state before averaging selection/adaptation repeats within a record. "
        "The final quota control removes both residual ranking and inhibition within tiles; it does not "
        "isolate the residual score from geometric spacing. Initial selected difficulty is order-independent; "
        "cumulative direct/remaining accounting depends on order and is not a causal attribution proof."])
    (output/"REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf8")
    return 0


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study-root");parser.add_argument("--data-root")
    parser.add_argument("--output",required=True);parser.add_argument("--device",default="cuda:0")
    parser.add_argument("--profile",choices=["smoke","full"],default="smoke")
    parser.add_argument("--resume",action="store_true");parser.add_argument("--verify-only",action="store_true")
    args=parser.parse_args(argv)
    if args.verify_only:return 0 if verify_results(args.output)["status"]=="verified" else 1
    if not args.study_root:parser.error("--study-root is required for inference")
    return run(args)


if __name__=="__main__":raise SystemExit(main())
