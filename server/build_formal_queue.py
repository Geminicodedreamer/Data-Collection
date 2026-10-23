"""Materialize the full E1-E11 queue. No smoke, pilot, tests, or E0 jobs."""
from __future__ import annotations
import collections, copy, csv, json, sqlite3, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from collectbench.config import load_suite,variants
from collectbench.data import DATASETS
from collectbench.utils import source_identity
from formal_queue import BASE,CODE,DB,write_json
PY="/data4/ltfeng/qmix/venv/bin/python"
SGP="/data4/ltfeng/collection-20261021/bin/sgp-python"
ENVS=dict(shared=PY,pga_dps=PY,physense=PY,dspo=PY,sgp_aipp=SGP,asts=PY)
NATIVE=["pga_dps","physense","dspo","sgp_aipp","asts"]
CONFIG=BASE/"queue"/"configs"
JOBS=[]
base=load_suite(CODE/"experiments/collection/configs/base.yaml")
common=dict(data_root=str(BASE/"datasets"),data_layout="current",environment_paths=ENVS,device="cpu")
base.update(common)
base["native_training"]={"asts":{"rscript":"/data4/ltfeng/qmix/r-env/bin/Rscript"}}
CONFIG.mkdir(parents=True,exist_ok=True)
if DB.exists():raise FileExistsError("Queue already exists; use status/resume rather than replacing it.")

def config(name,cfg):
    path=CONFIG/(name+".yaml");write_json(path,cfg);return str(path)
def add(name,phase,priority,spec,deps=()):
    jid=len(JOBS)+1
    JOBS.append(dict(id=jid,name=name,phase=phase,priority=priority,spec=spec,
                     dependencies=sorted(set(deps)),log_path=str(BASE/"logs"/("%05d.log"%jid))))
    return jid
def argv(command,suite,*args):return [PY,"-u","-m","collectbench",command,"--suite",suite,*args]
def train(name,cfg,priority=0):
    suite=config(name,cfg)
    return add(name,"training",priority,dict(action="command",argv=argv("train",suite)))
def freeze(name,cfg,catalogs,deps,priority=1):
    suite=config(name,cfg);protocol=str(Path(cfg["output"])/"protocol.json")
    jid=add(name,"validation_freeze",priority,
            dict(action="merge_tune",catalogs=catalogs,output=cfg["output"],
                 argv=argv("tune",suite,"--freeze-output",protocol)),deps)
    return jid,protocol

shared={};main_protocol={};native_catalogs={};native_jobs={}
for d in DATASETS:
    cfg=copy.deepcopy(base);cfg.update(datasets=[d],methods=base["methods"],output=str(BASE/"artifacts"/"models"/"shared"/d))
    jid=train("train_shared_"+d,cfg)
    shared[d]=(jid,str(Path(cfg["output"])/"model_catalog.json"))
for d in DATASETS:
    cfg=copy.deepcopy(base);cfg.update(datasets=[d],output=str(BASE/"artifacts"/"protocols"/"shared"/d))
    main_protocol[d]=freeze("freeze_shared_"+d,cfg,[shared[d][1]],[shared[d][0]])

# All six interior budget checkpoints are genuine independent native fits.
# Q reuses 0.2/0.4/0.6; B additionally uses 0.05/0.1/0.8. 0 and 1 are endpoints.
for d in DATASETS:
    native_catalogs[d]=[];native_jobs[d]=[]
    for method in NATIVE:
        out=BASE/"artifacts"/"models"/"native"/d/method
        native_catalogs[d].append(str(out/"model_catalog.json"))
        for seed in base["master_seeds"]:
            for rate in base["native_training_rates"]:
                cfg=copy.deepcopy(base)
                cfg.update(datasets=[d],methods=[method],reconstructors=[],master_seeds=[seed],
                           native_training_rates=[rate],output=str(out),device="cuda" if method!="asts" else "cpu")
                jid=train("train_native_%s_%s_s%d_b%s"%(d,method,seed,str(rate).replace(".","p")),cfg,2)
                native_jobs[d].append(jid)
native_protocol={}
for d in DATASETS:
    cfg=copy.deepcopy(base);cfg.update(datasets=[d],methods=NATIVE,output=str(BASE/"artifacts"/"protocols"/"native"/d))
    native_protocol[d]=freeze("freeze_native_"+d,cfg,[shared[d][1]]+native_catalogs[d],
                              [shared[d][0]]+native_jobs[d],3)

