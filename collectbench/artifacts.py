from __future__ import annotations
import csv
import json
from collections import defaultdict
from pathlib import Path
import math
import numpy as np
from .utils import read_json, atomic_json, file_hash, digest, plain, array_hash
from .traces import EventLog

SCHEMA = "collectbench-run-v1"
MEASURED = ("measured", "synthetic-instance-measured")
TERMINAL = ("quality_estimated", "certified", "fully_observed", "budget_exhausted", "model_mismatch", "timeout", "numerical_error", "invalid_run", "training_failed")

REQUIRED = ("run_id", "task_id", "method", "implementation_label", "source_commit", "code_hash", "data_hash", "data_release", "protocol_version", "config_hash", "environment_id", "master_seed", "train_seed", "policy_seed", "audit_seed", "checkpoint_hash", "candidate_generator", "candidate_count", "target_hash", "unit_map_hash", "group_hash", "thresholds", "normalization_hash", "cost_model", "budget_cap", "loss_assumptions", "alpha", "cost_initial", "cost_acquisition", "cost_audit", "cost_total", "cost_full", "unique_units", "returned_entries", "offline_training_seconds", "stop_status", "stop_reason", "prediction_hash", "model_version", "certificate_version", "acquisition_rounds", "audit_draws", "planner_seconds", "reconstruction_seconds", "audit_seconds", "end_to_end_seconds", "peak_memory", "timeout", "oom", "solver_status", "budget_remaining", "failure_phase", "error_log_path")

def validate_run(directory, expected=None):
    directory = Path(directory)
    row = read_json(directory/"run.json")
    missing = set(REQUIRED)-set(row)
    registered_training_failure=(row.get("stop_status")=="training_failed" and
        row.get("measurement_kind")=="not-executed-training-failure" and row.get("execution_started") is False)
    if missing or row.get("schema") != SCHEMA or (row.get("measurement_kind") not in MEASURED and not registered_training_failure):
        raise ValueError(f"Incomplete or unmeasured run {directory}: {sorted(missing)}")
    if row["stop_status"] not in TERMINAL:
        raise ValueError("Run has no legal terminal state")
    if expected and (row["run_id"] != expected["run_id"] or ("config_hash" in expected and row["config_hash"] != expected["config_hash"])):
        raise ValueError("Run identity differs from the registered manifest")
    if abs(row["cost_initial"]+row["cost_acquisition"]+row["cost_audit"]-row["cost_total"]) > 1e-7:
        raise ValueError("Cost conservation failed")
    if row["cost_total"] > row["budget_cap"]+1e-7:
        raise ValueError("Recorded payment exceeds cap")
    events = EventLog.read(directory/"events.jsonl") if (directory/"events.jsonl").exists() else []
    purchased, charges, known = set(), [], {}
    visible_token=None
    for event in events:
        if event["kind"]=="start": visible_token=event["payload"].get("state_hash")
        if event["kind"]=="snapshot":
            payload=event["payload"]; path=(directory/payload["file"]).resolve()
            if not path.is_relative_to(directory.resolve()): raise ValueError("Snapshot escapes run directory")
            with np.load(path,allow_pickle=False) as saved:
                if array_hash(saved["prediction"])!=payload["prediction_hash"]: raise ValueError("Snapshot hash differs from trace")
        if event["kind"] != "purchase": continue
        p = event["payload"]
        if visible_token is not None:
            receipt={k:v for k,v in p.items() if k!="state_hash"}
            visible_token=digest([visible_token,receipt])
            if p.get("state_hash")!=visible_token: raise ValueError("Paid state hash differs from trace")
        known.update(zip(p["entry_ids"],p["values"]))
        if purchased.intersection(p["new_units"]):
            raise ValueError("A unit was paid twice in the journal")
        purchased.update(p["new_units"]); charges.append(p["cost"])
    if abs(math.fsum(charges)-row["cost_total"]) > 1e-7 or len(purchased) != row["unique_units"]:
        raise ValueError("Journal and payment summary disagree")
    if (directory/"delivery.npz").exists():
        with np.load(directory/"delivery.npz",allow_pickle=False) as saved:
            prediction=saved["target_prediction"]
            if array_hash(prediction)!=row["prediction_hash"]: raise ValueError("Delivery prediction hash mismatch")
            if any(prediction[i]!=value for i,value in known.items()): raise ValueError("Paid truth was not written back exactly")
    if row["stop_status"] == "certified":
        certificate = read_json(directory/"certificate.json")
        if certificate["prediction_hash"] != row["prediction_hash"] or certificate["model_version"] != row["certificate_version"]:
            raise ValueError("Certification version/hash conflict")
        if certificate["contract_hash"]!=row["group_hash"] or certificate["observed_hash"]!=visible_token:
            raise ValueError("Certificate is not bound to the final contract/paid state")
        if set(certificate["upper_bounds"])!=set(row["thresholds"]) or any(certificate["upper_bounds"][g]>e+1e-12 for g,e in row["thresholds"].items()):
            raise ValueError("Certificate does not cover every final group")
        if not any(e["kind"]=="freeze" and e["payload"]["prediction_hash"]==certificate["frozen_hash"] and e["payload"]["model_version"]==certificate["model_version"] for e in events):
            raise ValueError("Certificate has no matching frozen-output event")
    for name, hash_value in row.get("artifact_hashes", {}).items():
        if file_hash(directory/name) != hash_value:
            raise ValueError(f"Artifact hash mismatch: {name}")
    if (directory/"analysis.json").exists():
        analysis = read_json(directory/"analysis.json")
        if analysis["prediction_hash"] != row["prediction_hash"]:
            raise ValueError("Offline evaluation belongs to a different prediction")
        row.update(analysis)
    else:
        row.update(true_quality_pass=False, rho=None, fixed_nmae=None, remaining_nmae=None)
    return row

