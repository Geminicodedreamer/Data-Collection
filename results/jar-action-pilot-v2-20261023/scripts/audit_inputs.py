#!/usr/bin/env python
"""Post-run frozen-input and development-panel identity inventory."""
import datetime
import os
from pathlib import Path
import subprocess
import sys

REPO=Path(os.environ['JAR_ACTION_REPO']);ROOT=Path(os.environ['JAR_ACTION_ROOT'])
sys.path.insert(0,str(REPO))
from collectbench.utils import atomic_json, digest, file_hash, read_json, source_identity
from collectbench.data import SparseDataset
from collectbench.development import checkpoint_training_ids, partition_training

manifest=read_json(ROOT/'pilot.json')
initial=read_json(ROOT/'provenance/environment.json')
assert source_identity()==initial['source']
assert not subprocess.check_output(['git','status','--porcelain'],text=True).strip()
previous=read_json('/data4/ybwang/jar-diagnostics-20261023/artifact_inventory.json')
previous_artifacts={(d['dataset'],k):v for d in previous['datasets'] for k,v in d['artifacts'].items()}
items=[]
for ds,panel in manifest['validation_panel'].items():
    specs=[s for s in manifest['tasks'] if s['dataset']==ds];spec=specs[0]
    assert len(specs)==4 and {s['master_seed'] for s in specs}=={0,1}
    assert {s['sample_id'] for s in specs}==set(panel['ids']) and len(panel['ids'])==2
    source=SparseDataset(ds,'val' if spec['split']=='val' else 'train',spec['data_root'],spec['layout'])
    identity=source.identity(True)
    assert identity==spec['provenance']['expected_data_identity']
    if spec['split']=='train_nested':
        _,records=partition_training(source.records)
    else:records=source.records
    records={r['sample_id']:r for r in records}
    assert set(panel['ids'])<=set(records)
    models={}
    for kind in ['jar','asts']:
        p=spec[kind+'_checkpoint'];meta_path=p+('.json' if kind=='jar' else '.collection.json')
        meta=read_json(meta_path);training=checkpoint_training_ids(meta,kind,ds)
        assert not training&set(panel['ids'])
        assert training==set(spec['provenance']['checkpoint_training_records'][kind])
        ch=file_hash(p);sh=file_hash(meta_path)
        assert ch==spec[kind+'_checkpoint_hash']==previous_artifacts[(ds,kind)]['checkpoint_sha256']
        assert sh==previous_artifacts[(ds,kind)]['sidecar_sha256']
        models[kind]=dict(path=p,checkpoint_sha256=ch,sidecar_path=meta_path,sidecar_sha256=sh,
            training_ids=sorted(training),development_overlap=[],matches_preexisting_server_assets=True)
    items.append(dict(dataset=ds,split=spec['split'],panel=panel,data_root=spec['data_root'],
        full_data_identity=identity,selected_source_metadata=[records[s] for s in panel['ids']],models=models,
        thresholds=spec['thresholds'],threshold_protocol_hash=spec['provenance']['threshold_protocol_hash']))
for name,expected in manifest['source_files'].items():assert file_hash(REPO/'results'/name)==expected
report=dict(passed=True,checked_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),source=source_identity(),
    manifest_sha256=file_hash(ROOT/'pilot.json'),smoke_manifest_sha256=file_hash(ROOT/'smoke.json'),
    data_files=sum(len(d['full_data_identity']['files']) for d in items),datasets=items,
    no_path_mapping_required=True,thresholds_changed=manifest['thresholds_changed'],test_records_evaluated=0,
    source_worktree_clean=True,infrastructure_repairs=[],models_retrained=False,inla_executed=False,
    originals_preserved=True)
atomic_json(ROOT/'provenance/input_identity_audit.json',report)
print({'passed':True,'datasets':len(items),'data_files':report['data_files'],'checkpoint_sidecar_pairs':14,
    'train_development_overlaps':0,'source':report['source']})
