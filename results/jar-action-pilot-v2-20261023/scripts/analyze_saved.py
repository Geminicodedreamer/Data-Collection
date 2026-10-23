#!/usr/bin/env python
"""Export source-first descriptive tables while keeping state-source strata separate."""
import csv
from collections import Counter,defaultdict
import json
import os
from pathlib import Path
import sys

REPO=Path(os.environ['JAR_ACTION_REPO']);ROOT=Path(os.environ['JAR_ACTION_ROOT'])
sys.path.insert(0,str(REPO))
from collectbench.action_value_report import METRICS,H3_METRICS,_h3_status,_metric
from collectbench.utils import atomic_json,read_json

out=ROOT/'analysis';out.mkdir(exist_ok=True)
result=read_json(ROOT/'pilot/results.json');summary=read_json(ROOT/'pilot/summary.json')
manifest=read_json(ROOT/'pilot.json')
grouped=defaultdict(list);risks=[];source_rows=[];cell_rows=[];coverage=[];nulls=Counter()
unique_by_task=defaultdict(set);unique_h3_by_task=defaultdict(set)
for task in result['results']:
    key=task['dataset'],task['sample_id'],task['master_seed']
    for row in task['rows']:
        if row['status']!='completed' or row.get('duplicate_of_fraction') is not None:continue
        grouped[(task['dataset'],task['sample_id'],row['state_selector'],row['requested_fraction'])].append((task,row))
        unique_by_task[key].add(row['state_hash'])
        if _h3_status(row['summary'])=='eligible':unique_h3_by_task[key].add(row['state_hash'])
        folder=Path(task['task_directory'])/row['state_selector']/str(row['requested_fraction'])
        plan=read_json(folder/'plan.json');evaluation=read_json(folder/'evaluation.json')
        for metric in METRICS:
            if row['summary'].get(metric) is None:nulls[metric]+=1
        eps=dict(zip(plan['group_names'],plan['group_epsilons']))
        before=evaluation['before']['group_losses']
        driver=max(before,key=lambda g:before[g]/eps[g])
        action_lookup={a['action_id']:a for a in evaluation['actions']}
        full=action_lookup[row['summary']['chosen_action']];myopic=action_lookup[row['summary']['one_step_choice']]
        full_driver=max(full['true_horizon_groups'],key=lambda g:full['true_horizon_groups'][g]/eps[g])
        myopic_driver=max(myopic['true_horizon_groups'],key=lambda g:myopic['true_horizon_groups'][g]/eps[g])
        for group,predicted in zip(plan['group_names'],plan['predicted_group_losses']):
            risks.append(dict(dataset=key[0],sample_id=key[1],seed=key[2],selector=row['state_selector'],
                requested_fraction=row['requested_fraction'],actual_fraction=row['actual_fraction'],
                group=group,epsilon=eps[group],floor_group=eps[group]<=1e-6,
                predicted_group_loss=predicted,actual_group_loss=before[group],bias=predicted-before[group],
                drives_before_rho=driver==group,full_horizon_group_loss=full['true_horizon_groups'][group],
                myopic_horizon_group_loss=myopic['true_horizon_groups'][group],
                drives_full_rho=group==full_driver,drives_myopic_rho=group==myopic_driver,
                h3_eligible=_h3_status(row['summary'])=='eligible'))
for (ds,sample,selector,fraction),pairs in sorted(grouped.items()):
    base=dict(dataset=ds,sample_id=sample,independent_unit=json.dumps(pairs[0][0]['independent_unit']),
        selector=selector,requested_fraction=fraction,actual_fraction_min=min(r['actual_fraction'] for _,r in pairs),
        actual_fraction_max=max(r['actual_fraction'] for _,r in pairs),selection_repetitions=len(pairs),
        h3_eligible_rows=sum(_h3_status(r['summary'])=='eligible' for _,r in pairs))
    for metric in METRICS:
        vals=[_metric(r['summary'].get(metric),metric) for _,r in pairs if metric not in H3_METRICS or _h3_status(r['summary'])=='eligible']
        vals=[v for v in vals if v is not None]
        base[metric]=sum(vals)/len(vals) if vals else None
        base[metric+'_n']=len(vals)
    source_rows.append(base)