# Separate loss contracts and E10 reconstructor/history catalogs.
exceedance_protocol={}
for d in DATASETS:
    cfg=load_suite(CODE/"experiments/collection/suites/e7_exceedance.yaml")
    cfg.update(common);cfg.update(datasets=[d],output=str(BASE/"artifacts"/"protocols"/"exceedance"/d))
    exceedance_protocol[d]=freeze("freeze_exceedance_"+d,cfg,[shared[d][1]],[shared[d][0]],65)
special_protocol={}
for family in ["e10_history","e10_simple"]:
    source=load_suite(CODE/"experiments/collection/suites"/(family+".yaml"))
    for d in source["datasets"]:
        cfg=copy.deepcopy(source)
        cfg.update(common);cfg.update(datasets=[d],output=str(BASE/"artifacts"/"models"/family/d))
        cfg.pop("scans",None);cfg.pop("joint_configs",None);cfg.pop("cartesian_grid",None)
        jid=train("train_%s_%s"%(family,d),cfg,95)
        catalog=str(Path(cfg["output"])/"model_catalog.json")
        cfg["output"]=str(BASE/"artifacts"/"protocols"/family/d)
        special_protocol[(family,d)]=freeze("freeze_%s_%s"%(family,d),cfg,[catalog],[jid],96)

families=[
"e1_main","e1_native","e2_budget","e2_native_budget","e3_motivation","e4_exact",
"e5_ablation","e6_structure","e6_overlap_exact","e6_matrix_allocation",
"e7_audit","e7_calibration","e7_versions","e7_allocation","e7_exceedance",
"e8_mismatch","e8_finite_shift","e9_scale","e9_synthetic_scale",
"e10_models","e10_history","e10_simple","e11_queries"]
family_stats={}
for family in families:
    suite=load_suite(CODE/"experiments/collection/suites"/(family+".yaml"));suite.update(common)
    number=int(family.split("_")[0][1:]);priority=number*10+5
    members=[];manifests=[];trajectories=0
    for vi,variant in enumerate(variants(suite)):
        variant["_resolved_variant"]=True
        variant.pop("scans",None);variant.pop("cartesian_grid",None);variant.pop("joint_configs",None)
        if variant["mode"]=="audit_calibration":
            trials=variant["calibration"]["trials"]
            for offset in range(0,trials,100):
                cfg=copy.deepcopy(variant)
                cfg["calibration"]["trial_start"]=offset;cfg["calibration"]["trials"]=min(100,trials-offset)
                name="%s_v%02d_trials%05d"%(family,vi,offset)
                out=BASE/"artifacts"/"evaluation"/family/name
                cfg.update(output=str(out),manifest_name="run_manifest.json")
                path=config(name,cfg);manifest=str(out/"run_manifest.json")
                jid=add(name,"E%d"%number,priority,dict(action="command",argv=argv("run",path,"--resume"),run_manifest=manifest))
                members.append(jid);manifests.append(manifest)
                trajectories+=cfg["calibration"]["trials"]*len(cfg["calibration"]["alphas"])*len(cfg["calibration"]["designs"])
        elif variant["mode"]=="exact":
            total=variant["synthetic"]["instances"]
            step=1 if family=="e9_synthetic_scale" else 10
            for offset in range(0,total,step):
                cfg=copy.deepcopy(variant)
                cfg["synthetic"]["instance_start"]=offset;cfg["synthetic"]["instances"]=min(step,total-offset)
                name="%s_v%02d_instances%05d"%(family,vi,offset)
                out=BASE/"artifacts"/"evaluation"/family/name
                cfg.update(output=str(out),manifest_name="run_manifest.json")
                path=config(name,cfg);manifest=str(out/"run_manifest.json")
                jid=add(name,"E%d"%number,priority,dict(action="command",argv=argv("run",path,"--resume"),run_manifest=manifest))
                members.append(jid);manifests.append(manifest)
                k=cfg["synthetic"].get("candidates",8) if cfg.get("evaluate_all_hypotheses") else 1
                trajectories+=cfg["synthetic"]["instances"]*len(cfg["master_seeds"])*len(cfg["methods"])*k
        else:
            for d in variant["datasets"]:
                if family in ("e1_native","e2_native_budget"):dependency,protocol=native_protocol[d]
                elif family=="e7_exceedance":dependency,protocol=exceedance_protocol[d]
                elif (family,d) in special_protocol:dependency,protocol=special_protocol[(family,d)]
                else:dependency,protocol=main_protocol[d]
                counts=json.loads((BASE/"datasets"/d/"metadata.json").read_text())["split_counts"]
                for seed in variant["master_seeds"]:
                    cfg=copy.deepcopy(variant)
                    name="%s_%s_v%02d_s%d"%(family,d,vi,seed)
                    out=BASE/"artifacts"/"evaluation"/family/name
                    cfg.update(datasets=[d],master_seeds=[seed],output=str(out),manifest_name="run_manifest.json",
                               device="cuda" if family in ("e1_native","e2_native_budget") else "cpu")
                    path=config(name,cfg);manifest=str(out/"run_manifest.json")
                    jid=add(name,"E%d"%number,priority,dict(action="command",argv=argv("run",path,"--protocol",protocol,"--resume"),
                            run_manifest=manifest),[dependency])
                    members.append(jid);manifests.append(manifest)
                    methods=len(cfg["methods"])
                    reconstruction_count=1 if family in ("e1_native","e2_native_budget") else len(cfg["reconstructors"])
                    conditions=len(cfg["quality_levels"]) if cfg["mode"]=="fixed_quality" else len(cfg.get("budget_fractions",[.6]))
                    trajectories+=counts["test"]*methods*reconstruction_count*conditions
    family_stats[family]=dict(queue_jobs=len(members),registered_trajectory_upper_bound=trajectories)
    merged=BASE/"artifacts"/"summaries"/family/"manifest.json"
    summary=merged.parent/"aggregate"
    agg=add("aggregate_"+family,"E%d_export"%number,priority+1,
            dict(action="aggregate_family",manifests=manifests,manifest=str(merged),
                 argv=[PY,"-u","-m","collectbench","aggregate","--manifest",str(merged),"--output",str(summary)]),members)
    add("export_tex_"+family,"E%d_export"%number,priority+2,
        dict(action="command",argv=[PY,"-u","-m","collectbench","export-tex","--manifest",str(merged),
             "--output",str(merged.parent/"figures")]),[agg])

