"""Real tiny neural checkpoint, archive relocation, and both public CLIs."""
import copy
import shutil
import numpy as np
import pytest
from test_joint_acquisition import trained
from test_asts_jar_synergy import panel_with_asts
from collectbench.selection_value_diagnostics import run_task
from collectbench.utils import atomic_json,read_json,digest


def test_restored_artifacts_external_and_selection_clis(trained,tmp_path):
    from server.review_external_decoders import main as external
    from server.review_selection import main as selection
    manifest=panel_with_asts(trained,tmp_path)
    spec=manifest['tasks'][0]
    metadata=read_json(spec['jar_checkpoint']+'.json')
    spec['jar_metadata_hash']=digest({k:v for k,v in metadata.items() if k!='checkpoint_hash'})
    study=tmp_path/'restored'
    models=study/'inputs/models';models.mkdir(parents=True)
    shutil.copy2(spec['jar_checkpoint'],models/'model.npz')
    shutil.copy2(spec['jar_checkpoint']+'.json',models/'model.npz.json')
    shutil.copy2(spec['asts_checkpoint'],models/'layout.checkpoint')
    shutil.copy2(spec['asts_checkpoint']+'.collection.json',models/'layout.checkpoint.collection.json')
    # Raw data live elsewhere: the CLI must resolve this explicit root.
    profile=study/'pilot-random_control-s0'
    atomic_json(profile/'manifest.json',manifest)
    result=run_task(spec,profile,settings=dict(arms=['random','asts_jar'],budget_fractions=[.4]),device='cpu')
    assert result['status']=='completed',result
    args=['--study-root',str(study),'--data-root',spec['data_root'],'--device','cpu','--profile','smoke']
    out=tmp_path/'external'
    assert external(args+['--output',str(out),'--methods','mean','knn','weighted_knn','mice','softimpute'])==0
    assert external(args+['--output',str(out),'--methods','mean','knn','weighted_knn','mice','softimpute','--resume'])==0
    assert external(args+['--output',str(out),'--verify-only'])==0
    deep=tmp_path/'deep'
    assert external(args+['--output',str(deep),'--methods','gain','brits'])==0
    assert external(args+['--output',str(deep),'--methods','gain','brits','--resume'])==0
    out2=tmp_path/'selection'
    assert selection(args+['--output',str(out2)])==0
    assert selection(args+['--output',str(out2),'--resume'])==0
    assert selection(['--output',str(out2),'--verify-only'])==0
    replay_file=next((out2/'s0').glob('*/*/replay/layout-0.2/result.json'))
    replay_file.rename(replay_file.with_suffix('.missing'))
    with pytest.raises(ValueError,match='Missing or unexpected'):
        selection(['--output',str(out2),'--verify-only'])
