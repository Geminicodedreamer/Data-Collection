"""Offline repeat-aware analysis; no fitting, selection, or source mutation."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from common import read,save,csv_write,aggregate,sha
from collectbench.review_statistics import paired_summary
from collectbench.utils import array_hash,digest

p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args()
root=a.root;out=root/'analysis';out.mkdir(exist_ok=True)
queue=read(root/'queue_status.json')
assert queue['status']=='completed', 'Do not present a stopped queue as a full experiment'
stages={}
for name in ('external-smoke','selection-smoke','deep-smoke','external-full','selection-full','deep-full-s0','deep-full-s1','deep-full-s2'):
    stages[name]=read(root/name/'verification.json')
    assert stages[name]['status']=='verified',name
assert stages['external-full']['verified_rows']==840
assert stages['selection-full']['verified_jobs']==84
assert all(stages[f'deep-full-s{s}']['verified_rows']==336 for s in (0,1,2))
fields=['nmae','remaining_nmae','rho','jar_nmae','jar_remaining_nmae','jar_rho','delta_nmae','delta_remaining_nmae','delta_rho','cost_total','inference_seconds']
rows=[];failures=[];seen=set();binding={};external_repeat_outputs={};convergence=[];fits=[];histories=[]
populations=read(root/'bootstrap/training-populations.json')
for phase in ('external-full','deep-full-s0','deep-full-s1','deep-full-s2'):
    folder=root/phase;result=read(folder/'results.json');reg=read(folder/'registration.json');fitseed=reg['external_fit_seed']
    for row in result['rows']:
        ident=row['identity']
        if row['status']!='completed':failures.append(dict(phase=phase,**row));continue
        key=(ident['dataset'],ident['sample_id'],ident['selection_seed'],ident['adaptation_seed'],ident['selector'])
        state=tuple(ident[k] for k in ('mask_hash','paid_entry_mask_hash','checkpoint_hash','reference_hash','payments_hash','trajectory_evidence_hash'))
        if key in binding:assert binding[key]==state
        else:binding[key]=state
        unique=(phase,*key,ident['method']);assert unique not in seen;seen.add(unique)
        repeat_key=(phase,ident['dataset'],ident['sample_id'],ident['selection_seed'],ident['selector'],ident['method'])
        repeat_output=(ident['mask_hash'],row['prediction_hash'])
        if repeat_key in external_repeat_outputs:assert external_repeat_outputs[repeat_key]==repeat_output
        else:external_repeat_outputs[repeat_key]=repeat_output
        rows.append(dict(phase=phase,dataset=ident['dataset'],sample_id=ident['sample_id'],source_unit=ident['independent_unit'],
            selection_seed=ident['selection_seed'],jar_continuation_seed=ident['adaptation_seed'],external_fit_seed=fitseed,
            selector=ident['selector'],method=ident['method'],nmae=row['fixed_nmae'],remaining_nmae=row['remaining_nmae'],rho=row['rho'],
            jar_nmae=row['jar_reference']['fixed_nmae'],jar_remaining_nmae=row['jar_reference']['remaining_nmae'],jar_rho=row['jar_reference']['rho'],
            delta_nmae=row['delta_nmae_vs_jar'],delta_remaining_nmae=row['remaining_nmae']-row['jar_reference']['remaining_nmae'],
            delta_rho=row['rho']-row['jar_reference']['rho'],cost_total=row['cost_total'],inference_seconds=row['inference_seconds'],
            mask_hash=ident['mask_hash'],external_fit_identity=ident['external_fit_identity']))
        if ident['method']=='softimpute':
            convergence.append(dict(dataset=ident['dataset'],sample_id=ident['sample_id'],selector=ident['selector'],
                selection_seed=ident['selection_seed'],jar_continuation_seed=ident['adaptation_seed'],**row['inference']))
    for f in sorted((folder/'fitted').glob('*/*/fit.json')):
        fit=read(f);d,method=f.parent.parent.name,f.parent.name
        assert set(fit['training_ids'])==set(populations[d]['training_ids'])
        assert not set(fit['training_ids'])&set(populations[d]['development_ids'])
        assert sha(f.parent/'training.npz')==fit['training_artifact_hash']
        assert digest({k:v for k,v in fit.items() if k not in ('fit_identity','fit_seconds','training_artifact_hash')})==fit['fit_identity']
        with np.load(f.parent/'training.npz',allow_pickle=False) as training:
            assert array_hash(training['normalized'])==fit['normalized_training_hash']
        if method in ('gain','brits'):
            with np.load(f.parent/'model.npz',allow_pickle=False) as weights:
                assert all(array_hash(weights[k])==h for k,h in fit['weights'].items())
        history=fit.get('training_history',[])
        if history:assert len(history)==256 and np.isfinite(history).all()
        fits.append(dict(phase=phase,dataset=d,method=method,external_fit_seed=fitseed,fit_seconds=fit['fit_seconds'],
            compute_device=fit.get('compute_device'),updates=len(history),fit_identity=fit['fit_identity'],
            first_loss=history[0] if history else None,last_loss=history[-1] if history else None,
            first32_mean=float(np.mean(history[:32])) if history else None,last32_mean=float(np.mean(history[-32:])) if history else None,
            last32_std=float(np.std(history[-32:],ddof=1)) if history else None,
            warnings=fit.get('fit_warnings',[]),training_record_count=len(fit['training_ids'])))
        histories.extend(dict(dataset=d,method=method,external_fit_seed=fitseed,step=i+1,loss=v) for i,v in enumerate(history))
assert len(rows)==1848 and not failures
records=aggregate(rows,['dataset','sample_id','source_unit','selector','method','external_fit_seed'],fields)
assert all(r['rows_averaged']==6 for r in records)
record_means=aggregate(records,['dataset','sample_id','source_unit','selector','method'],fields)
dataset_means=aggregate(record_means,['dataset','selector','method'],fields)
seed_means=aggregate(records,['dataset','selector','method','external_fit_seed'],fields)
seed_summary=[]
for d,selector,method in sorted({(r['dataset'],r['selector'],r['method']) for r in seed_means}):
    rr=[r for r in seed_means if (r['dataset'],r['selector'],r['method'])==(d,selector,method)]
    seed_summary.append(dict(dataset=d,selector=selector,method=method,fit_seeds=len(rr),
        **{f+'_mean':float(np.mean([r[f] for r in rr])) for f in ('nmae','delta_nmae','rho')},
        **{f+'_fit_seed_sd':float(np.std([r[f] for r in rr],ddof=1)) if len(rr)>1 else None for f in ('nmae','delta_nmae','rho')}))
clusters=aggregate(record_means,['dataset','source_unit','selector','method'],fields)
source_stats=[]
for selector,method in sorted({(r['selector'],r['method']) for r in clusters}):
    selected=[r for r in clusters if (r['selector'],r['method'])==(selector,method)]
    assert len(selected)==10
    source_stats.append(dict(selector=selector,method=method,
        external_minus_jar=paired_summary([r['delta_nmae'] for r in selected],draws=20000,seed=20261025),
        direction='Negative favors external method. Source-cluster descriptive sensitivity; no independent confirmatory significance.'))
for name,data in [('external_rows',rows),('external_record_fit_means',records),('external_record_means',record_means),
    ('external_dataset_means',dataset_means),('external_source_cluster_means',clusters),('external_fit_seed_dataset_means',seed_means),
    ('external_fit_seed_summary',seed_summary),('fit_summary',fits),('training_curves',histories),('softimpute_convergence',convergence)]:
    csv_write(out/(name+'.csv'),data)
save(out/'external_source_cluster_statistics.json',source_stats)

selroot=root/'selection-full';jobs=read(selroot/'results.json')['jobs']
selection=[];replays=[];paid=[]
for job in jobs:
    assert job['status']=='completed'
    directory=selroot/job['directory'];ident={k:job[k] for k in ('dataset','sample_id','source_unit','adaptation_seed','selection_seed')}
    finals={arm:read(directory/arm/'result.json') for arm in ('layout','quota_random','random')}
    assert len({r['rows'][0]['fixed_nmae'] for r in finals.values()})==1
    assert len({(r['rows'][-1]['count'],r['rows'][-1]['cost_total']) for r in finals.values()})==1
    for control in ('quota_random','random'):
        l,c=finals['layout'],finals[control]
        row=dict(ident,control=control,layout_nmae=l['rows'][-1]['fixed_nmae'],control_nmae=c['rows'][-1]['fixed_nmae'],
            layout_rho=l['rows'][-1]['rho'],control_rho=c['rows'][-1]['rho'],
            delta_nmae=l['rows'][-1]['fixed_nmae']-c['rows'][-1]['fixed_nmae'],delta_rho=l['rows'][-1]['rho']-c['rows'][-1]['rho'],
            direct_advantage=l['cumulative_direct_removal']-c['cumulative_direct_removal'],
            remaining_advantage=l['cumulative_remaining_change']-c['cumulative_remaining_change'],
            initial_difficulty_difference=l['initial_selected_difficulty']-c['initial_selected_difficulty'])
        assert np.isclose(row['delta_nmae']+row['direct_advantage']+row['remaining_advantage'],0,atol=1e-9)
        selection.append(row)
    for f in sorted((directory/'replay').glob('*/result.json')):
        r=read(f);actions=r['actions'];assert len(actions)==33 and all(x['status']=='completed' for x in actions)
        assert len({(len(x['units']),x['cost']) for x in actions})==1
        plan=read(f.parent/'plan.json')
        assert r['state_hash']==plan['state_hash']
        layout=next(x for x in actions if x['selector']=='layout')
        for kind,prefix in [('uniform','random_'),('same_quota','quota_random_')]:
            control=[x for x in actions if x['selector'].startswith(prefix)];assert len(control)==16
            control_nmae=float(np.mean([x['metrics']['fixed_nmae'] for x in control]))
            row=dict(ident,control=kind,state_source=r['identity']['state_source'],fraction=r['target_fraction'],
                actual_fraction=r['actual_fraction'],state_hash=r['state_hash'],paid_reports=r['actual_report_count'],cost_before=r['cost_before'],
                batch_count=len(layout['units']),batch_cost=layout['cost'],before_nmae=r['before']['fixed_nmae'],
                layout_nmae=layout['metrics']['fixed_nmae'],control_nmae=control_nmae,
                delta_nmae=layout['metrics']['fixed_nmae']-control_nmae,
                direct_advantage=layout['direct_removal']-float(np.mean([x['direct_removal'] for x in control])),
                remaining_advantage=layout['remaining_change']-float(np.mean([x['remaining_change'] for x in control])),
                layout_gain=layout['nmae_improvement'],control_gain=float(np.mean([x['nmae_improvement'] for x in control])))
            assert np.isclose(row['delta_nmae']+row['direct_advantage']+row['remaining_advantage'],0,atol=1e-9)
            replays.append(row)
        paid.append(dict(ident,state_source=r['identity']['state_source'],fraction=r['target_fraction'],actual_fraction=r['actual_fraction'],
            paid_reports=r['actual_report_count'],cost_before=r['cost_before'],batch_count=len(layout['units']),batch_cost=layout['cost'],state_hash=r['state_hash']))
sf=['layout_nmae','control_nmae','layout_rho','control_rho','delta_nmae','delta_rho','direct_advantage','remaining_advantage','initial_difficulty_difference']
sr=aggregate(selection,['dataset','sample_id','source_unit','control'],sf)
sd=aggregate(sr,['dataset','control'],sf)
sc=aggregate(sr,['dataset','source_unit','control'],sf)
rf=['actual_fraction','paid_reports','cost_before','batch_count','batch_cost','before_nmae','layout_nmae','control_nmae','delta_nmae','direct_advantage','remaining_advantage','layout_gain','control_gain']
rr=aggregate(replays,['dataset','sample_id','source_unit','control','state_source','fraction'],rf)
rd=aggregate(rr,['dataset','control','state_source','fraction'],rf)
rc=aggregate(rr,['dataset','source_unit','control','state_source','fraction'],rf)
for name,data in [('selection_paired_rows',selection),('selection_record_means',sr),('selection_dataset_means',sd),
    ('selection_source_cluster_means',sc),('replay_state_pairs',replays),('replay_record_means',rr),('replay_dataset_means',rd),
    ('replay_source_cluster_means',rc),('exact_purchase_audit',paid)]:csv_write(out/(name+'.csv'),data)
selstats=[dict(control=c,summary=paired_summary([r['delta_nmae'] for r in sc if r['control']==c],draws=20000,seed=20261025)) for c in ('quota_random','random')]
replaystats=[]
for c,origin,fraction in sorted({(r['control'],r['state_source'],r['fraction']) for r in rc}):
    v=[r for r in rc if (r['control'],r['state_source'],r['fraction'])==(c,origin,fraction)];assert len(v)==10
    replaystats.append(dict(control=c,state_source=origin,fraction=fraction,
        summary=paired_summary([r['delta_nmae'] for r in v],draws=20000,seed=20261025)))
save(out/'selection_source_cluster_statistics.json',selstats);save(out/'replay_source_cluster_statistics.json',replaystats)
summary=dict(status='completed',code=read(root/'queue_registration.json')['source'],source_result_commit='241cdbb1eb019e088c23f6a1ba1e3e7dbabeb8fa',
    stages=stages,external_full_rows=len(rows),selection_full_jobs=len(jobs),selection_full_trajectories=len(jobs)*3,
    replay_states=len(paid),replay_actions=len(paid)*33,failed_rows=len(failures),
    external_dataset_means=dataset_means,external_fit_seed_summary=seed_summary,selection_dataset_means=sd,replay_dataset_means=rd,
    source_cluster_statistics=dict(external=source_stats,selection=selstats,replay=replaystats),
    fit_count=len(fits),deep_fit_count=sum(bool(f['updates']) for f in fits),
    fit_identity_audit=dict(status='passed',all_train_ids_match_frozen_population=True,all_train_development_disjoint=True,
        all_training_arrays_and_fit_identities_verified=True,all_deep_weight_array_hashes_verified=True,
        external_predictions_identical_across_jar_repeats=True,unique_external_mask_fit_cases=len(external_repeat_outputs)),
    softimpute=dict(cases=len(convergence),converged=sum(bool(x['converged']) for x in convergence),
        iteration_limit=sum(not x['converged'] for x in convergence)),
    timing=dict(total_queue_stage_seconds=sum(x['seconds'] for x in queue['commands']),commands=queue['commands']),
    interpretation='Average selection and JAR continuation repeats within each record/external-fit seed, then external seeds within record. Ten natural source clusters; dataset means equal weight two records. External fit-seed SD is separate, not extra source n. Post-selection development analysis, no confirmatory or SOTA claim.')
save(root/'summary.json',summary);save(out/'summary.json',summary);save(out/'failures.json',failures)
print('Combined analysis complete:',len(rows),'same-mask rows;',len(jobs)*3,'trajectories;',len(paid),'states;',len(paid)*33,'actions')
