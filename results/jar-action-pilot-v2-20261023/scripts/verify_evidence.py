#!/usr/bin/env python
"""Verify saved evidence without model inference or any new acquisition decision."""
import argparse
from collections import Counter
import csv
import json
import os
from pathlib import Path
import sys
import traceback

import numpy as np
REPO=Path(os.environ['JAR_ACTION_REPO'])
ROOT=Path(os.environ['JAR_ACTION_ROOT'])
sys.path.insert(0,str(REPO))
from collectbench.action_value_diagnostics import summarize_state
from collectbench.checkpoint import load_checkpoint
from collectbench.data import SparseDataset, build_task
from collectbench.development import partition_training
from collectbench.oracle import ObservationOracle
from collectbench.quality import evaluate
from collectbench.utils import array_hash, atomic_json, digest, file_hash, read_json, source_identity
from methods.joint_acquisition.model import reveal_batch


def equal(actual,expected):
    if isinstance(expected,dict):
        assert set(actual)==set(expected),(set(actual)^set(expected))
        for key in expected:equal(actual[key],expected[key])
    elif isinstance(expected,list):
        assert len(actual)==len(expected)
        for a,b in zip(actual,expected):equal(a,b)
    elif isinstance(expected,(float,int)) and not isinstance(expected,bool):
        assert np.isclose(actual,expected,rtol=1e-11,atol=1e-11),(actual,expected)
    else: assert actual==expected,(actual,expected)


def prediction_check(prediction,state,reference,task):
    assert prediction.shape==(task.n_entries,)
    assert np.isfinite(prediction).all()
    assert np.array_equal(prediction[state.mask],reference[state.mask])
    return evaluate(prediction,reference,task,state)


