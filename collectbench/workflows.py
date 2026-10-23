from __future__ import annotations
from copy import deepcopy
from collections import defaultdict
from pathlib import Path
import itertools
import sys
import time
import numpy as np
from .config import load_suite, variants, protocol_hash, frozen_protocol, merge
from .data import DATASETS, SparseDataset, default_data_root, build_task, preflight_dataset
from .utils import ROOT, atomic_json, read_json, file_hash, digest, source_identity, seed_for, environment
from .execution import WorkerClient, record_external_failure, record_training_failure
from .oracle import ObservationOracle
from .quality import evaluate, deliver
from .artifacts import validate_run

NATIVE = ("pga_dps", "physense", "dspo", "sgp_aipp", "asts")

def resolved_path(value):
    p = Path(value)
    return p.resolve() if p.is_absolute() else (ROOT/p).resolve()

def output_root(suite):
    p = resolved_path(suite.get("output", "artifacts/collection"))
    p.mkdir(parents=True, exist_ok=True)
    return p

def data_root_for(suite, override=None):
    return resolved_path(override or suite.get("data_root", "data/sparse_data"))

def preflight(suite, data_root=None, full_hashes=True):
    root = data_root_for(suite, data_root)
    out = output_root(suite)
    datasets = [preflight_dataset(SparseDataset(d, None, root, suite.get("data_layout", "current")), full_hashes)
                for d in suite.get("datasets", DATASETS)]
    result = dict(schema="collectbench-data-manifest-v1", **source_identity(),
                  planned_source_commit=suite.get("source_commit"), protocol=suite["protocol"],
                  data_root=str(root), data_layout=suite.get("data_layout", "current"), datasets=datasets,
                  validation_scope="data_contract_only; no training or inference executed")
    if suite.get("require_source_commit") and result["source_commit"] != suite["source_commit"]:
        raise ValueError("Local source commit differs from the required source snapshot")
    atomic_json(out/"data_manifest.json", result)
    return out/"data_manifest.json"

def _client(suite, method, out, pool):
    python = suite.get("environment_paths", {}).get(method, sys.executable)
    key = str(Path(python).absolute())
    if key not in pool:
        logs = out/"logs"; logs.mkdir(exist_ok=True)
        client = WorkerClient(python, logs/(digest(key)[:12]+".log"),device=suite.get("device","cpu"))
        pool[key] = client
        atomic_json(out/"environments"/(client.ready["environment_id"]+".json"), client.ready["environment"])
    return pool[key]

