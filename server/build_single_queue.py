"""Single-seed formal queue: paired main comparisons, bounded mechanisms, preserved model provenance."""
from __future__ import annotations
import copy,json,collections,csv,sqlite3,sys,time,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from collectbench.config import load_suite,variants
from collectbench.data import DATASETS,SparseDataset
from collectbench.utils import digest,source_identity,file_hash
from single_queue import BASE,CODE,DB,write_json

OLD=Path("/data4/ltfeng/collection-20261021")
PY="/data4/ltfeng/qmix/venv/bin/python"
SGP="/data4/ltfeng/qmix/sgp-env/bin/python"
ENV=dict(shared=PY,pga_dps=PY,physense=PY,dspo=PY,sgp_aipp=SGP,asts=PY)
CORE=["beijing_air","har","bsds500"]
IMPORTANT=["electricity","mhealth","daily_sports","movement_rss"]
BASIC=[d for d in DATASETS if d not in CORE+IMPORTANT]
SECONDARY=IMPORTANT+BASIC
NATIVE=["pga_dps","physense","dspo","sgp_aipp","asts"]
SHARED=["random","cheap","stratified","variance","disagreement","expected_error","myopic_quality","quality_acquisition"]
SEEDS=[0];BUDGETS=[.2,.4]
COMPACT=Path("/data4/ltfeng/collection-compact-20261021")
REUSE_NATIVE=["pga_dps","physense"]
JOBS=[];MANIFESTS=collections.defaultdict(list);EVIDENCE=[]
CFG=BASE/"queue/configs";CFG.mkdir(parents=True,exist_ok=True)
base=load_suite(CODE/"experiments/collection/configs/base.yaml")
base.update(data_root=str(OLD/"datasets"),data_layout="current",environment_paths=ENV,
            master_seeds=SEEDS,native_training_rates=BUDGETS,native_stages=BUDGETS,
            device="cpu",budget_fraction=.6,tuning_records=8,
            quality_levels=["medium"],reconstructors=["probabilistic"])
base["candidates"].update(count=16,max_regenerations=1)
base["policy"].update(lookahead_depth=1,action_limit=4,planner_seconds=1.,batch_size=4,batch_fraction=.1)
base["execution"].update(task_seconds=180,training_seconds=3600,memory_mb=16384)
base["verifier"].update(max_draws=512)

def panel(records,number,salt):
    groups=collections.defaultdict(list)
    for r in records:
        group=str(r.get("subject_id",r.get("environment_id",r.get("image_id",
                  str(r.get("time_start",r["sample_id"]))[:10]))))
        groups[group].append(r["sample_id"])
    queues=[]
    for g in sorted(groups,key=lambda g:digest([salt,g])):
        queues.append(sorted(groups[g],key=lambda s:digest([salt,s])))
    selected=[]
    while queues and len(selected)<min(number,len(records)):
        remaining=[]
        for q in queues:
            if len(selected)>=number:break
            selected.append(q[0])
            if len(q)>1:remaining.append(q[1:])
        queues=remaining
    return selected

panels={}
for name,ds,split,caps in [
    ("formal_core",CORE,"test",dict(beijing_air=12,har=18,bsds500=6)),
    ("formal_extensions",CORE,"test",dict.fromkeys(CORE,2)),
    ("supplementary_important",IMPORTANT,"val",dict.fromkeys(IMPORTANT,8)),
    ("supplementary_basic",BASIC,"val",dict.fromkeys(BASIC,4)),
    ("native_training",CORE,"train",dict.fromkeys(CORE,24))]:
    data={d:panel(SparseDataset(d,split,OLD/"datasets").records,caps[d],"compact-registration-v1-"+name) for d in ds}
    path=BASE/"queue/panels"/(name+".json");write_json(path,data)
    panels[name]=(str(path),data)

native_settings={
 "pga_dps":dict(epochs=8),
 "physense":dict(pretrain_epochs=20,placement_epochs=20,flow_steps=10),
 "dspo":dict(placement_iterations=12,inner_epochs=15),
 "sgp_aipp":dict(gp_fit_steps=200,stream_steps=50,design_steps=50,inducing_points=16),
 "asts":dict(alpha_grid=[2],range_grid=[.2],minimum_distance_grid=[0],
             boundary_distance_grid=[0],restarts=1,fit_max_fields=12,
             mesh_resolution=12,inla_threads=2,inla_timeout=90,
             rscript="/data4/ltfeng/qmix/r-env/bin/Rscript")}
for m in NATIVE:
    native_settings[m].update(training_record_ids=panels["native_training"][1],tiles_per_record=2)

