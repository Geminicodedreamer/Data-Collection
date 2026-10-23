"""Execute only unresolved registered fits; numerical failures are terminal cells."""
from pathlib import Path
import copy,json,subprocess,time
from collectbench.utils import file_hash,seed_for

NUMERICAL=("FloatingPointError:","Non-finite","non-finite","Cholesky","not positive definite",
           "ResourceExhaustedError","OutOfMemoryError","out of memory","declared task timeout")

def perform_grid(spec):
    catalog_path=Path(spec['catalog']); suite=json.loads(Path(spec['suite']).read_text())
    method=spec['method'];seed=spec['seed'];root=Path(spec['config_directory']);root.mkdir(parents=True,exist_ok=True)
    log_root=Path(spec['log_directory']);log_root.mkdir(parents=True,exist_ok=True)
    outcomes=[]
    def catalog():
        return json.loads(catalog_path.read_text()) if catalog_path.exists() else dict(entries=[],failures=[])
    def cell(cat,dataset,rate):
        train_seed=seed_for(seed,dataset,method,rate,'train')
        entries=[e for e in cat['entries'] if e['dataset']==dataset and e['kind']==method and e['master_seed']==seed and e['rate']==rate]
        failures=[f for f in cat.get('failures',[]) if f.get('request',{}).get('dataset')==dataset and f['request'].get('method')==method and f['request']['config'].get('rate')==rate and f['request']['config'].get('seed')==int(train_seed%(2**31))]
        if entries:
            if len(entries)!=1:raise ValueError('Duplicate fitted cell')
            e=entries[0]
            if file_hash(e['checkpoint'])!=e['checkpoint_hash']:raise ValueError('Completed checkpoint hash changed')
            if e['metadata']['training_source']['code_hash']!=spec['training_code_hash']:raise ValueError('Training source changed')
            return dict(dataset=dataset,rate=rate,status='succeeded',checkpoint=e['checkpoint'],checkpoint_hash=e['checkpoint_hash'],original_training_source=e['metadata']['training_source'])
        if failures:
            if not all(any(token in f['error'] for token in NUMERICAL) for f in failures):
                raise RuntimeError('Unclassified fit failure requires repair: '+failures[-1]['error'])
            return dict(dataset=dataset,rate=rate,status='failed',errors=[f['error'] for f in failures],catalog=str(catalog_path),retry_permitted=False)
        return None
    def save():
        finished=len(outcomes)==len(spec['datasets'])*len(spec['rates'])
        state=('completed_with_failures' if any(o['status']=='failed' for o in outcomes) else 'succeeded') if finished else 'running'
        value=dict(method=method,seed=seed,training_code_hash=spec['training_code_hash'],outcomes=outcomes,updated=time.time(),
                   terminal_state=state,numerical_retries=0,all_registered_cells=finished)
        p=Path(spec['summary']);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value,indent=2))
    for dataset in spec['datasets']:
        for rate in spec['rates']:
            prior=cell(catalog(),dataset,rate)
            if prior:
                outcomes.append(prior);save();print('FIT_RETAINED',dataset,rate,prior['status'],flush=True);continue
            cfg=copy.deepcopy(suite);cfg.update(datasets=[dataset],master_seeds=[seed],native_training_rates=[rate])
            path=root/('%s_%s.json'%(dataset,rate));path.write_text(json.dumps(cfg,indent=2))
            log=log_root/('%s_%s.log'%(dataset,rate));begin=time.time()
            command=[spec['python'],'-u','-m','collectbench','train','--suite',str(path)]
            print('FIT_FORMAL',dataset,rate,'LOG',str(log),flush=True)
            with log.open('a',buffering=1) as stream:
                stream.write('\nFORMAL_FIT_START '+json.dumps(dict(time=begin,argv=command,cwd=spec['training_code']))+'\n')
                result=subprocess.run(command,cwd=spec['training_code'],stdout=stream,stderr=subprocess.STDOUT)
                stream.write('FORMAL_FIT_END '+json.dumps(dict(time=time.time(),return_code=result.returncode))+'\n')
            outcome=cell(catalog(),dataset,rate)
            if outcome is None:raise RuntimeError('Fit exited without a catalog outcome; inspect '+str(log))
            if outcome['status']=='succeeded' and result.returncode:raise RuntimeError('Nonzero command after fitted artifact; inspect '+str(log))
            outcome.update(log=str(log),observed_elapsed_seconds=time.time()-begin)
            outcomes.append(outcome);save();print('FIT_TERMINAL',dataset,rate,outcome['status'],flush=True)
    return 78 if any(o['status']=='failed' for o in outcomes) else 0