def write_csv(path, rows):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    keys = sorted({k for row in rows for k in row})
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: json.dumps(plain(v), sort_keys=True) if isinstance(v, (list, dict, tuple)) else v for k, v in plain(row).items()})

def aggregate(manifest_path, output=None):
    manifest_path = Path(manifest_path)
    manifest = read_json(manifest_path)
    output = Path(output or manifest_path.parent/"aggregate")
    rows, missing = [], []
    seen = set()
    for spec in manifest["tasks"]:
        if spec["run_id"] in seen:
            raise ValueError("Duplicate registered run ID")
        seen.add(spec["run_id"])
        directory = manifest_path.parent/spec["directory"]
        if not (directory/"run.json").exists():
            missing.append(spec["run_id"]); continue
        rows.append(validate_run(directory, spec))
    if missing:
        raise ValueError(f"Manifest coverage incomplete: {len(missing)} tasks have no terminal artifact")
    if len({r["protocol_version"] for r in rows}) > 1 or len({r["code_hash"] for r in rows}) > 1:
        raise ValueError("Do not silently combine protocols or code versions")
    output.mkdir(parents=True, exist_ok=True)
    with (output/"runs.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for row in rows: f.write(json.dumps(plain(row), sort_keys=True, allow_nan=False)+"\n")
    write_csv(output/"metrics.csv", [{k:v for k,v in r.items() if k not in ("trajectory", "queries")} for r in rows])
    write_csv(output/"failures.csv", [r for r in rows if not r.get("true_quality_pass", False) or r["stop_status"] not in ("quality_estimated", "certified", "fully_observed")])
    write_csv(output/"trajectories.csv", [dict(run_id=r["run_id"], dataset=r["dataset"], method=r["method"], **t) for r in rows for t in r.get("trajectory", [])])
    write_csv(output/"queries.csv", [dict(run_id=r["run_id"], **q) for r in rows for q in r.get("queries", [])])
    comparison_fields=("dataset","method","quality_level","budget_fraction","reconstructor","variant_id","loss","contract_scope","mode")
    cells=defaultdict(list)
    for r in rows: cells[tuple(r.get(k) for k in comparison_fields)].append(r)
    summary=[]
    for key,group in sorted(cells.items(),key=str):
        delivered=[r for r in group if r["stop_status"] in ("quality_estimated","certified","fully_observed")]
        success=[r for r in delivered if r.get("true_quality_pass",False)]
        success_ids={r["run_id"] for r in success}
        item=dict(zip(comparison_fields,key))
        evaluated=[r for r in group if r.get("fixed_nmae") is not None]
        rho_values=[r["rho"] for r in group if r.get("rho") is not None]
        executed=[r for r in group if r["measurement_kind"] in MEASURED]
        item.update(executed_tasks=len(executed),training_failed_tasks=len(group)-len(executed),
                    metric_coverage=len(evaluated)/len(group),
                    mean_fixed_nmae=float(np.mean([r["fixed_nmae"] for r in evaluated])) if evaluated else None,
                    entry_weighted_fixed_nmae=sum(r["fixed_nmae"]*r["target_entries"] for r in evaluated)/sum(r["target_entries"] for r in evaluated) if evaluated else None,
                    mean_rho=float(np.mean(rho_values)) if rho_values else None,
                    p90_rho=float(np.quantile(rho_values,.9)) if rho_values else None,
                    tasks=len(group),mean_total_cost=float(np.mean([r["cost_total"] for r in executed])) if executed else None,
                    mean_normalized_cost=float(np.mean([r["cost_total"]/r["cost_full"] for r in executed])) if executed else None,
                    success_rate=len(success)/len(group),
                    certification_rate=sum(r["stop_status"]=="certified" for r in group)/len(group),
                    false_delivery_rate=sum(not r.get("true_quality_pass",False) for r in delivered)/len(group),
                    failed_spend=float(np.mean([r["cost_total"] if r["run_id"] not in success_ids else 0. for r in executed])) if executed else None,
                    successful_cost_median=float(np.median([r["cost_total"] for r in success])) if success else None,
                    successful_cost_p90=float(np.quantile([r["cost_total"] for r in success],.9)) if success else None)
        summary.append(item)
    from .statistics import cluster_interval
    for item in summary:
        key=tuple(item.get(k) for k in comparison_fields)
        group=cells[key]
        success_ci=cluster_interval(group,lambda r:float(r.get("true_quality_pass",False) and r["stop_status"] in ("quality_estimated","certified","fully_observed")))
        cost_ci=cluster_interval(group,lambda r:r["cost_total"]/r["cost_full"] if r["measurement_kind"] in MEASURED else None)
        item.update(success_interval=success_ci["interval"],cost_interval=cost_ci["interval"],
                    independent_clusters=success_ci["clusters"],interval_interpretation=success_ci["interpretation"])
    write_csv(output/"summary.csv",summary)
    macro_fields=comparison_fields[1:]
    macro=defaultdict(list)
    for item in summary: macro[tuple(item[k] for k in macro_fields)].append(item)
    macro_rows=[]
    for key,group in macro.items():
        item=dict(zip(macro_fields,key))
        costs=[x["mean_normalized_cost"] for x in group if x["mean_normalized_cost"] is not None]
        item.update(datasets=len(group),success_rate=float(np.mean([x["success_rate"] for x in group])),
                    mean_normalized_cost=float(np.mean(costs)) if costs else None)
        macro_rows.append(item)
    write_csv(output/"macro_summary.csv",macro_rows)
    curves=[]
    for key,group in cells.items():
        for cost in np.linspace(0,1,101):
            eligible=[r for r in group if r["cost_total"]/r["cost_full"]<=cost+1e-12]
            item=dict(zip(comparison_fields,key))
            item.update(cost_fraction=cost,delivered_true_quality=sum(r.get("true_quality_pass",False) and r["stop_status"] in ("quality_estimated","certified","fully_observed") for r in eligible)/len(group),
                        valid_certified_true_quality=sum(r.get("true_quality_pass",False) and r["stop_status"]=="certified" for r in eligible)/len(group))
            curves.append(item)
    write_csv(output/"delivery_curves.csv",curves)
    instances=defaultdict(lambda:defaultdict(list))
    for r in rows:
        if r.get("finite_instance_id"): instances[r["finite_instance_id"]][r["method"]].append(r)
    exact_rows=[]
    for instance,methods in instances.items():
        optimal=next((r.get("root_diagnostics",{}).get("expected_cost",0. if r.get("root_diagnostics",{}).get("gamma",2.)<=1. else None)
                      for r in methods.get("exact",[]) if not r["timeout"]),None)
        lower=next((r.get("root_diagnostics",{}).get("lower_bound",0.) for r in methods.get("exact",[])),None)
        for method,group in methods.items():
            mass=sum(r.get("candidate_probability",1.) for r in group)
            complete=abs(mass-1.)<1e-8 and all(r.get("all_hypotheses_evaluated",False) for r in group)
            expected=sum(r["cost_total"]*r.get("candidate_probability",1.) for r in group) if complete else None
            exact_rows.append(dict(instance_id=instance,method=method,branches=len(group),probability_mass=mass,
                    full_prior_evaluation=complete,expected_actual_cost=expected,optimal_expected_model_cost=optimal,
                    expected_cost_gap=expected-optimal if expected is not None and optimal is not None and all(r.get("true_quality_pass",False) and r["stop_status"] in ("quality_estimated","fully_observed") for r in group) else None,
                    cost_ratio=expected/optimal if expected is not None and optimal is not None and optimal>0. and all(r.get("true_quality_pass",False) and r["stop_status"] in ("quality_estimated","fully_observed") for r in group) else None,
                    model_success_probability=sum(r.get("candidate_probability",1.) for r in group if r.get("true_quality_pass",False) and r["stop_status"] in ("quality_estimated","fully_observed"))/mass,
                    zero_cost_optimum=optimal==0.,lower_bound=lower,
                    lower_optimal_ratio=lower/optimal if lower is not None and optimal is not None and optimal>0. else None,
                    timeout_rate=sum(r["timeout"] for r in group)/len(group)))
    write_csv(output/"exact_comparisons.csv",exact_rows)
    from .statistics import paired_cluster_bootstrap,common_success_cost_ratios,cluster_interval
    effects=[]
    ratios=[]
    effect_context=("quality_level","budget_fraction","reconstructor","variant_id","loss","contract_scope","mode")
    contexts=defaultdict(list)
    for r in rows:
        if r["dataset"]!="synthetic": contexts[tuple(r.get(k) for k in effect_context)].append(r)
    for key,group in contexts.items():
        methods=sorted({r["method"] for r in group})
        if "quality_acquisition" not in methods: continue
        for baseline in methods:
            if baseline in ("quality_acquisition","global_only"): continue
            effect=paired_cluster_bootstrap(group,baseline,"quality_acquisition")
            effects.append(dict(zip(effect_context,key))|dict(baseline=baseline,method="quality_acquisition",**effect))
            ratios.append(dict(zip(effect_context,key))|dict(baseline=baseline,method="quality_acquisition",**common_success_cost_ratios(group,baseline,"quality_acquisition")))
    write_csv(output/"paired_effects.csv",effects)
    write_csv(output/"common_success_ratios.csv",ratios)
    models={reference["checkpoint_hash"]:reference for r in rows for reference in r.get("model_references",[])}
    atomic_json(output/"model_inventory.json",dict(unique_checkpoints=len(models),
                offline_training_seconds=sum(m["training_seconds"] for m in models.values()),models=list(models.values())))
    env_ids={r["environment_id"] for r in rows}|{m["environment_id"] for m in models.values()}
    environments={key:read_json(manifest_path.parent/"environments"/(key+".json")) for key in env_ids
                  if (manifest_path.parent/"environments"/(key+".json")).exists()}
    atomic_json(output/"environment_inventory.json",environments)
    if manifest.get("summary_file"):
        summary_file=manifest_path.parent/manifest["summary_file"]
        if file_hash(summary_file)!=manifest["summary_hash"]: raise ValueError("Calibration summary hash mismatch")
        write_csv(output/"calibration_summary.csv",read_json(summary_file))
    atomic_json(output/"manifest.json", dict(schema="collectbench-aggregate-v1", source_manifest=str(manifest_path.resolve()),
                source_manifest_hash=file_hash(manifest_path), runs=len(rows), coverage=1.,
                measurement_kinds=sorted({r["measurement_kind"] for r in rows}),
                files={p.name:file_hash(p) for p in output.iterdir() if p.is_file() and p.name!="manifest.json"}))
    return output

def export_tex(manifest_path, output):
    aggregate_dir = aggregate(manifest_path)
    output = Path(output); output.mkdir(parents=True, exist_ok=True)
    import shutil
    for name in ("delivery_curves.csv", "summary.csv", "macro_summary.csv", "trajectories.csv", "metrics.csv", "queries.csv", "exact_comparisons.csv", "paired_effects.csv", "common_success_ratios.csv", "failures.csv"):
        shutil.copy2(aggregate_dir/name, output/name)
    style = Path(__file__).resolve().parents[1]/"experiments/collection/figures/styles.tex"
    shutil.copy2(style, output/"styles.tex")
    from .plotting import export_panels
    rows=[json.loads(line) for line in (aggregate_dir/"runs.jsonl").read_text(encoding="utf-8").splitlines()]
    export_panels(rows,output)
    if (aggregate_dir/"calibration_summary.csv").exists(): shutil.copy2(aggregate_dir/"calibration_summary.csv",output/"calibration_summary.csv")
    from .plotting import export_reference_panels
    export_reference_panels(output)
    (output/"README.md").write_text("All numeric rows come from the explicit run manifest. Missing values remain missing. Filter CSV by dataset, quality level, method and budget before plotting. Never interpolate an online best-so-far envelope. Source hashes are recorded in manifest.json.\n", encoding="utf-8")
    atomic_json(output/"manifest.json", dict(source=str(Path(manifest_path).resolve()), source_hash=file_hash(manifest_path),
                files={p.name:file_hash(p) for p in output.iterdir() if p.is_file() and p.name!="manifest.json"}))
    return output