# Preserve original training provenance when reusing historical models.
# The fitted HistoricalModel implementation and source data are unchanged.
old_fit=OLD/"transfer/unused"
reuse=[]
for d in DATASETS:
    path=OLD/"artifacts/models/shared"/d/"model_catalog.json"
    catalog=json.loads(path.read_text())
    for e in catalog["entries"]:
        if e["master_seed"] in SEEDS:
            if file_hash(e["checkpoint"])!=e["checkpoint_hash"]:raise ValueError("Reused checkpoint changed")
            reuse.append(e)
write_json(BASE/"queue/reused_models.json",dict(schema="collectbench-checkpoint-reuse-v1",
           original_catalog_root=str(OLD/"artifacts/models/shared"),original_metadata_preserved=True,
           new_evaluation_source=source_identity(),entries=reuse,
           reason="Only image reference reconstruction, observation batching, panel selection, metadata and environment dispatch changed; HistoricalModel fitting/prediction unchanged."))

def suite(name,c):
    path=CFG/(name+".yaml");write_json(path,c);return str(path)
def step(command,c,name,protocol=None,scope="primary"):
    c=copy.deepcopy(c)
    if command=="run":
        out=BASE/"artifacts/evaluation"/name;c.update(output=str(out),manifest_name="run_manifest.json")
    path=suite(name,c);args=[PY,"-u","-m","collectbench",command,"--suite",path]
    spec=dict(action="command",argv=args)
    if command=="run":
        if protocol:args+=["--protocol",protocol]
        args+=["--resume"]
        spec["run_manifest"]=str(Path(c["output"])/"run_manifest.json")
        MANIFESTS[scope].append(spec["run_manifest"])
        count=0
        for v in variants(c):
            if v["mode"]=="audit_calibration":
                x=v["calibration"];count+=x["trials"]*len(x["alphas"])*len(x["designs"])
            elif v["mode"]=="exact":
                k=v["synthetic"].get("candidates",8)
                if v["synthetic"].get("case") in ("high_order","variance_trap","hard_budget"):
                    k={"high_order":4,"variance_trap":2,"hard_budget":3}[v["synthetic"]["case"]]
                count+=v["synthetic"]["instances"]*len(v["methods"])*(k if v.get("evaluate_all_hypotheses") else 1)*len(v["master_seeds"])
            else:
                panel_ids=json.loads(Path(v["sample_manifest"]).read_text())
                n=sum(len(panel_ids[d]) for d in v["datasets"])
                r=sum(1 if m in NATIVE else len(v["reconstructors"]) for m in v["methods"])
                conditions=len(v["quality_levels"]) if v["mode"]=="fixed_quality" else len(v["budget_fractions"])
                count+=n*r*conditions*len(v["master_seeds"])
        EVIDENCE.append(dict(name=name,scope=scope,trajectories=count,split=c.get("split","test"),datasets=c.get("datasets",[])))
        spec["registered_trajectories"]=count
    return spec
def job(seed,name,kind,steps,deps=()):
    jid=len(JOBS)+1
    JOBS.append(dict(id=jid,name=name,phase="seed%d_%s"%(seed,kind) if seed is not None else kind,
        seed=seed,priority=jid,spec=dict(action="sequence",steps=steps),dependencies=list(deps),
        log_path=str(BASE/"logs"/("%02d.log"%jid))))
    return jid
def freeze_step(name,c,catalogs):
    out=Path(c["output"]);protocol=str(out/"protocol.json")
    path=suite(name,c)
    return dict(action="merge_tune",catalogs=catalogs,output=str(out),
                argv=[PY,"-u","-m","collectbench","tune","--suite",path,"--freeze-output",protocol]),protocol
def main_cfg(seed,panel_name="formal_core",ds=None):
    c=copy.deepcopy(base)
    c.update(master_seeds=[seed],datasets=ds or CORE,split="test",
             sample_manifest=panels[panel_name][0],evaluation_scope="formal_core" if panel_name=="formal_core" else "formal_mechanism")
    return c