c=sqlite3.connect(DB)
c.execute("pragma journal_mode=WAL")
c.execute("""create table jobs(id integer primary key,name text unique not null,phase text not null,
priority integer not null,spec text not null,dependencies text not null,log_path text not null,
status text not null default 'pending',pid integer,started real,finished real,return_code integer,
attempts integer not null default 0)""")
for j in JOBS:
    c.execute("insert into jobs(id,name,phase,priority,spec,dependencies,log_path) values(?,?,?,?,?,?,?)",
              (j["id"],j["name"],j["phase"],j["priority"],json.dumps(j["spec"]),json.dumps(j["dependencies"]),j["log_path"]))
c.commit();c.close()
manifest=dict(schema="collectbench-formal-queue-v1",created=time.time(),formal_only=True,
              omitted=["e0","e0_smoke","pilot","unit_tests"],datasets=list(DATASETS),master_seeds=base["master_seeds"],
              code=str(CODE),storage=str(BASE),source=source_identity(),total_jobs=len(JOBS),
              phases=dict(collections.Counter(j["phase"] for j in JOBS)),suites=family_stats,
              checkpoint_reuse="Q native 0.2/0.4/0.6; B 0.05/0.1/0.2/0.4/0.6/0.8; deterministic shared aliases across 5 seeds",
              jobs=JOBS)
write_json(BASE/"queue"/"queue_manifest.json",manifest)
with (BASE/"queue"/"jobs.tsv").open("w",newline="") as f:
    w=csv.writer(f,delimiter="\t");w.writerow(["id","phase","priority","name","dependencies","log_path"])
    for j in sorted(JOBS,key=lambda x:(x["priority"],x["id"])):
        w.writerow([j["id"],j["phase"],j["priority"],j["name"],",".join(map(str,j["dependencies"])),j["log_path"]])
print(json.dumps({k:v for k,v in manifest.items() if k!="jobs"},indent=2))