def train(suite, data_root=None):
    out = output_root(suite); root = data_root_for(suite, data_root)
    catalog_path = out/"model_catalog.json"
    catalog = read_json(catalog_path) if catalog_path.exists() else dict(schema="collectbench-model-catalog-v1", entries=[], failures=[])
    pool = {}
    training_source_version=source_identity()
    try:
        for dataset in suite["datasets"]:
            training_data_hash=SparseDataset(dataset,None,root,suite.get("data_layout","current")).identity(True)["data_hash"]
            for master in suite.get("master_seeds", [0]):
                for kind in suite.get("reconstructors", ["lowrank", "probabilistic"]):
                    grid = suite.get("training_grid", [suite.get("training", {})])
                    for parameters in grid:
                        parameters = dict(parameters, kind=kind)
                        from methods.joint_acquisition import MODEL_KINDS
                        if kind in MODEL_KINDS:
                            parameters.update(loss=suite.get("loss", "nmae"), tolerance=suite.get("tolerance", 1.))
                            parameters.setdefault("training_groups", suite.get("groups", {}))
                            parameters.setdefault("device", suite.get("device", "cpu"))
                        deterministic=kind not in MODEL_KINDS and parameters.get("history_fraction",1.)==1. and parameters.get("max_history_records") is None
                        train_seed=seed_for(0 if deterministic else master,dataset,kind,"train")
                        config_hash = digest(parameters)
                        key = (dataset, kind, train_seed, config_hash)
                        existing = [e for e in catalog["entries"] if (e["dataset"],e["kind"],e["train_seed"],e["training_config_hash"])==key]
                        if existing:
                            if existing[0]["metadata"].get("data_hash")!=training_data_hash:
                                raise ValueError("Training data changed: use a new catalog/output directory")
                            if existing[0]["metadata"].get("training_source",{}).get("code_hash")!=training_source_version["code_hash"]:
                                raise ValueError("Historical training code changed; use a new model catalog")
                            if file_hash(existing[0]["checkpoint"]) != existing[0]["checkpoint_hash"]:
                                raise ValueError("Existing model catalog hash conflict")
                            if not any(e["master_seed"]==master for e in existing):
                                catalog["entries"].append(dict(existing[0],master_seed=master,shared_checkpoint=True))
                                atomic_json(catalog_path,catalog)
                            continue
                        path = out/"models"/dataset/kind/f"{train_seed}_{config_hash[:12]}.npz"
                        worker = _client(suite, "shared", out, pool)
                        request = dict(command="train", dataset=dataset, data_root=str(root),
                                       layout=suite.get("data_layout", "current"), data_hash=training_data_hash, training_source=training_source_version,deterministic_training=deterministic, model_config=parameters,
                                       train_seed=train_seed, output=str(path))
                        print(f"TRAIN dataset={dataset} kind={kind} seed={master} config={config_hash[:12]}",flush=True)
                        try:
                            result = worker.call(request, suite.get("execution", {}).get("training_seconds", 86400.))
                            catalog["entries"].append(dict(dataset=dataset, kind=kind, master_seed=master,
                                  train_seed=train_seed, training_config_hash=config_hash, checkpoint=str(path),
                                  checkpoint_hash=file_hash(path), environment_id=worker.ready["environment_id"],
                                  metadata=result["metadata"]))
                        except Exception as exc:
                            catalog["failures"].append(dict(request=request, error=str(exc)))
                            raise
                        finally: atomic_json(catalog_path, catalog)
                for method in [m for m in suite.get("methods", []) if m in NATIVE]:
                    for rate in [r for r in suite.get("native_training_rates", [.1,.2,.4,.6,.8]) if 0.<r<1.]:
                        train_seed = seed_for(master, dataset, method, rate, "train")
                        parameters = dict(suite.get("native_training", {}).get(method, {}), seed=int(train_seed%(2**31)), rate=rate)
                        hash_value = digest(parameters)
                        existing = [e for e in catalog["entries"] if e["dataset"]==dataset and e["kind"]==method and e["train_seed"]==train_seed and e.get("rate")==rate]
                        if existing:
                            if existing[0]["metadata"].get("data_hash")!=training_data_hash or existing[0]["metadata"].get("training_source",{}).get("code_hash")!=training_source_version["code_hash"]: raise ValueError("Native training data/code changed")
                            continue
                        path = out/"models"/dataset/method/f"{train_seed}_{hash_value[:12]}.checkpoint"
                        worker = _client(suite, method, out, pool)
                        request = dict(command="train_native", method=method, dataset=dataset, data_root=str(root),layout=suite.get("data_layout","current"),
                                       config=parameters, data_hash=training_data_hash, training_source=training_source_version, output=str(path), limit=suite.get("native_training_limit"),
                                       tile_shape=suite.get("native_tile_shapes", {}).get(dataset), max_fields=suite.get("native_max_fields"), device=suite.get("device", "cpu"))
                        print(f"TRAIN_NATIVE dataset={dataset} method={method} seed={master} rate={rate}",flush=True)
                        try:
                            result = worker.call(request, suite.get("execution", {}).get("training_seconds", 86400.))
                            catalog["entries"].append(dict(dataset=dataset, kind=method, master_seed=master, rate=rate,
                                  train_seed=train_seed, training_config_hash=hash_value, checkpoint=str(path),
                                  checkpoint_hash=file_hash(path), environment_id=worker.ready["environment_id"], metadata=result))
                        except Exception as exc:
                            catalog["failures"].append(dict(request=request,error=str(exc))); raise
                        finally: atomic_json(catalog_path, catalog)
    finally:
        for worker in pool.values(): worker.close()
    return catalog_path