for group in summary['groups']:
    row={k:v for k,v in group.items() if k not in ['metrics','false_optimism_actions','full_myopic_outcomes','h3_coverage']}
    for metric,stats in group['metrics'].items():
        for name,value in stats.items():row[metric+'_'+name]=value
    for name,values in [('optimism',group['false_optimism_actions']),('h3_outcome',group['full_myopic_outcomes']),('h3_coverage',group['h3_coverage'])]:
        row.update({name+'_'+k:v for k,v in values.items()})
    source=[x for x in source_rows if x['dataset']==group['dataset'] and x['selector']==group['state_selector'] and x['requested_fraction']==group['requested_fraction']]
    for name in ['full_minus_myopic_horizon_rho','full_minus_myopic_horizon_nmae']:
        vals=[r[name] for r in source if r[name] is not None]
        row[name+'_source_wins']=sum(v < -1e-10 for v in vals)
        row[name+'_source_ties']=sum(abs(v)<=1e-10 for v in vals)
        row[name+'_source_losses']=sum(v > 1e-10 for v in vals)
    cell_rows.append(row)
for ds in manifest['validation_panel']:
    tasks=[t for t in result['results'] if t['dataset']==ds]
    rows=[r for t in tasks for r in t['rows']]
    coverage.append(dict(dataset=ds,sources=len({t['sample_id'] for t in tasks}),
        independent_units=len({json.dumps(t['independent_unit']) for t in tasks}),tasks=len(tasks),
        completed_tasks=sum(t['status']=='completed' for t in tasks),failed_tasks=sum(t['status']=='failed' for t in tasks),
        completed_states=sum(r['status']=='completed' for r in rows),failed_states=sum(r['status']=='failed' for r in rows),
        terminal_states=sum(r['status']=='terminal_no_action' for r in rows),
        duplicate_rows=sum(r.get('duplicate_of_fraction') is not None for r in rows),
        h3_eligible_rows=sum(r['status']=='completed' and r.get('duplicate_of_fraction') is None and _h3_status(r['summary'])=='eligible' for r in rows),
        h3_single_step_excluded=sum(r['status']=='completed' and _h3_status(r['summary'])=='single_step' for r in rows),
        unique_saved_states_across_selectors=sum(len(v) for k,v in unique_by_task.items() if k[0]==ds),
        unique_h3_states_across_selectors=sum(len(v) for k,v in unique_h3_by_task.items() if k[0]==ds)))
for name,rows in [('source_metrics.csv',source_rows),('stratified_metrics.csv',cell_rows),('group_risks.csv',risks),('coverage.csv',coverage)]:
    with (out/name).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
atomic_json(out/'coverage.json',dict(datasets=coverage,null_metric_counts=dict(nulls),
    formal_status=summary['task_status'],state_status=summary['row_status'],
    note='All means stay within dataset/state-selector/requested-fraction strata; actual fractions and source IDs retained. Empty states coincide across selector strata and are not independent observations.'))
lines=['# 实际多步根动作对照', '',
    '仅列 multi_step_comparison_eligible=true 的分层。目标 30% 的 84 行均只有一步，不列入本表；完整 H1/H2 仍保留它们。', '',
    '每格先平均同源两个选择种子，再等权平均两个源样本。Δ=Full−Myopic，负值更好；源胜/平/负比较每源平均差值（数值判平 1e-10）。所有费用是该状态内各根动作共同终点总费用，不能跨状态来源当作相同预算。', '',
    '0% 时三个来源是同一空状态，仅保留 random 分层的一份展示；自动报告和 CSV 保留全部来源，不能把三份当成独立证据。', '',
    '| 数据集 | 来源 | 目标比例 | 实际比例 | 源/选择行 | Δρ | ρ 源胜/平/负 | ΔNMAE | NMAE 源胜/平/负 |',
    '|---|---|---:|---|---|---:|---|---:|---|']
for row in cell_rows:
    if not row['h3_coverage_eligible_row_count']:continue
    if row['requested_fraction']==0 and row['state_selector']!='random':continue
    metric=lambda name:row[name+'_mean']
    triplet=lambda name:'/'.join(str(row[name+'_source_'+suffix]) for suffix in ['wins','ties','losses'])
    lines.append(f"| {row['dataset']} | {row['state_selector']} | {row['requested_fraction']:.0%} | {row['actual_fraction_min']:.2%}–{row['actual_fraction_max']:.2%} | {row['source_count']}/{row['seed_row_count']} | {metric('full_minus_myopic_horizon_rho'):+.6g} | {triplet('full_minus_myopic_horizon_rho')} | {metric('full_minus_myopic_horizon_nmae'):+.6g} | {triplet('full_minus_myopic_horizon_nmae')} |")
(out/'H3_MATCHED_STATES.md').write_text('\n'.join(lines)+'\n')
print(json.dumps(dict(datasets=coverage,null_metric_counts=dict(nulls))))
