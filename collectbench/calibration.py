from __future__ import annotations
from pathlib import Path
import numpy as np
from .contracts import TaskSpec, QualityContract, QualityGroup, Action
from .runner import AcquisitionRunner
from .quality import deliver
from .metrics import evaluate_delivery
from .statistics import binomial_interval
from .utils import digest, atomic_json, array_hash, environment, seed_for, read_json, file_hash

class FrozenOutputPolicy:
    implementation_label = "fixed-output verifier randomization"
    def __init__(self, task, prediction, versions=1, refit=False):
        self.task, self.base = task, np.asarray(prediction, float)
        self.versions, self.refit, self.calls = int(versions), refit, 0
        self.metadata = {}
    def condition(self, state):
        self.prediction = deliver(self.base, state, self.task)
        if self.refit and state.mask.any():
            from .workflows import reference_reconstruction
            self.prediction = reference_reconstruction(self.task, state)
        return self.prediction[None,:], dict(assumptions="fixed_output_independent_audit")
    def next_action(self,state,remaining_budget,tables,mode="fixed_quality"):
        self.metadata = dict(status="frozen_output",output_version=self.calls+1)
        if self.calls>=self.versions:
            return Action("stop",reason="predeclared_audit_versions_exhausted")
        self.calls += 1
        return Action("freeze_for_audit",reason="fixed_output_randomization")
    def observe(self,result): pass
    def snapshot(self): return dict(calls=self.calls)
    def restore(self,state): self.calls=int(state["calls"])

def run_calibration(config,out,source):
    from .workflows import _base_identity
    calibration=config.get("calibration",{})
    n=int(calibration.get("entries",1024)); groups=int(calibration.get("groups",4))
    seed=int(calibration.get("table_seed",20261020))
    rng=np.random.default_rng(seed)
    truth=rng.uniform(0.,1.,n)
    prediction=np.full(n,float(calibration.get("prediction",.5)))
    epsilon=float(calibration.get("epsilon",.2))
    quality=[QualityGroup("global",np.arange(n),epsilon)]
    for j,ids in enumerate(np.array_split(np.arange(n),groups)):
        if len(ids): quality.append(QualityGroup(f"group_{j}",ids,epsilon))
    costs=np.random.default_rng(seed_for(seed,"cost")).uniform(1.,calibration.get("cost_ratio",1.),n)
    env=environment(); env_id=digest(env)
    atomic_json(out/"environments"/(env_id+".json"),env)
    tasks,summary=[],[]
    for alpha in calibration.get("alphas",[.1,.05,.01]):
        for design in calibration.get("designs",["fixed","sequential"]):
            errors,certified,fully,spend=0,0,0,[]
            for trial in range(int(calibration.get("trial_start",0)),int(calibration.get("trial_start",0))+int(calibration.get("trials",1000))):
                contract=QualityContract(tuple(quality),alpha=alpha,strict=True)
                task=TaskSpec(f"audit/{seed}/{trial}","synthetic","audit-fixed-table-v1",(n,1),np.arange(n),
                              np.arange(n),costs,np.zeros(n,int),np.zeros(n),np.ones(n),
                              np.column_stack([np.full(n,.5),np.linspace(0,1,n)]),contract,
                              costs.sum()*config.get("budget_fraction",.6),bounds=(0.,1.),
                              public_metadata=dict(normalization_hash="unit_domain",cost_model="simulated"))
                cfg=dict(config,mode="fixed_quality",quality_level="audit_calibration",reconstructor="frozen_output",
                         measurement_kind="synthetic-instance-measured")
                cfg["verifier"]=dict(config.get("verifier",{}),enabled=True,design=design,alpha=alpha)
                identity=_base_identity(trial,"synthetic",task.task_id,"audit_"+design,cfg,
                        dict(source,data_hash=array_hash(truth)),env_id,None)
                identity["independent_unit"]=f"conditional_fixed_table_{seed}"
                directory=out/"runs"/identity["run_id"]
                tasks.append(dict(run_id=identity["run_id"],directory=str(directory.relative_to(out)),dataset="synthetic",method="audit_"+design,task_id=task.task_id))
                policy=FrozenOutputPolicy(task,prediction,calibration.get("output_versions",1),calibration.get("refit_between_versions",False))
                if (directory/"run.json").exists():
                    from .artifacts import validate_run
                    row=validate_run(directory,dict(run_id=identity["run_id"]))
                    analysis=read_json(directory/"analysis.json")
                else:
                    runner=AcquisitionRunner(task,truth,directory,"audit_"+design,cfg,identity,
                                             finite_tables=prediction[None,:],finite_prior=np.ones(1),policy_override=policy)
                    row=runner.run()
                    analysis=evaluate_delivery(task,truth,runner.prediction,runner.oracle.state(),directory,
                                               dict(independent_unit=identity["independent_unit"])) if runner.prediction is not None else dict(true_quality_pass=False)
                    row=read_json(directory/"run.json")
                    if (directory/"analysis.json").exists(): row["artifact_hashes"]["analysis.json"]=file_hash(directory/"analysis.json")
                    atomic_json(directory/"run.json",row)
                is_cert=row["stop_status"]=="certified"
                certified+=int(is_cert); fully+=int(row["stop_status"]=="fully_observed")
                errors+=int(is_cert and not analysis["true_quality_pass"])
                spend.append(row["cost_audit"])
            trials=int(calibration.get("trials",1000))
            summary.append(dict(alpha=alpha,design=design,trials=trials,false_certificates=errors,
                    false_certificate_interval=binomial_interval(errors,trials),certified=certified,fully_observed=fully,
                    mean_audit_cost=float(np.mean(spend)),interpretation="independent audit randomizations conditional on one fixed table"))
    manifest=out/config.get("manifest_name","audit_run_manifest.json")
    if calibration.get("unsafe_repeated_interval_diagnostic",False):
        from .diagnostics import repeated_interval_diagnostic
        diagnostic=repeated_interval_diagnostic(task,truth,prediction,int(calibration.get("trials",1000)),
                         int(config.get("verifier",{}).get("max_draws",4096)),seed_for(seed,"unsafe_diagnostic")%(2**31))
        atomic_json(out/(manifest.stem+"_unsafe_diagnostic.json"),diagnostic)
    summary_file=manifest.with_name(manifest.stem+"_summary.json")
    atomic_json(summary_file,summary)
    atomic_json(manifest,dict(schema="collectbench-run-manifest-v1",tasks=tasks,source=source,expected_tasks=len(tasks),summary_file=summary_file.name,summary_hash=file_hash(summary_file)))
    return manifest