def reference_reconstruction(task, state, kind="interpolation",prior=None):
    prediction = task.means.copy() if prior is None else np.array(prior,float,copy=True)
    observed=state.mask
    if kind=="mean" or not observed.any(): return deliver(prediction,state,task)
    if len(task.shape)==3:
        from scipy.spatial import cKDTree
        bought = np.flatnonzero(state.purchased)
        if len(bought):
            nearest_bought=bought[cKDTree(task.coordinates[bought]).query(task.coordinates)[1]]
            for col in np.unique(task.columns):
                ids=np.flatnonzero(task.columns==col)
                known=ids[observed[ids]]
                by_unit=np.full(task.n_units,np.nan)
                by_unit[task.unit_of_entry[known]]=state.values[known]
                prediction[ids]=by_unit[nearest_bought[task.unit_of_entry[ids]]]
    else:
        row = np.unravel_index(task.target_ids, task.shape)[0]
        for col in np.unique(task.columns):
            ids = np.flatnonzero(task.columns==col); known = ids[observed[ids]]
            if len(known): prediction[ids] = np.interp(row[ids],row[known],state.values[known])
    return deliver(prediction,state,task)

def tune(suite, freeze_output, data_root=None):
    # Only validation records are evaluated here. Official test arrays are not read.
    from methods.models import load_model
    root, out = data_root_for(suite,data_root), output_root(suite)
    catalog = read_json(out/"model_catalog.json")
    log, thresholds, selected = [], {}, []
    selection_sources={}
    tuning_seed = int(suite.get("tuning_seed", 20261020))
    for dataset in suite["datasets"]:
        from .development import selection_source
        source,selection_split=selection_source(dataset,root,suite.get("data_layout","current"))
        selection_sources[dataset]=dict(split=selection_split,ids=[r["sample_id"] for r in source.records])
        records = sorted(source.records,key=lambda r:digest([tuning_seed,r["sample_id"]]))
        limit = suite.get("tuning_records")
        if limit is not None: records = records[:int(limit)]
        if not records: raise ValueError("No configuration-selection records")
        reference_errors = {level:defaultdict(list) for level in ("loose","medium","strict")}
        validation_states = []
        for record in records:
            for level, fraction in zip(("loose","medium","strict"),(.2,.4,.6)):
                cfg = merge(suite,dict(mode="fixed_budget",strict=False,budget_fraction=fraction,initial_fraction=0.))
                task, reference, _ = build_task(source,record["sample_id"],1.,cfg,tuning_seed)
                oracle = ObservationOracle(task,reference)
                order = np.random.default_rng(seed_for(tuning_seed,task.task_id,"reference")).permutation(task.n_units)
                chosen=[]; remaining=oracle.remaining_budget
                for u in order:
                    if task.unit_costs[u] <= remaining+1e-9:
                        chosen.append(int(u)); remaining-=task.unit_costs[u]
                if chosen: oracle.acquire(np.asarray(chosen,dtype=int),"acquisition")
                state = oracle.state()
                p = reference_reconstruction(task,state,suite.get("threshold_reference","interpolation"))
                metric = evaluate(p,reference,task,state)
                for name,value in metric["group_losses"].items(): reference_errors[level][name].append(value)
                log.append(dict(phase="threshold_reference",dataset=dataset,sample_id=record["sample_id"],level=level,
                                split=selection_split,cost=state.cost_total,metrics=metric))
                if level=="medium": validation_states.append((task,reference,state))
        thresholds[dataset] = {level:{name:max(float(np.median(values)),float(suite.get("minimum_threshold",1e-6)))
                          for name,values in groups.items()} for level,groups in reference_errors.items()}
        for level in thresholds[dataset]: thresholds[dataset][level]["default"] = thresholds[dataset][level]["global"]
        for kind in suite.get("reconstructors",["lowrank","probabilistic"]):
            all_candidates = [e for e in catalog["entries"] if e["dataset"]==dataset and e["kind"]==kind]
            candidates=list({e["checkpoint_hash"]:e for e in all_candidates}.values())
            scores = defaultdict(list)
            for e in candidates:
                model = load_model(e["checkpoint"], device=suite.get("device", "cpu"))
                for task,reference,state in validation_states:
                    rng = np.random.default_rng(seed_for(tuning_seed,task.task_id,"configuration_selection"))
                    prediction,_ = model.predict_and_sample(task,state,2,rng,kind)
                    score = evaluate(prediction,reference,task,state)["fixed_nmae"]
                    scores[e["training_config_hash"]].append(score)
                log.append(dict(phase="model_selection",dataset=dataset,kind=kind,checkpoint_hash=e["checkpoint_hash"],
                          training_config_hash=e["training_config_hash"],split=selection_split,score=float(np.mean(scores[e["training_config_hash"]]))))
            if not scores: raise ValueError(f"No trained candidates for {dataset}/{kind}")
            chosen = min(scores,key=lambda k:(np.mean(scores[k]),k))
            selected.extend(e for e in all_candidates if e["training_config_hash"]==chosen)
    selected.extend(e for e in catalog["entries"] if e["kind"] in NATIVE)
    atomic_json(out/"tuning_log.json",dict(schema="collectbench-tuning-log-v1",selection_split="train_nested" if any(x["split"]=="train_nested" for x in selection_sources.values()) else "val",trials=log))
    manifest = dict(schema="collectbench-frozen-protocol-v1",selection_split="train_nested" if any(x["split"]=="train_nested" for x in selection_sources.values()) else "val",protocol=suite["protocol"],
                    selection_sources=selection_sources,
                    source=source_identity(), thresholds=thresholds,models=selected,training_failures=catalog.get("failures",[]),master_seeds=suite.get("master_seeds",[0]),
                    data_identities={d:SparseDataset(d,None,root,suite.get("data_layout","current")).identity(True) for d in suite["datasets"]},
                    policy=suite.get("policy",{}),candidates=suite.get("candidates",{}),verifier=suite.get("verifier",{}),
                    queries=suite.get("queries",{}),quality_groups=suite.get("groups",{}),
                    loss=suite.get("loss","nmae"),tolerance=suite.get("tolerance",1.),model_candidates=catalog["entries"],
                    declared_native_stage_rule=suite.get("native_stages",[.2,.4,.6]),
                    tuning_config_hash=protocol_hash(suite),tuning_log_hash=file_hash(out/"tuning_log.json"))
    manifest["protocol_hash"] = digest(manifest)
    atomic_json(resolved_path(freeze_output),manifest)
    atomic_json(out/"contracts/quality_thresholds_frozen.json",dict(thresholds=thresholds,protocol_hash=manifest["protocol_hash"]))
    return resolved_path(freeze_output)

