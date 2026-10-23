from collections import defaultdict
import numpy as np
from scipy.stats import beta, binomtest

def binomial_interval(errors, trials, alpha=.05):
    if trials <= 0 or errors < 0 or errors > trials:
        raise ValueError("Invalid binomial counts")
    return (0. if errors == 0 else float(beta.ppf(alpha/2, errors, trials-errors+1)),
            1. if errors == trials else float(beta.ppf(1-alpha/2, errors+1, trials-errors)))

def holm(pvalues):
    order = sorted(pvalues, key=pvalues.get)
    result, previous = {}, 0.
    for rank, key in enumerate(order):
        previous = max(previous, min(1., (len(order)-rank)*pvalues[key]))
        result[key] = previous
    return result

def _matrix(cells):
    seeds=sorted({seed for c in cells.values() for seed in c})
    clusters=list(cells)
    sums=np.zeros((len(clusters),len(seeds)));counts=np.zeros_like(sums)
    for i,cluster in enumerate(clusters):
        for j,seed in enumerate(seeds):
            values=cells[cluster].get(seed,[])
            sums[i,j]=np.sum(values);counts[i,j]=len(values)
    return sums,counts

def _draw_mean(sums,counts,rng):
    ci=rng.integers(len(sums),size=len(sums))
    si=rng.integers(sums.shape[1],size=sums.shape[1])
    total=counts[ci[:,None],si[None,:]].sum()
    return float(sums[ci[:,None],si[None,:]].sum()/total) if total else None

def cluster_interval(rows,metric,draws=500,seed=0):
    cells=defaultdict(lambda:defaultdict(list))
    for row in rows:
        value=metric(row)
        if value is not None: cells[row.get("independent_unit",row["task_id"])][row["master_seed"]].append(float(value))
    if not cells: return dict(interval=None,clusters=0,interpretation="unavailable")
    sums,counts=_matrix(cells);rng=np.random.default_rng(seed)
    values=[v for v in (_draw_mean(sums,counts,rng) for _ in range(draws)) if v is not None]
    return dict(interval=np.quantile(values,[.025,.975]).tolist(),clusters=len(cells),
                interpretation="conditional on fewer than 5 natural units" if len(cells)<5 else "natural clusters and shared master random streams resampled")

def paired_cluster_bootstrap(rows,baseline,method,metric="cost_total",draws=2000,seed=0):
    pairs=defaultdict(dict)
    for row in rows:
        if row.get("measurement_kind")=="not-executed-training-failure": continue
        if row["method"] not in (baseline,method) or row.get(metric) is None: continue
        key=(row["dataset"],row["task_id"],row["master_seed"],row.get("quality_level"),row.get("budget_fraction"),row.get("group_hash"))
        pairs[key][row["method"]]=row
    by_dataset=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
    common_success=0;paired_tasks=0
    delivered=("quality_estimated","certified","fully_observed")
    for cell in pairs.values():
        if set(cell)!={baseline,method}:continue
        a,b=cell[baseline],cell[method]
        by_dataset[a["dataset"]][a.get("independent_unit",a["task_id"])][a["master_seed"]].append(float(b[metric])-float(a[metric]))
        common_success+=int(a.get("true_quality_pass",False) and b.get("true_quality_pass",False) and a["stop_status"] in delivered and b["stop_status"] in delivered)
        paired_tasks+=1
    if not by_dataset:return dict(effect=None,interval=None,paired_tasks=0)
    matrices=[_matrix(cells) for cells in by_dataset.values()]
    rng=np.random.default_rng(seed);bootstrap=[]
    for _ in range(draws):
        values=[v for v in (_draw_mean(sums,counts,rng) for sums,counts in matrices) if v is not None]
        if values:bootstrap.append(np.mean(values))
    effect=float(np.mean([sums.sum()/counts.sum() for sums,counts in matrices]))
    return dict(effect=effect,interval=np.quantile(bootstrap,[.025,.975]).tolist(),
                clusters=sum(len(c) for c in by_dataset.values()),paired_tasks=paired_tasks,
                common_success_tasks=common_success,bootstrap_draws=draws,
                estimand="dataset macro average of paired task cost differences; includes failures",
                interpretation="conditional on fewer than 5 natural units" if any(len(c)<5 for c in by_dataset.values()) else "paired natural clusters and shared master random streams resampled")

def common_success_cost_ratios(rows,baseline,method):
    pairs=defaultdict(dict)
    for r in rows:
        if r["method"] in (baseline,method):
            pairs[(r["dataset"],r["task_id"],r["master_seed"],r.get("group_hash"))][r["method"]]=r
    paired=[cell for cell in pairs.values() if set(cell)=={baseline,method}]
    def success(r):return r.get("true_quality_pass",False) and r["stop_status"] in ("quality_estimated","certified","fully_observed")
    common=[p for p in paired if success(p[baseline]) and success(p[method])]
    ratios=[p[method]["cost_total"]/p[baseline]["cost_total"] for p in common if p[baseline]["cost_total"]>0.]
    return dict(paired_tasks=len(paired),common_success_tasks=len(common),zero_baseline_cost_tasks=sum(p[baseline]["cost_total"]==0. for p in common),
                baseline_success_rate=sum(success(p[baseline]) for p in paired)/len(paired) if paired else None,
                method_success_rate=sum(success(p[method]) for p in paired)/len(paired) if paired else None,
                mean_ratio=float(np.mean(ratios)) if ratios else None,
                interpretation="ratio is conditional on explicitly reported common successes; not an overall saving")
