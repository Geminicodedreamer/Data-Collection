"""Export descriptive, source-first comparisons from the automatic reports."""
import csv
import json
import math
import os
from pathlib import Path

root = Path(os.environ['JAR_V3_ROOT'])
summary = json.loads((root / 'pilot/report/summary.json').read_text())
probes = json.loads((root / 'pilot/report/matched_state_summary.json').read_text())
out = root / 'analysis'
out.mkdir(exist_ok=True)
groups = {(r['dataset'], r['budget_fraction'], r['selector']): r for r in summary['groups']}
probe_groups = {(r['dataset'], r['state_origin'], r['requested_fraction'], r['selector']): r for r in probes['groups']}
datasets = ['room_occupancy', 'occupancy_detection', 'movement_rss', 'metro_traffic', 'tetouan_power', 'seoul_bike', 'har']
contrasts = [
    ('one_step', 'jar_myopic', 'jar_full'),
    ('two_step_global_ratio', 'jar_global', 'jar_full'),
    ('one_step_global_nmae', 'jar_global_myopic', 'jar_myopic'),
    ('remove_effect_filter', 'jar_no_impact', 'jar_full'),
    ('sampled_world_rho', 'world_error_rho', 'jar_myopic'),
    ('sampled_world_global', 'world_error_global', 'jar_global_myopic'),
]


def decision(a, b):
    tolerance = 1e-10 + 1e-8 * max(abs(a), abs(b))
    return 'tie' if abs(a - b) <= tolerance else 'lower' if a < b else 'higher'


def source_outcomes(rows, arm, baseline, metric):
    left = {r['sample_id']: r for r in rows if r['selector'] == arm}
    right = {r['sample_id']: r for r in rows if r['selector'] == baseline}
    outcomes = [decision(left[key][metric], right[key][metric]) for key in left.keys() & right.keys()]
    return {name: outcomes.count(name) for name in ('lower', 'tie', 'higher')}


full_random, controlled, matched_full, matched_controls = [], [], [], []
for dataset in datasets:
    for budget in (.2, .4):
        full, random = [groups[dataset, budget, arm] for arm in ('jar_full', 'random')]
        if not full['complete_source_records']:
            continue
        fm, rm = full['metrics'], random['metrics']
        assert math.isclose(fm['cost_total'], rm['cost_total'], abs_tol=1e-9, rel_tol=0)
        local = [r for r in summary['source_rows'] if (r['dataset'], r['budget_fraction']) == (dataset, budget)]
        row = dict(dataset=dataset, budget_fraction=budget, complete_source_records=full['complete_source_records'],
            independent_units=full['independent_units'], actual_cost_mean=fm['cost_total'])
        for metric in ('fixed_nmae','rho','max_group_loss','cumulative_direct_removal','cumulative_remaining_change'):
            row.update({f'full_{metric}':fm[metric], f'random_{metric}':rm[metric], f'delta_{metric}':fm[metric]-rm[metric]})
        row.update(nmae_percent_change=100*(fm['fixed_nmae']/rm['fixed_nmae']-1),
            rho_percent_change=100*(fm['rho']/rm['rho']-1),
            nmae_relation=decision(fm['fixed_nmae'],rm['fixed_nmae']),rho_relation=decision(fm['rho'],rm['rho']))
        full_random.append(row)
        for label, arm, baseline in contrasts:
            left, right = [groups[dataset,budget,a]['metrics'] for a in (arm,baseline)]
            row = dict(dataset=dataset,budget_fraction=budget,contrast=label,arm=arm,baseline=baseline)
            for metric in ('fixed_nmae','rho','max_group_loss','cumulative_direct_removal','cumulative_remaining_change'):
                row['delta_'+metric]=left[metric]-right[metric]
            for metric in ('fixed_nmae','rho'):
                row.update({metric+'_'+key+'_sources':value for key,value in source_outcomes(local,arm,baseline,metric).items()})
            controlled.append(row)
    for origin,fraction in [('common_initial',0.),('random',.2),('jar_full',.2)]:
        group=probe_groups[dataset,origin,fraction,'jar_full']
        if not group['source_count']:
            continue
        selected=[r for r in probes['source_rows'] if (r['dataset'],r['state_origin'],r['requested_fraction'])==(dataset,origin,fraction)]
        full=[r for r in selected if r['selector']=='jar_full']
        row=dict(dataset=dataset,state_origin=origin,requested_fraction=fraction,source_records=group['source_count'],
            actual_fraction_min=min(r['actual_fraction_min'] for r in full),actual_fraction_max=max(r['actual_fraction_max'] for r in full),
            root_cost_mean=sum(r['root_cost'] for r in full)/len(full),
            full_remaining_negative_sources=sum(r['remaining_change'] < -1e-10 for r in full),
            random_remaining_negative_sources=sum(r['random_remaining_change'] < -1e-10 for r in full))
        for metric,stats in group['metrics'].items():
            row.update({f'full_{metric}':stats['mean'],f'random_{metric}':stats['random_mean'],f'delta_{metric}':stats['mean_difference']})
        for metric in ('fixed_nmae','rho'):
            row.update({metric+'_'+key+'_sources':group['metrics'][metric][key+'_count'] for key in ('lower','tie','higher')})
        assert math.isclose(row['delta_direct_removal']+row['delta_remaining_change'],-row['delta_fixed_nmae'],rel_tol=1e-8,abs_tol=1e-10)
        matched_full.append(row)
        for label,arm,baseline in contrasts:
            left,right=[probe_groups[dataset,origin,fraction,a]['metrics'] for a in (arm,baseline)]
            item=dict(dataset=dataset,state_origin=origin,requested_fraction=fraction,contrast=label,arm=arm,baseline=baseline)
            for metric in ('fixed_nmae','rho','max_group_loss','direct_removal','remaining_change'):
                item['delta_'+metric]=left[metric]['mean']-right[metric]['mean']
            for metric in ('fixed_nmae','rho'):
                item.update({metric+'_'+key+'_sources':value for key,value in source_outcomes(selected,arm,baseline,metric).items()})
            matched_controls.append(item)
tables=dict(full_vs_random=full_random,trajectory_interventions=controlled,
    matched_full_vs_random=matched_full,matched_interventions=matched_controls)
for name,rows in tables.items():
    with (out/(name+'.csv')).open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]) if rows else ['no_complete_rows'])
        writer.writeheader();writer.writerows(rows)
(out/'comparisons.json').write_text(json.dumps(dict(
    interpretation='Descriptive development comparisons. Seeds averaged within each source first; sources equally weighted. Matched-state origin strata kept separate. Four random actions are a finite reference, not four independent source records.',
    tables=tables),indent=2)+'\n')
print(json.dumps({name:len(rows) for name,rows in tables.items()}))