def _base_identity(master, dataset, sample_id, method, config, source, env_id, checkpoint_hash, training_seconds=0., train_seed=None):
    config_hash = protocol_hash(config)
    seed_context = (dataset,sample_id)
    identity = dict(source, master_seed=master,config_hash=config_hash,environment_id=env_id,
             train_seed=train_seed,policy_seed=seed_for(master,*seed_context,"policy"),audit_seed=seed_for(master,*seed_context,"audit"),
             candidate_seed=seed_for(master,*seed_context,"candidate"),checkpoint_hash=checkpoint_hash,
             candidate_generator=config.get("reconstructor","finite"),candidate_count=config.get("candidates",{}).get("count"),
             offline_training_seconds=training_seconds)
    identity["run_id"] = digest([dataset,sample_id,method,master,config_hash,source,env_id,checkpoint_hash])
    return identity

def run(suite, protocol_path=None, data_root=None, resume=False):
    from .synthetic import make_instance
    root,out=data_root_for(suite,data_root),output_root(suite)
    pool,registered={},[]
    source=source_identity()
    if suite["mode"]=="audit_calibration":
        from .calibration import run_calibration
        return run_calibration(suite,out,source)
    protocol=frozen_protocol(resolved_path(protocol_path)) if protocol_path else None
    if suite["mode"] not in ("exact","audit_calibration") and protocol is None:
        raise ValueError("Real-data runs require --protocol from an actual train/validation tune step")
    if protocol and source["code_hash"]!=protocol["source"]["code_hash"]:
        raise ValueError("Code changed after protocol freeze; create a new frozen protocol before final evaluation")
    if protocol and (suite.get("loss","nmae")!=protocol["loss"] or suite.get("tolerance",1.)!=protocol["tolerance"]):
        raise ValueError("Loss contract differs from the validation-frozen protocol")
    try:
        plan=[]
        data_identity_cache={}; source_cache={}
        for variant in variants(suite):
            if variant["mode"]=="exact":
                for instance in range(int(variant.get("synthetic",{}).get("instance_start",0)), int(variant.get("synthetic",{}).get("instance_start",0))+int(variant.get("synthetic",{}).get("instances",100))):
                    for master in variant.get("master_seeds",[0]):
                        instance_seed=seed_for(master,variant.get("variant_id","base"),instance,"instance")
                        syn=dict(variant.get("synthetic",{})); syn.pop("instance_start",None); syn["budget_fraction"]=variant.get("budget_fraction",1.)
                        task,_,tables,prior,_=make_instance(syn,instance_seed)
                        instance_id=digest([syn,instance_seed])
                        hypotheses=range(len(tables)) if variant.get("evaluate_all_hypotheses",False) else [None]
                        for h in hypotheses:
                            current_syn=dict(syn)
                            if h is not None: current_syn["forced_candidate"]=h
                            current_task,_,_,_,_=make_instance(current_syn,instance_seed)
                            data_identity=dict(source,data_hash=digest([current_syn,instance_seed]))
                            for method in variant["methods"]:
                                worker=_client(suite,"shared",out,pool)
                                config=dict(variant,resume=resume,mode="fixed_quality",measurement_kind="synthetic-instance-measured",initial_fraction=0.)
                                config["verifier"]=dict(variant.get("verifier",{}),enabled=False)
                                identity=_base_identity(master,"synthetic",current_task.task_id,method,config,data_identity,worker.ready["environment_id"],None)
                                identity.update(finite_instance_id=instance_id,all_hypotheses_evaluated=variant.get("evaluate_all_hypotheses",False),true_candidate=h,candidate_probability=float(prior[h]) if h is not None else 1.,
                                                policy_seed=seed_for(master,instance_id,"policy"),audit_seed=seed_for(master,instance_id,"audit"))
                                spec=dict(method=method,config=config,identity=identity,synthetic=current_syn,instance_seed=instance_seed,
                                          directory=str(out/"runs"/identity["run_id"]),dataset="synthetic",sample_id=current_task.task_id)
                                plan.append((spec,worker))
                continue
            if variant["mode"]=="audit_calibration":
                from .calibration import run_calibration
                run_calibration(variant,out,source)
                continue
            for dataset in variant["datasets"]:
                cache_key=(dataset,variant.get("split","test"),variant.get("data_layout","current"))
                if cache_key not in source_cache: source_cache[cache_key]=SparseDataset(dataset,cache_key[1],root,cache_key[2])
                src=source_cache[cache_key]
                if dataset not in data_identity_cache: data_identity_cache[dataset]=src.identity(True)
                data_id=data_identity_cache[dataset]
                if data_id["data_hash"]!=protocol["data_identities"][dataset]["data_hash"]:
                    raise ValueError("Dataset changed after train/validation protocol freeze")
                records=src.records
                if variant.get("record_limit") is not None:
                    records=sorted(records,key=lambda r:digest([variant.get("sample_selection_seed",0),r["sample_id"]]))[:int(variant["record_limit"])]
                if variant.get("sample_manifest"):
                    allowed=set(read_json(resolved_path(variant["sample_manifest"]))[dataset])
                    records=[r for r in records if r["sample_id"] in allowed]
                    if len(records)!=len(allowed): raise ValueError("Registered sample IDs are missing")
                for master,record,method in itertools.product(variant.get("master_seeds",[0]),records,variant["methods"]):
                    kinds=["native"] if method in NATIVE else variant.get("reconstructors",["probabilistic"])
                    for kind in kinds:
                        levels=variant.get("quality_levels",["medium"]) if variant["mode"]=="fixed_quality" else ["medium"]
                        budgets=variant.get("budget_fractions",[variant.get("budget_fraction",.6)]) if variant["mode"]=="fixed_budget" else [variant.get("budget_fraction",.6)]
                        for level,budget in itertools.product(levels,budgets):
                            cfg=merge(variant,dict(policy=protocol["policy"],candidates=protocol["candidates"],verifier=protocol["verifier"],groups=protocol["quality_groups"]))
                            # Explicit experiment interventions are applied after the frozen defaults.
                            if variant.get("scan"):
                                from .config import set_dotted
                                set_dotted(cfg,variant["scan"]["parameter"],variant["scan"]["value"])
                            if variant.get("joint_intervention"):
                                cfg=merge(cfg,variant["joint_intervention"])
                            cfg.update(resume=resume,quality_level=level,budget_fraction=budget,reconstructor=kind,
                                       frozen_protocol_hash=protocol["protocol_hash"],measurement_kind="measured")
                            # Native Q outputs use the frozen shared probabilistic stopper.
                            # "native" labels the decoder, not a historical candidate model.
                            cfg["candidates"]["reconstructor"]=("probabilistic" if method in NATIVE and variant["mode"]=="fixed_quality" else kind)
                            if method=="global_only": cfg["groups"]=dict(columns=False,time_segments=0)
                            training_failure=[]
                            if method in NATIVE:
                                stages=[budget] if variant["mode"]=="fixed_budget" else protocol["declared_native_stage_rule"]
                                cfg["native_stages"]=stages
                                models=[e for e in protocol["models"] if e["dataset"]==dataset and e["kind"]==method and e["master_seed"]==master and e.get("rate") in stages]
                                if variant["mode"]=="fixed_budget" and budget in (0.,1.):
                                    fallback=[e for e in protocol["models"] if e["dataset"]==dataset and e["kind"]==method and e["master_seed"]==master]
                                    if not fallback: raise ValueError("Native endpoint requires a frozen decoder checkpoint")
                                    models=[min(fallback,key=lambda e:abs(e["rate"]-.2))]
                                elif len(models)!=len(stages):
                                    missing=set(stages)-{e["rate"] for e in models}
                                    for rate in sorted(missing):
                                        failures=[f for f in protocol.get("training_failures",[])
                                            if f.get("request",{}).get("method")==method
                                            and f["request"]["dataset"]==dataset
                                            and f["request"]["config"].get("rate")==rate
                                            and f["request"]["config"].get("seed")==int(seed_for(master,dataset,method,rate,"train")%(2**31))]
                                        if not failures:
                                            raise ValueError(f"Missing frozen native checkpoint without registered training failure: {dataset}/{method}/{rate}")
                                        training_failure.append(dict(dataset=dataset,method=method,rate=rate,
                                            errors=[f["error"] for f in failures],evidence_hash=digest(failures)))
                                    cfg["measurement_kind"]="not-executed-training-failure"
                                checkpoint=None; native_checkpoints={str(e["rate"]):e["checkpoint"] for e in models}
                                stopper=[e for e in protocol["models"] if e["dataset"]==dataset and e["kind"]=="probabilistic" and e["master_seed"]==master] if variant["mode"]=="fixed_quality" else []
                                if variant["mode"]=="fixed_quality" and len(stopper)!=1:
                                    raise ValueError("Native fixed-quality evaluation requires a frozen probabilistic stopper model")
                                stopper_checkpoint=stopper[0]["checkpoint"] if stopper else None
                            else:
                                model_pool=protocol["model_candidates"] if "model_history_fraction" in cfg else protocol["models"]
                                models=[e for e in model_pool if e["dataset"]==dataset and e["kind"]==kind and e["master_seed"]==master]
                                if "model_history_fraction" in cfg:
                                    models=[e for e in models if e["metadata"]["training_config"]["history_fraction"]==cfg["model_history_fraction"]]
                                if len(models)!=1: raise ValueError(f"Missing selected historical model for {dataset}/{kind}/seed {master}")
                                checkpoint=models[0]["checkpoint"]; native_checkpoints=None; stopper_checkpoint=None; stopper=[]
                            worker=None if training_failure else _client(suite,method if method in NATIVE else "shared",out,pool)
                            environment_id=("unstarted:"+digest(suite.get("environment_paths",{}).get(method,"unknown"))) if training_failure else worker.ready["environment_id"]
                            identity=_base_identity(master,dataset,record["sample_id"],method,cfg,
                                     dict(source,data_hash=data_id["data_hash"]),environment_id,
                                     digest([e["checkpoint_hash"] for e in models+stopper]),
                                     sum(e["metadata"]["training_seconds"] for e in models+stopper),models[0]["train_seed"] if models else None)
                            identity["model_references"]=[dict(checkpoint_hash=e["checkpoint_hash"],dataset=e["dataset"],kind=e["kind"],
                                training_seconds=e["metadata"]["training_seconds"],environment_id=e["environment_id"],
                                train_seed=e["train_seed"],deterministic_training=e["metadata"].get("deterministic_training",False)) for e in models+stopper]
                            if method in NATIVE:
                                identity["candidate_generator"]="probabilistic_shared_stopper" if stopper_checkpoint else "native_decoder"
                                if not stopper_checkpoint: identity["candidate_count"]=None
                            spec=dict(dataset=dataset,sample_id=record["sample_id"],split=variant.get("split","test"),method=method,
                                      config=cfg,identity=identity,checkpoint=checkpoint,native_checkpoints=native_checkpoints,stopper_checkpoint=stopper_checkpoint,
                                      thresholds=({"default":protocol["thresholds"][dataset][level]["global"]} if cfg["groups"]!=protocol["quality_groups"] else protocol["thresholds"][dataset][level]),queries=protocol.get("queries",{}).get(dataset,[]),
                                      directory=str(out/"runs"/identity["run_id"]),data_root=str(root),layout=variant.get("data_layout","current"),device=variant.get("device","cpu"))
                            if training_failure: spec["training_failure"]=training_failure
                            plan.append((spec,worker))
        plan.sort(key=lambda item:(item[0]["identity"]["environment_id"],item[0]["identity"]["checkpoint_hash"] or "",item[0]["method"],item[0]["sample_id"]))
        for spec,_ in plan:
            registered.append(dict(run_id=spec["identity"]["run_id"],directory=str(Path(spec["directory"]).relative_to(out)),
                                   dataset=spec["dataset"],method=spec["method"],task_id=spec["sample_id"],config_hash=spec["identity"]["config_hash"]))
        if len({x["run_id"] for x in registered})!=len(registered): raise ValueError("Suite expands to duplicate run IDs")
        manifest=dict(schema="collectbench-run-manifest-v1",suite_hash=protocol_hash(suite),source=source,tasks=registered,
                      protocol_hash=None if protocol is None else protocol["protocol_hash"],expected_tasks=len(registered))
        manifest_path=out/(suite.get("manifest_name","main_run_manifest.json"))
        if manifest_path.exists() and resume and read_json(manifest_path)!=manifest:
            raise ValueError("Resume manifest changed; preserve the old run and use a new output directory")
        atomic_json(manifest_path,manifest)
        for spec,worker in plan:
            directory=Path(spec["directory"])
            if (directory/"run.json").exists():
                if not resume: raise FileExistsError(f"Run already exists: {directory}")
                validate_run(directory,dict(run_id=spec["identity"]["run_id"])); continue
            if spec.get("training_failure"):
                record_training_failure(spec)
                print("TRAINING_UNAVAILABLE",spec["dataset"],spec["method"],spec["identity"]["run_id"],flush=True)
                continue
            call_begin=time.perf_counter()
            try:
                worker.call(dict(command="run",spec=spec),spec["config"].get("execution",{}).get("task_seconds",3600.)+10.)
            except Exception as exc:
                record_external_failure(spec,exc,"timeout" if isinstance(exc,TimeoutError) else "invalid_run",time.perf_counter()-call_begin)
                # Infrastructure failures are retained. No automatic algorithm retries.
                if worker.process.poll() is not None:
                    for key,value in list(pool.items()):
                        if value is worker: del pool[key]
                    replacement=_client(suite,spec["method"] if spec["method"] in NATIVE else "shared",out,pool)
                    for index,(pending,assigned) in enumerate(plan):
                        if assigned is worker: plan[index]=(pending,replacement)
        return manifest_path
    finally:
        for worker in pool.values(): worker.close()