def main(profile):
    out=ROOT/profile
    manifest=read_json(ROOT/(profile+'.json'))
    result=read_json(out/'results.json')
    identity=read_json(out/'manifest_identity.json')
    assert read_json(out/'manifest.json')==manifest
    assert result['manifest_hash']==identity['manifest_hash']==digest(manifest)
    assert identity['source']==source_identity()
    assert identity['device']=='cuda'
    specs={(s['dataset'],s['sample_id'],s['master_seed']):s for s in manifest['tasks']}
    sources={}; seen=set(); errors=[]; retained=[]; counts=Counter(); state_checks=[]
    for record in result['results']:
        key=record['dataset'],record['sample_id'],record['master_seed']
        assert key in specs and key not in seen,key
        seen.add(key);spec=specs[key]
        if record['status']!='completed':retained.append(record)
        try:
            if not record['rows']:
                continue
            ds_key=(spec['dataset'],spec['split'])
            if ds_key not in sources:
                source=SparseDataset(spec['dataset'],'val' if spec['split']=='val' else 'train',spec['data_root'],spec['layout'])
                if spec['split']=='train_nested':
                    _,source.records=partition_training(source.records)
                    source.by_id={r['sample_id']:r for r in source.records}
                sources[ds_key]=source
            source=sources[ds_key]
            task,reference,provenance=build_task(source,spec['sample_id'],spec['thresholds'],spec['config'],spec['master_seed'])
            folder=Path(record['task_directory'])
            task_identity=read_json(folder/'identity.json')
            assert task_identity['reference_hash']==array_hash(reference)
            assert task_identity['spec_hash']==digest(spec)
            assert task_identity['device']=='cuda' and task_identity['source']==identity['source']
            prior={}
            for row in record['rows']:
                counts[row['status']]+=1
                selector=row['state_selector']
                if row['status']=='failed':
                    assert read_json(folder/selector/'failure.json')==row
                    continue
                fraction=row['requested_fraction']
                state_dir=folder/selector/str(fraction)
                assert read_json(state_dir/'result.json')==row
                assert row['identity_hash']==digest(task_identity)
                for name,sha in row['artifact_hashes'].items():
                    assert file_hash(state_dir/name)==sha,name
                    counts['artifact_hashes']+=1
                snapshot=load_checkpoint(state_dir/'paid_state.npz')
                oracle=ObservationOracle(task,reference);oracle.restore(snapshot);state=oracle.state()
                assert state.hash==row['state_hash']
                equal(row['cost_total'],state.cost_total)
                equal(row['actual_fraction'],state.cost_total/task.cost_full)
                pkey=selector,state.hash
                if 'duplicate_of_fraction' in row:
                    assert pkey in prior and prior[pkey]==row['duplicate_of_fraction']
                    counts['duplicate_rows']+=1
                else:assert pkey not in prior
                prior.setdefault(pkey,fraction)
                if row['status']=='terminal_no_action':
                    assert not np.any(~state.purchased & (task.unit_costs<=task.budget_cap-state.cost_total+1e-9))
                    continue
                plan=read_json(state_dir/'plan.json');evaluation=read_json(state_dir/'evaluation.json')
                assert digest(plan)==row['frozen_plan_hash'] and plan['state_hash']==state.hash
                equal(plan['cost_total'],state.cost_total)
                equal(plan['group_epsilons'],[g.epsilon for g in task.quality_contract.groups])
                assert len(plan['single_units'])<=manifest['diagnostic']['max_single_units']
                planned={a['action_id']:a for a in plan['actions']}
                evaluated={a['action_id']:a for a in evaluation['actions']}
                assert len(planned)==len(plan['actions']) and set(planned)==set(evaluated)
                costs=[];steps=[];expected_arrays={'before'}
                with np.load(state_dir/'predictions.npz',allow_pickle=False) as predictions:
                    assert np.array_equal(predictions['before'],np.asarray(plan['prediction']))
                    before=prediction_check(predictions['before'],state,reference,task)
                    equal(before,evaluation['before']);counts['predictions_recomputed']+=1
                    planned_singles={s['unit']:s for s in plan['single_units']}
                    assert set(planned_singles)=={s['unit'] for s in evaluation['single_units']}
                    for single in evaluation['single_units']:
                        unit=single['unit'];arr='unit_'+str(unit);expected_arrays.add(arr)
                        for k,v in planned_singles[unit].items():equal(single[k],v)
                        assert not state.purchased[unit]
                        future=reveal_batch(task,state,[unit],reference)
                        metrics=prediction_check(predictions[arr],future,reference,task)
                        equal(single['true_rho_gain'],before['rho']-metrics['rho'])
                        equal(single['true_group_gain'],[before['group_losses'][g.name]-metrics['group_losses'][g.name] for g in task.quality_contract.groups])
                        equal(single['cost'],task.unit_costs[unit])
                        counts['predictions_recomputed']+=1;counts['single_probes']+=1
                    for aid,action in evaluated.items():
                        for k,v in planned[aid].items():equal(action[k],v)
                        future=state
                        assert action['continuation'][0]['units']==action['units']
                        for i,step in enumerate(action['continuation']):
                            units=step['units']
                            assert len(units)==len(set(units)) and not future.purchased[units].any()
                            future=reveal_batch(task,future,units,reference)
                            assert future.cost_total<=task.budget_cap+1e-9
                            equal(future.cost_total,step['cost_total'])
                            if i==0:
                                equal(action['cost'],future.cost_total-state.cost_total)
                                metrics=prediction_check(predictions[aid+'_one_step'],future,reference,task)
                                equal(action['true_one_step_rho'],metrics['rho'])
                                equal(action['true_one_step_nmae'],metrics['fixed_nmae'])
                                equal(action['true_one_step_groups'],metrics['group_losses'])
                        equal(action['final_cost'],future.cost_total)
                        assert action['final_paid_mask_hash']==array_hash(future.purchased)
                        metrics=prediction_check(predictions[aid+'_horizon'],future,reference,task)
                        equal(action['true_horizon_rho'],metrics['rho'])
                        equal(action['true_horizon_nmae'],metrics['fixed_nmae'])
                        equal(action['true_horizon_groups'],metrics['group_losses'])
                        expected_arrays.update([aid+'_one_step',aid+'_horizon'])
                        costs.append(action['final_cost']);steps.append(len(action['continuation']))
                        counts['predictions_recomputed']+=2;counts['batch_probes']+=1
                    assert set(predictions.files)==expected_arrays
                assert len(set(steps))==1 and all(np.isclose(c,costs[0],rtol=0,atol=1e-8) for c in costs)
                rebuilt=summarize_state(plan,evaluation['actions'],evaluation['single_units'],before)
                equal(rebuilt,evaluation['summary']);equal(rebuilt,row['summary'])
                equal(rebuilt['screening_regret']+rebuilt['scoring_regret'],rebuilt['total_regret'])
                assert rebuilt['multi_step_comparison_eligible']==(steps[0]>1)
                if 'duplicate_of_fraction' not in row:
                    counts['h3_eligible' if steps[0]>1 else 'h3_single_step_excluded']+=1
                state_checks.append(dict(dataset=key[0],sample_id=key[1],seed=key[2],selector=selector,
                    requested_fraction=fraction,actual_fraction=row['actual_fraction'],horizon_steps=steps[0],
                    comparison_horizon_cost=costs[0],h3_eligible=steps[0]>1,duplicate='duplicate_of_fraction' in row))
        except Exception as exc:
            errors.append(dict(task=key,error=repr(exc),traceback=traceback.format_exc()))
    assert seen==set(specs),(seen^set(specs))
    csv_rows=list(csv.DictReader((out/'records.csv').open()))
    assert len(csv_rows)==sum(max(1,len(r['rows'])) for r in result['results'])
    report=dict(integrity_passed=not errors,profile=profile,source=source_identity(),task_count=len(seen),
        completed_tasks=result['completed'],failed_tasks=result['failed'],counts=dict(counts),errors=errors,
        retained_failed_tasks=retained,state_checks=state_checks,
        scope='Offline artifact/receipt/prediction/metric verification, no model inference, no new selection, no threshold change.')
    atomic_json(ROOT/(profile+'-verification.json'),report)
    print(json.dumps({k:report[k] for k in ['integrity_passed','task_count','completed_tasks','failed_tasks','counts','errors']}))
    return int(bool(errors))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('profile',choices=['smoke','pilot'])
    raise SystemExit(main(parser.parse_args().profile))