previous=None
history_out=BASE/"artifacts/models/history"
for seed in SEEDS:
    prefix="s%d_"%seed
    chain=[] if previous is None else [previous]
    for method in NATIVE:
        c=main_cfg(seed)
        c.update(methods=[method],reconstructors=[],device="cpu" if method=="asts" else "cuda",
                 native_training={method:native_settings[method]},native_max_fields=48,
                 output=str(BASE/"artifacts/models/native"/("s%d"%seed)/method))
        if method=="asts":c["native_tile_shapes"]={"beijing_air":[16,8],"har":[64,1],"bsds500":[8,8]}
        if method in REUSE_NATIVE:
            catalog=COMPACT/"artifacts/models/native"/("s%d"%seed)/method/"model_catalog.json"
            previous=job(seed,prefix+"reuse_"+method,"native_checkpoint_reuse",
                [dict(action="checkpoint_reuse",catalogs=[str(catalog)],
                      output=str(BASE/"queue/reuse"/(method+".json")))],chain)
        else:
            previous=job(seed,prefix+"train_"+method,"native_training",[step("train",c,prefix+"train_"+method)],chain)
        chain=[previous]
    out=BASE/"artifacts/protocols"/("s%d"%seed)/"core"
    catalogs=[]
    for d in CORE:
        cat=json.loads((OLD/"artifacts/models/shared"/d/"model_catalog.json").read_text())
        filtered=dict(cat,entries=[e for e in cat["entries"] if e["master_seed"]==seed])
        p=BASE/"queue/catalogs"/("s%d_%s.json"%(seed,d));write_json(p,filtered);catalogs.append(str(p))
    catalogs += [str((COMPACT if m in REUSE_NATIVE else BASE)/"artifacts/models/native"/("s%d"%seed)/m/"model_catalog.json") for m in NATIVE]
    c=main_cfg(seed);c.update(output=str(out),methods=SHARED+NATIVE)
    f,protocol=freeze_step(prefix+"freeze_core",c,catalogs)
    previous=job(seed,prefix+"freeze_core","freeze",[f],[previous])
    for mode,label in [("fixed_quality","E1_quality"),("fixed_budget","E2_budget")]:
        c=main_cfg(seed);c.update(mode=mode,methods=SHARED+NATIVE,budget_fractions=BUDGETS,device="cuda")
        if mode=="fixed_budget":c["initial_fraction"]=0.
        previous=job(seed,prefix+label,label,[step("run",c,prefix+label,protocol)],[previous])

    # All mechanism questions are retained on registered, small formal panels.
    mechanisms=[]
    for family in ["e3_motivation","e4_exact"]:
        c=load_suite(CODE/"experiments/collection/suites"/(family+".yaml"))
        c.update(data_root=base["data_root"],environment_paths=ENV,master_seeds=[seed],device="cpu",
                 output=str(BASE/"artifacts/evaluation"/(prefix+family)))
        c["synthetic"]["instances"]=3
        c["policy"].update(planner_seconds=3.,max_states=3000)
        c["execution"].update(task_seconds=60)
        if family=="e3_motivation":
            c["methods"]=["exact","hec","variance","myopic_quality","quality_acquisition"]
            c["cartesian_grid"]={"synthetic.case":["high_order","variance_trap","hard_budget"],"synthetic.absolute_budget":[3.]}
        else:
            c["methods"]=["exact","hec","variance","lookahead"];c["cartesian_grid"]={}
            c["joint_configs"]=[
              {"synthetic":{"candidates":4,"units":8,"groups":1}},
              {"synthetic":{"candidates":8,"units":8,"groups":4}},
              {"synthetic":{"candidates":4,"units":16,"groups":4}}]
            # variants() also emits the base point, kept deliberately as a fourth registered configuration.
        mechanisms.append(step("run",c,prefix+family,scope="finite"))
    previous=job(seed,prefix+"E3_E4_finite","E3_E4",mechanisms,[previous])

    c=main_cfg(seed,"formal_extensions");c.update(methods=["quality_acquisition","myopic_quality","unique_candidate","pairwise_conflicts",
         "no_cover_bound","fixed_tile","ignore_costs","no_audit","global_only"],reconstructors=["probabilistic"],quality_levels=["medium"])
    ablation=step("run",c,prefix+"E5_ablation",protocol)
    thresholds=main_cfg(seed,"formal_extensions")
    thresholds.update(methods=["random","quality_acquisition"],reconstructors=["probabilistic"],
                      quality_levels=["loose","strict"])
    previous=job(seed,prefix+"E5_ablation_thresholds","E5",
                 [ablation,step("run",thresholds,prefix+"E1_threshold_sensitivity",protocol)],[previous])

    c=main_cfg(seed,"formal_extensions",["beijing_air","har"])
    c.update(methods=["quality_acquisition","cheap","variance","fixed_tile"],reconstructors=["probabilistic"],quality_levels=["medium"],
             cost_model="independent",scans={"cost_ratio":[1.,5.],"bundle_size":[1,4],"groups.column_groups":[1,4]})
    previous=job(seed,prefix+"E6_structure","E6",[step("run",c,prefix+"E6_structure",protocol)],[previous])

    c=main_cfg(seed,"formal_extensions",["bsds500"])
    c.update(methods=["random","quality_acquisition"],reconstructors=["probabilistic"],quality_levels=["medium"],strict=True)
    audit=step("run",c,prefix+"E7_audit",protocol)
    cal=load_suite(CODE/"experiments/collection/suites/e7_calibration.yaml")
    cal.update(environment_paths=ENV,master_seeds=[seed],budget_fraction=.6)
    cal["calibration"].update(trials=100,entries=256,groups=4,alphas=[.05],designs=["fixed","sequential"],
                              table_seed=20261021+seed,unsafe_repeated_interval_diagnostic=False)
    cal["verifier"]["max_draws"]=256
    previous=job(seed,prefix+"E7_audit","E7",[audit,step("run",cal,prefix+"E7_calibration",scope="finite")],[previous])

    c=main_cfg(seed,"formal_extensions")
    c.update(methods=["random","variance","quality_acquisition"],reconstructors=["probabilistic"],quality_levels=["medium"],
             scans={"candidates.count":[8,16],"candidates.observation_tolerance":[1.,3.],"candidates.max_regenerations":[0,1]})
    previous=job(seed,prefix+"E8_mismatch","E8",[step("run",c,prefix+"E8_mismatch",protocol)],[previous])

    # One history job per seed; deterministic full-history checkpoints are reused across subsequent seeds.
    c=main_cfg(seed)
    c.update(methods=SHARED,reconstructors=["lowrank","probabilistic","mean","interpolation"],output=str(history_out),
             training_grid=[dict(rank=8,time_bins=64,image_bins=16,history_fraction=x,minimum_noise=.02) for x in [.25,1.]])
    training=step("train",c,prefix+"E10_history_train")
    hcfg=copy.deepcopy(c);hcfg.update(output=str(BASE/"artifacts/protocols"/("s%d"%seed)/"history"))
    hf,hprotocol=freeze_step(prefix+"E10_history_freeze",hcfg,[str(history_out/"model_catalog.json")])
    previous=job(seed,prefix+"E10_history_fit","E10_training",[training,hf],[previous])

    c=main_cfg(seed,"formal_extensions")
    c.update(methods=["quality_acquisition","variance"],reconstructors=["probabilistic"],quality_levels=["medium"],
             scans={"candidates.count":[8,16,32],"policy.lookahead_depth":[1,2]})
    scale=step("run",c,prefix+"E9_scale",protocol)
    c=main_cfg(seed,"formal_extensions")
    c.update(methods=["random","quality_acquisition"],reconstructors=["lowrank","probabilistic","mean","interpolation"],
             quality_levels=["medium"],scans={"model_history_fraction":[.25,1.]})
    history=step("run",c,prefix+"E10_history",hprotocol)
    previous=job(seed,prefix+"E9_E10_models","E9_E10",[scale,history],[previous])

    if seed==0:
        cats=[]
        for d in SECONDARY:
            cat=json.loads((OLD/"artifacts/models/shared"/d/"model_catalog.json").read_text())
            p=BASE/"queue/catalogs"/("support_"+d+".json")
            write_json(p,dict(cat,entries=[e for e in cat["entries"] if e["master_seed"]==0]))
            cats.append(str(p))
        c=copy.deepcopy(base);c.update(datasets=SECONDARY,master_seeds=[0],reconstructors=["probabilistic"],
                methods=["random","variance","quality_acquisition"],tuning_records=4,
                output=str(BASE/"artifacts/protocols/support"))
        f,sprotocol=freeze_step("support_validation_freeze",c,cats)
        previous=job(seed,"support_validation_freeze","support_freeze",[f],[previous])
        for name,ds in [("supplementary_important",IMPORTANT),("supplementary_basic",BASIC)]:
            c=copy.deepcopy(base);c.update(datasets=ds,master_seeds=[0],methods=["random","variance","quality_acquisition"],
                reconstructors=["probabilistic"],quality_levels=["medium"],mode="fixed_budget",budget_fractions=[.4],
                initial_fraction=0.,split="val",sample_manifest=panels[name][0],evaluation_scope="supplementary_validation")
            previous=job(seed,name,"support_validation",[step("run",c,name,sprotocol,scope="supplementary")],[previous])
    previous=job(seed,prefix+"E11_seed_report","E11_report",
                 [dict(action="seed_report",seed=seed,manifests=[e for group in MANIFESTS.values() for e in group if (prefix in e)],
                       output=str(BASE/"artifacts/seed_reports"/("seed%d.json"%seed)))],[previous])

