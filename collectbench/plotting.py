from __future__ import annotations
from collections import defaultdict
from pathlib import Path
import json
import numpy as np
from .utils import digest,plain,atomic_json

PALETTE=["0072B2","E69F00","009E73","CC79A7","D55E00","56B4E9","000000","999999"]
ORDER=["quality_acquisition","variance","hec","exact","myopic_quality","stratified","cheap","random",
       "pga_dps","physense","dspo","sgp_aipp","asts"]

def style(method):
    index=ORDER.index(method) if method in ORDER else int(digest(method)[:8],16)
    return PALETTE[index%len(PALETTE)],("solid","dashed","dashdotted","dotted")[(index//len(PALETTE))%4]

def label(value):
    return str(value).replace("\\",r"\textbackslash{}").replace("_",r"\_").replace("%",r"\%").replace("&",r"\&")

def tsv(path,rows):
    columns=list(rows[0]) if rows else []
    with Path(path).open("w",encoding="utf-8",newline="\n") as f:
        f.write("\t".join(columns)+"\n")
        for row in rows:
            f.write("\t".join("nan" if row[k] is None else str(row[k]) for k in columns)+"\n")

def panel(output,name,series,x,y,xlabel,ylabel,title,scatter=False,errorbars=False):
    lines=[r"\documentclass[tikz,border=3pt]{standalone}",r"\input{styles.tex}",r"\begin{document}",r"\begin{tikzpicture}",
           r"\begin{axis}[collection,xlabel={"+xlabel+r"},ylabel={"+ylabel+r"},title={"+label(title)+r"},legend pos=outer north east]"]
    for j,(method,points) in enumerate(sorted(series.items())):
        if not points: continue
        filename=f"{name}_{j}.tsv";tsv(output/filename,points)
        color,dash=style(method)
        lines.insert(2,r"\definecolor{method"+str(j)+"}{HTML}{"+color+"}")
        markers=",only marks,mark=*" if scatter else ",mark=none"
        errors=",error bars/.cd,y dir=both,y explicit" if errorbars else ""
        columns=",y error plus=error_plus,y error minus=error_minus" if errorbars else ""
        lines.extend([r"\addplot+[color=method"+str(j)+","+dash+markers+errors+"] table[x="+x+",y="+y+columns+r",col sep=tab]{"+filename+"};",
                      r"\addlegendentry{"+label(method)+"}"])
    lines.extend([r"\end{axis}",r"\end{tikzpicture}",r"\end{document}"])
    (output/(name+".tex")).write_text("\n".join(lines)+"\n",encoding="utf-8")

def export_panels(rows,output):
    output=Path(output)
    contexts=defaultdict(lambda:defaultdict(list))
    for row in rows:
        context=(row["dataset"],row.get("quality_level"),row.get("reconstructor"),row.get("variant_id"),row.get("loss"),row.get("contract_scope"),row.get("mode"))
        contexts[context][row["method"]].append(row)
    panels=[]
    for context,methods in contexts.items():
        identifier=digest(context)[:12]
        series={}
        for method,group in methods.items():
            points=[]
            for cost in np.linspace(0,1,101):
                success=sum(r["cost_total"]/r["cost_full"]<=cost+1e-12 and r.get("true_quality_pass",False) and
                    r["stop_status"] in ("quality_estimated","certified","fully_observed") for r in group)
                points.append(dict(cost_fraction=float(cost),qualified_delivery=success/len(group),run_ids=";".join(r["run_id"] for r in group)))
            series[method]=points
        name="delivery_"+identifier
        panel(output,name,series,"cost_fraction","qualified_delivery",r"$C/C_{\rm full}$","Qualified deliveries",str(context))
        panels.append(dict(name=name,kind="qualified_delivery_CDF",context=context))
        if context[-1]=="fixed_budget":
            budget_series={}
            for method,group in methods.items():
                by_budget=defaultdict(list)
                for r in group: by_budget[r.get("budget_fraction")].append(r)
                points=[]
                for budget,values in sorted(by_budget.items()):
                    measured=[r for r in values if r.get("fixed_nmae") is not None]
                    points.append(dict(budget_fraction=budget,fixed_nmae=float(np.mean([r["fixed_nmae"] for r in measured])) if measured else None,
                                       metric_coverage=len(measured)/len(values),run_ids=";".join(r["run_id"] for r in values)))
                budget_series[method]=points
            name="budget_"+identifier
            panel(output,name,budget_series,"budget_fraction","fixed_nmae",r"$C_{\max}/C_{\rm full}$","Fixed-target NMAE",str(context))
            panels.append(dict(name=name,kind="raw_fixed_budget_error",context=context))
        runtime_series={}
        for method,group in methods.items():
            by_size=defaultdict(list)
            for r in group:
                if r.get("target_entries") is not None: by_size[r["target_entries"]].append(r)
            runtime_series[method]=[dict(target_entries=size,planner_seconds=float(np.median([r["planner_seconds"] for r in values if r.get("planner_seconds") is not None])) if any(r.get("planner_seconds") is not None for r in values) else None,
                                         run_ids=";".join(r["run_id"] for r in values)) for size,values in sorted(by_size.items())]
        name="runtime_"+identifier
        panel(output,name,runtime_series,"target_entries","planner_seconds","Target entries","Median planning seconds",str(context))
        panels.append(dict(name=name,kind="record_size_runtime",context=context))
    atomic_json(output/"panels.json",dict(schema="collectbench-measured-panels-v1",panels=panels,
                       styles={m:style(m) for m in {r["method"] for r in rows}},
                       error_curve="raw observed values; no best-so-far envelope",missing_values="nan; never imputed as zero"))


def export_reference_panels(output):
    import csv
    output=Path(output)
    exact_file=output/"exact_comparisons.csv"
    if exact_file.exists():
        series=defaultdict(list)
        with exact_file.open(encoding="utf-8",newline="") as f:
            for row in csv.DictReader(f):
                x=row.get("optimal_expected_model_cost");y=row.get("expected_cost_gap")
                if x:
                    series[row["method"]].append(dict(optimal_model_cost=float(x),cost_gap=float(y) if y else None,instance_id=row["instance_id"]))
        if series: panel(output,"exact_gap",series,"optimal_model_cost","cost_gap",r"$V^*$","Expected model cost gap","Controlled finite model",scatter=True)
    calibration_file=output/"calibration_summary.csv"
    if calibration_file.exists():
        series=defaultdict(list)
        with calibration_file.open(encoding="utf-8",newline="") as f:
            for row in csv.DictReader(f):
                low,high=json.loads(row["false_certificate_interval"])
                rate=int(row["false_certificates"])/int(row["trials"])
                series[row["design"]].append(dict(alpha=float(row["alpha"]),false_rate=rate,error_minus=rate-low,
                        error_plus=high-rate,trials=int(row["trials"])))
        for values in series.values(): values.sort(key=lambda r:r["alpha"])
        if series: panel(output,"audit_calibration",series,"alpha","false_rate",r"$\alpha$","False-certificate rate",
                        "Fixed-table audit randomization; exact binomial 95 percent intervals",errorbars=True)
