"""Portable protocol/training/purchase audits plus exact historical control evidence."""
import argparse, json, hashlib
from pathlib import Path
from collections import defaultdict
import numpy as np
from collectbench.utils import digest, file_hash, read_json, atomic_json
from collectbench.development import checkpoint_training_ids

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args();root=a.root
 out=root/'analysis';out.mkdir(exist_ok=True)
 reg=read_json(root/'registration.json');specs={s['dataset']:s for s in reg['base_panel']['tasks']}
 training=[];controls=[];prefix=[];fixed_masks=[]
 for dataset,spec in specs.items():
  frozen=spec['jar_checkpoint_hash'];layout=root/'training/layouts'/dataset
  fit=read_json(layout/'fit.json');state=read_json(layout/'jar_feedback.checkpoint');meta=read_json(layout/'jar_feedback.checkpoint.collection.json')
  assert fit['frozen_JAR_unchanged'] and fit['identity']['jar_hash']==frozen
  assert not set(fit['training_records'])&set(spec['provenance']['development_source']['ids'])
  assert file_hash(layout/'jar_feedback.checkpoint')==fit['checkpoint_hash']==meta['checkpoint_hash']
  assert state['selected_config']==fit['selected_config']
  for name in ('minimum_distance','boundary_distance'):assert name in fit['selected_config']
  from collectbench.legacy_runtime.data import grid_coordinates
  coords=grid_coordinates(tuple(state['layout']['grid_shape']));active=np.ptp(coords,axis=0)>1e-12
  rank=state['ranking'][:state['residual_rank_length']]
  dist=np.linalg.norm(coords[rank,None]-coords[rank][None],axis=-1)+np.eye(len(rank))*1e6
  assert np.min(dist)>=state['selected_config']['minimum_distance']-1e-12
  assert np.all((coords[rank][:,active]>=state['selected_config']['boundary_distance']-1e-12)&(coords[rank][:,active]<=1-state['selected_config']['boundary_distance']+1e-12))
  bankdir=root/'training/mask_banks'/dataset;bank=read_json(bankdir/'bank.json')
  assert bank['training_only'] and bank['all_families_equal_count']
  assert set(bank['identity']['records'])==set(spec['provenance']['checkpoint_training_records']['jar'])
  for name,h in bank['evidence_hashes'].items():
   assert file_hash(bankdir/name)==h
   with np.load(bankdir/name) as d:
    assert np.all(d['purchased'].sum(axis=2)==d['counts'][None])
  for seed in (0,1,2):
   paths=[root/'training/adaptation'/dataset/c/f's{seed}' for c in ('random_control','mask_mixture')]
   adap=[read_json(d/'adaptation.json') for d in paths]
   assert adap[0]['schedule']==adap[1]['schedule'] and adap[0]['schedule_hash']==adap[1]['schedule_hash']
   assert all(x['prior_unchanged'] and x['impact_head_weights_unchanged'] and len(x['history'])==256 for x in adap)
   assert all(x['identity']['parent_checkpoint_hash']==frozen for x in adap)
   for x,y in zip(adap[0]['history'],adap[1]['history']):
    assert (x['sample_id'],x['prefix'],x['purchase_count'],x['cost_total'])==(y['sample_id'],y['prefix'],y['purchase_count'],y['cost_total'])
   with np.load(paths[0]/'model.npz') as r,np.load(paths[1]/'model.npz') as m:
    for key in r.files:
     if not key.startswith('net_') or key.startswith('net_impact.'):
      np.testing.assert_array_equal(r[key],m[key])
   training.append(dict(dataset=dataset,seed=seed,matched_schedule_hash=adap[0]['schedule_hash'],updates=256,weights_and_prior_match=True,
    masks_differing_steps=sum(x['mask_hash']!=y['mask_hash'] for x,y in zip(adap[0]['history'],adap[1]['history']))))
 # Audit immutable manifest settings and input identities across all variants.
 frozenmanifest=read_json(root/'pilot-frozen-s0/manifest.json');base={ (s['dataset'],s['sample_id'],s['master_seed']):s for s in frozenmanifest['tasks']}
 for phase in sorted(p.name for p in root.glob('pilot-*') if p.is_dir()):
  m=read_json(root/phase/'manifest.json')
  for s in m['tasks']:
   b=base[s['dataset'],s['sample_id'],s['master_seed']]
   assert all(s[k]==b[k] for k in ('config','thresholds','data_root','split','asts_checkpoint_hash','asts_metadata_hash','jar_layout_checkpoint_hash','jar_layout_metadata_hash'))
   assert s['provenance']['expected_data_identity']==b['provenance']['expected_data_identity']
   trained=set(s['provenance']['checkpoint_training_records']['jar'])|set(s['provenance']['checkpoint_training_records']['asts'])|set(s['provenance']['checkpoint_training_records']['jar_layout'])
   assert not trained&set(m['validation_panel'][s['dataset']]['ids'])
  prefix.append(dict(profile=phase,settings_and_hashes_unchanged=True,training_disjoint=True))
 # Compare every frozen old-control record available in the newly registered panel.
 def rows(directory):return [dict(r,dataset=t['dataset'],sample_id=t['sample_id'],seed=t['master_seed']) for t in read_json(directory/'results.json')['results'] for r in t['rows']]
 def key(r):return r['dataset'],r['sample_id'],r['seed'],r['budget_fraction'],r['selector']
 def ev(directory,row,phase):
  old=Path(row['trajectory_dir']);parent=next(p for p in old.parents if p.name==phase)
  where=directory/old.relative_to(parent);m=read_json(where/'metrics.json');return np.load(where/m['evidence_file'])
 historical=root/'historical_reference';old={key(r):r for r in rows(historical/'pilot')}
 frozenrows={key(r):r for r in rows(root/'pilot-frozen-s0')}
 for phase in sorted(p.name for p in root.glob('pilot-*') if p.is_dir() and p.name!='pilot-frozen-s0'):
  for r in rows(root/phase):
   if r['selector'] not in ('random','asts_jar','asts_jar_feedback') or r['status']!='completed':continue
   prior=frozenrows[key(r)]
   with ev(root/phase,r,phase) as x,ev(root/'pilot-frozen-s0',prior,'pilot-frozen-s0') as y:
    same={k:bool(np.array_equal(x[k],y[k],equal_nan=True)) for k in ('purchased','masks','costs','reference','scales')}
   assert all(same.values()),(phase,key(r),same)
   fixed_masks.append(dict(profile=phase,key=list(key(r)),arrays_equal=same))
 unmatched=[]
 for r in rows(root/'pilot-frozen-s0'):
  if r['selector'] not in ('random','jar_full'):continue
  if key(r) not in old:unmatched.append(key(r));continue
  prior=old[key(r)]
  with ev(root/'pilot-frozen-s0',r,'pilot-frozen-s0') as x,ev(historical/'pilot',prior,'pilot') as y:
   equal={k:bool(np.array_equal(x[k],y[k],equal_nan=True)) for k in ('predictions','purchased','masks','costs','reference','scales')}
  metrics={k:r[k]==prior[k] for k in ('fixed_nmae','rho','cost_total','mask_hash','prediction_hash','initial_prediction_hash')}
  assert all(equal.values()) and all(metrics.values()),(key(r),equal,metrics)
  controls.append(dict(key=list(key(r)),arrays_equal=equal,metrics_equal=metrics))
 atomic_json(out/'protocol_training_audit.json',dict(status='passed',training_pairs=training,manifests=prefix,fixed_mask_decoder_comparisons=fixed_masks,adaptation_is_train_only=True,thresholds_unchanged=True,base_panel=frozenmanifest['validation_panel']))
 atomic_json(out/'historical_control_comparison.json',dict(status='identical_on_common_panel',checked_trajectories=len(controls),checks=controls,unmatched_new_panel_keys=unmatched,new_seoul_panel_is_not_old_sample_reproduction=True))
 print(json.dumps(dict(status='passed',training_pairs=len(training),matched_control_trajectories=len(controls),unmatched=len(unmatched))))
if __name__=='__main__':main()