# 16 jobs per seed plus the seed-zero support panel would exceed the cap.
# Seed reports are light bookkeeping attached to the preceding job, not scheduled extra runs.
reports=[j for j in JOBS if j["spec"]["steps"][0]["action"]=="seed_report"]
for r in reports:
    index=JOBS.index(r);prior=JOBS[index-1];prior["spec"]["steps"].extend(r["spec"]["steps"])
    # Rewire the first job of the next seed to the real last job of this seed.
    for j in JOBS:
        j["dependencies"]=[prior["id"] if d==r["id"] else d for d in j["dependencies"]]
    JOBS.remove(r)
old_to_new={j["id"]:i+1 for i,j in enumerate(JOBS)}
for i,j in enumerate(JOBS):
    j["id"]=i+1;j["priority"]=i+1;j["log_path"]=str(BASE/"logs"/("%02d.log"%(i+1)))
    j["dependencies"]=[old_to_new[d] for d in j["dependencies"]]
previous=JOBS[-1]["id"]
steps=[]
for scope,manifests in MANIFESTS.items():
    target=BASE/"artifacts/summaries"/scope
    steps.append(dict(action="aggregate_family",manifests=manifests,manifest=str(target/"manifest.json"),
             argv=[PY,"-u","-m","collectbench","aggregate","--manifest",str(target/"manifest.json"),"--output",str(target/"aggregate")]))
    steps.append(dict(action="command",argv=[PY,"-u","-m","collectbench","export-tex","--manifest",str(target/"manifest.json"),"--output",str(target/"figures")]))
