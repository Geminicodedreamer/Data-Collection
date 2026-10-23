"""Persistent line-protocol worker; each environment loads its own native stack."""
from __future__ import annotations
from contextlib import redirect_stdout
from pathlib import Path
import json
import sys
import traceback
import time
import numpy as np
from .utils import read_json, atomic_json, file_hash, array_hash, digest, environment, plain
from .data import SparseDataset, build_task
from .runner import AcquisitionRunner
from .metrics import evaluate_delivery
from methods.models import fit_model, load_model

_CACHE = {}
_MODEL_CACHE = {}
_NATIVE_CACHE = {}

def cached_model(path, device="cpu"):
    key = (str(Path(path).resolve()), str(device))
    hash_value = file_hash(path)
    if key not in _MODEL_CACHE or _MODEL_CACHE[key][0] != hash_value:
        _MODEL_CACHE.clear()
        _MODEL_CACHE[key] = (hash_value, load_model(path, device=device))
    return _MODEL_CACHE[key][1]

def execute(request):
    command = request["command"]
    if command == "train":
        from .development import training_source
        source = training_source(request["dataset"],request["data_root"],request.get("layout","current"))
        model = fit_model(source, request["model_config"], np.random.default_rng(request["train_seed"]))
        model.metadata["data_hash"]=request["data_hash"]
        model.metadata["training_source"]=request["training_source"]
        model.metadata["deterministic_training"]=request["deterministic_training"]
        model.metadata["training_environment_id"]=request["worker_environment_id"]
        model.save(request["output"])
        return dict(checkpoint=str(request["output"]), metadata=model.metadata)
    if command == "train_native":
        from methods.baseline_adapters.native import NativeAdapter
        metadata=NativeAdapter.train(request["method"], request["dataset"], request["data_root"], request["config"],
                                   Path(request["output"]), request.get("limit"), request.get("tile_shape"), request.get("device", "cpu"),request.get("layout","current"),request.get("max_fields"))
        metadata["data_hash"]=request["data_hash"]
        metadata["training_source"]=request["training_source"]
        metadata["training_environment_id"]=request["worker_environment_id"]
        atomic_json(str(request["output"])+".collection.json",metadata)
        return metadata
    if command != "run": raise ValueError("Unknown worker command")
    request_start=time.perf_counter()
    spec = request["spec"]
    config = spec["config"]
    method, directory = spec["method"], Path(spec["directory"])
    directory.mkdir(parents=True, exist_ok=True)
    if spec.get("synthetic"):
        from .synthetic import make_instance
        task, reference, tables, prior, provenance = make_instance(spec["synthetic"], spec["instance_seed"])
        model, native = None, None
    else:
        source_key = (spec["data_root"], spec["dataset"], spec["split"], spec.get("layout", "current"))
        if source_key not in _CACHE:
            _CACHE.clear()
            _CACHE[source_key] = SparseDataset(spec["dataset"], spec["split"], spec["data_root"], spec.get("layout", "current"))
        source = _CACHE[source_key]
        task, reference, provenance = build_task(source, spec["sample_id"], spec["thresholds"], config, spec["identity"]["master_seed"])
        tables, prior = None, None
        model, native = None, None
    identity = dict(spec["identity"], data_hash=spec["identity"].get("data_hash", array_hash(reference)))
    if identity["environment_id"] != request["worker_environment_id"]:
        raise ValueError("Task dispatched to the wrong execution environment")
    if identity.get("finite_instance_id"):
        provenance["independent_unit"] = identity["finite_instance_id"]
    identity["independent_unit"] = provenance["independent_unit"]
    summary = dict(identity, dataset=task.dataset, task_id=task.task_id, method=method,
                   implementation_label="deterministic-finite-model controlled comparison" if tables is not None else ("reference-core direct-observation port" if spec.get("native_checkpoints") else "shared_model_acquisition"),
                   task_hash=task.hash, data_release=task.dataset_release, protocol_version=task.protocol_version,
                   target_hash=array_hash(task.target_ids), unit_map_hash=array_hash(task.unit_of_entry),
                   group_hash=task.quality_contract.hash, thresholds={g.name:g.epsilon for g in task.quality_contract.groups},
                   normalization_hash=task.public_metadata.get("normalization_hash"),
                   cost_model=task.public_metadata.get("cost_model"), budget_cap=task.budget_cap, cost_full=task.cost_full,
                   alpha=task.quality_contract.alpha, loss_assumptions=dict(loss=task.quality_contract.loss, bounds=task.bounds),
                   measurement_kind=config.get("measurement_kind", "measured"), mode=config.get("mode"),contract_scope="grouped" if len(task.quality_contract.groups)>1 else "global",
                   reconstructor=config.get("reconstructor","finite"),variant_id=config.get("variant_id","base"),loss=task.quality_contract.loss, independent_unit=provenance["independent_unit"],
                   evaluation_scope=config.get("evaluation_scope","formal_test"),sample_panel=config.get("sample_manifest"),quality_level=config.get("quality_level"), budget_fraction=config.get("budget_fraction",task.budget_cap/task.cost_full))
    atomic_json(directory/"task_summary.json", summary)
    atomic_json(directory/"execution_spec.json", spec)
    atomic_json(directory/"source_record.json",provenance)
    data_io_seconds=time.perf_counter()-request_start
    model_start=time.perf_counter()
    if not spec.get("synthetic"):
        if spec.get("native_checkpoints"):
            from methods.baseline_adapters.native import NativeAdapter
            native_key=("native",method,digest(spec["native_checkpoints"]),spec.get("device","cpu"))
            if native_key not in _NATIVE_CACHE:
                _NATIVE_CACHE.clear()
                _NATIVE_CACHE[native_key]=NativeAdapter(method,spec["native_checkpoints"],spec.get("device","cpu"))
            native=_NATIVE_CACHE[native_key]
            model=cached_model(spec["stopper_checkpoint"], spec.get("device", "cpu")) if spec.get("stopper_checkpoint") else None
        else:
            _NATIVE_CACHE.clear()
            model,native=cached_model(spec["checkpoint"], spec.get("device", "cpu")),None
    model_load_seconds=time.perf_counter()-model_start
    from .resources import ResourceMonitor
    monitor=ResourceMonitor().start()
    setup_start=time.perf_counter()
    try:
        runner = AcquisitionRunner(task, reference, directory, method, config, identity, model, native, tables, prior)
        runner_setup_seconds=time.perf_counter()-setup_start
        row = runner.run()
    finally:
        resource_summary=monitor.stop()
    row.update(resource_summary,data_io_seconds=data_io_seconds,model_load_seconds=model_load_seconds,runner_setup_seconds=runner_setup_seconds)
    row["end_to_end_seconds"]+=data_io_seconds+model_load_seconds+runner_setup_seconds
    atomic_json(directory/"run.json",row)
    if runner.prediction is not None:
        evaluate_delivery(task, reference, runner.prediction, runner.oracle.state(), directory, provenance, spec.get("queries"))
        row = read_json(directory/"run.json")
        row["artifact_hashes"]["analysis.json"] = file_hash(directory/"analysis.json")
        atomic_json(directory/"run.json", row)
    return dict(run_id=row["run_id"], status=row["stop_status"], directory=str(directory))

def main():
    env = environment(); env_id = digest(env)
    print(json.dumps(dict(ready=True, environment_id=env_id, environment=env)), flush=True)
    for line in sys.stdin:
        try:
            request = json.loads(line)
            if request.get("command") == "shutdown": break
            request["worker_environment_id"] = env_id
            with redirect_stdout(sys.stderr): result = execute(request)
            print(json.dumps(plain(dict(ok=True, result=result)), allow_nan=False), flush=True)
        except BaseException as exc:
            traceback.print_exc(file=sys.stderr)
            print(json.dumps(dict(ok=False, error=f"{type(exc).__name__}: {exc}")), flush=True)

if __name__ == "__main__": main()