job(None,"final_aggregate_and_figures","final_export",steps,[previous])
trajectories=sum(e["trajectories"] for e in EVIDENCE)
if len(JOBS)>20:raise RuntimeError("Queue exceeds user cap: "+str(len(JOBS)))
if trajectories>3000:raise RuntimeError("Trajectory cap exceeded: "+str(trajectories))
if DB.exists():raise FileExistsError("Preserve existing compact queue")
c=sqlite3.connect(DB);c.execute("pragma journal_mode=WAL")
c.execute("""create table jobs(id integer primary key,name text unique not null,phase text not null,priority integer not null,
spec text not null,dependencies text not null,log_path text not null,status text not null default 'pending',pid integer,
started real,finished real,return_code integer,attempts integer not null default 0)""")
for j in JOBS:c.execute("insert into jobs(id,name,phase,priority,spec,dependencies,log_path) values(?,?,?,?,?,?,?)",
    (j["id"],j["name"],j["phase"],j["priority"],json.dumps(j["spec"]),json.dumps(j["dependencies"]),j["log_path"]))
c.commit();c.close()
manifest=dict(schema="collectbench-single-seed-queue-v1",created=time.time(),source=source_identity(),total_jobs=len(JOBS),
   maximum_jobs=20,registered_trajectories=trajectories,trajectory_cap=3000,seed_order=SEEDS,budgets=BUDGETS,
   importance=dict(core=CORE,supplementary_important=IMPORTANT,supplementary_basic=BASIC),
   native_model_fits=len(SEEDS)*len(NATIVE)*len(CORE)*len(BUDGETS),
   reused_native_fits=len(REUSE_NATIVE)*len(CORE)*len(BUDGETS),
   remaining_native_fits=(len(NATIVE)-len(REUSE_NATIVE))*len(CORE)*len(BUDGETS),native_training_resource_limits=native_settings,panels=panels,
   evidence=EVIDENCE,jobs=JOBS,
   declared_limitations=["Single seed zero; no across-seed uncertainty claims",
     "Main comparison uses medium quality and probabilistic shared reconstructor; other thresholds/reconstructors use mechanism panels",
     "Finite registered test panels, not population-wide evaluation","Resource-limited native fits; convergence is not assumed",
     "100 conditional audit randomizations per seed/design, no 1% false-certificate claim",
     "Supplementary datasets use validation only and do not enter formal test aggregates"])
write_json(BASE/"queue/queue_manifest.json",manifest)
with (BASE/"queue/jobs.tsv").open("w",newline="") as f:
    w=csv.writer(f,delimiter="\t");w.writerow(["id","seed","phase","name","dependencies","log_path"])
    for j in JOBS:w.writerow([j["id"],j["seed"],j["phase"],j["name"],",".join(map(str,j["dependencies"])),j["log_path"]])
print(json.dumps(dict(total_jobs=len(JOBS),trajectories=trajectories,native_fits=manifest["native_model_fits"],
                     by_seed=dict(collections.Counter(str(j["seed"]) for j in JOBS)),importance=manifest["importance"]),indent=2))
