from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from pathlib import Path
import json
import os
import subprocess
import sys
import time
from .utils import ROOT, atomic_json, read_json, plain
from .traces import EventLog
from .artifacts import REQUIRED, SCHEMA

class WorkerClient:
    def __init__(self, python, log_path, startup_seconds=60.,device="cpu"):
        self.log_file = Path(log_path).open("a", encoding="utf-8")
        worker_env=dict(os.environ,PYTHONIOENCODING="utf-8",PYTHONHASHSEED="0")
        if device=="cpu": worker_env["CUDA_VISIBLE_DEVICES"]="-1"
        self.process = subprocess.Popen([str(python), "-u", "-m", "collectbench.worker"], cwd=ROOT,
                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.log_file,
                      text=True, encoding="utf-8", bufsize=1,env=worker_env,
                      creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0)
        self.reader = ThreadPoolExecutor(max_workers=1)
        self.ready = self._read(startup_seconds)
        if not self.ready.get("ready"): raise RuntimeError("Worker did not become ready")
    def _read(self, timeout):
        future = self.reader.submit(self.process.stdout.readline)
        try: line = future.result(timeout=timeout)
        except FutureTimeout:
            self.close(force=True)
            raise TimeoutError("Execution environment exceeded its declared task timeout")
        if not line: raise RuntimeError("Execution worker exited; inspect environment log")
        return json.loads(line)
    def call(self, request, timeout=3600.):
        self.process.stdin.write(json.dumps(plain(request), allow_nan=False)+"\n")
        self.process.stdin.flush()
        result = self._read(timeout)
        if not result.get("ok"): raise RuntimeError(result.get("error", "Worker failed"))
        return result["result"]
    def close(self, force=False):
        if self.process.poll() is None:
            if force:
                try:
                    import psutil
                    descendants = psutil.Process(self.process.pid).children(recursive=True)
                    for child in descendants: child.kill()
                except (ImportError, ProcessLookupError): pass
                except Exception:
                    pass
                try:
                    self.process.kill();self.process.wait(timeout=5)
                except (ProcessLookupError,subprocess.TimeoutExpired): pass
            else:
                try:
                    self.process.stdin.write('{"command":"shutdown"}\n'); self.process.stdin.flush()
                    self.process.wait(timeout=5)
                except (OSError, subprocess.TimeoutExpired): self.process.kill()
        self.reader.shutdown(wait=False, cancel_futures=True)
        self.log_file.close()

def record_external_failure(spec, error, status="invalid_run",elapsed=None):
    directory = Path(spec["directory"]); directory.mkdir(parents=True, exist_ok=True)
    summary_path = directory/"task_summary.json"
    summary = read_json(summary_path) if summary_path.exists() else dict(spec["identity"], dataset=spec.get("dataset", "synthetic"),
                    task_id=spec.get("sample_id", str(spec.get("instance_seed"))), method=spec["method"],
                    budget_cap=0., cost_full=1., protocol_version="quality-acquisition-v1", data_release=spec["config"].get("data_release"),
                    measurement_kind=spec["config"].get("measurement_kind", "measured"))
    events = EventLog.read(directory/"events.jsonl") if (directory/"events.jsonl").exists() else []
    payments = [e["payload"] for e in events if e["kind"]=="purchase"]
    costs = {f"cost_{p}":sum(x["cost"] for x in payments if x["purpose"]==p) for p in ("initial", "acquisition", "audit")}
    purchased = {u for p in payments for u in p["new_units"]}
    entries = {i for p in payments for i in p["entry_ids"]}
    row = {k:None for k in REQUIRED}; row.update(summary)
    row.update(schema=SCHEMA, stop_status=status, stop_reason=str(error), timeout=status=="timeout", oom=False,
               cost_total=sum(costs.values()), unique_units=len(purchased), returned_entries=len(entries),
               budget_remaining=max(0., summary["budget_cap"]-sum(costs.values())),
               failure_phase="external_worker", error_log_path=str(directory/"error.log"),
               acquisition_rounds=sum(e["kind"]=="decision" for e in events), audit_draws=sum(e["kind"]=="audit_draw" for e in events),
               planner_seconds=None, reconstruction_seconds=None, audit_seconds=None,
               end_to_end_seconds=elapsed, peak_memory=None, artifact_hashes={})
    row.update(costs)
    (directory/"error.log").write_text(str(error), encoding="utf-8")
    atomic_json(directory/"run.json", row)
    return row


def record_training_failure(spec):
    """A registered evaluation that could not start; no prediction or metric."""
    from .data import SparseDataset, build_task
    from .utils import array_hash
    source = SparseDataset(spec["dataset"], spec["split"], spec["data_root"], spec["layout"])
    task, _, provenance = build_task(source, spec["sample_id"], spec["thresholds"],
                                     spec["config"], spec["identity"]["master_seed"])
    cfg = spec["config"]
    directory = Path(spec["directory"]); directory.mkdir(parents=True, exist_ok=True)
    summary = dict(spec["identity"], dataset=task.dataset, task_id=task.task_id, method=spec["method"],
        implementation_label="reference-core direct-observation port; training unavailable",
        task_hash=task.hash, data_release=task.dataset_release, protocol_version=task.protocol_version,
        target_hash=array_hash(task.target_ids), unit_map_hash=array_hash(task.unit_of_entry),
        group_hash=task.quality_contract.hash, thresholds={g.name:g.epsilon for g in task.quality_contract.groups},
        normalization_hash=task.public_metadata.get("normalization_hash"),
        cost_model=task.public_metadata.get("cost_model"), budget_cap=task.budget_cap, cost_full=task.cost_full,
        alpha=task.quality_contract.alpha, loss_assumptions=dict(loss=task.quality_contract.loss,bounds=task.bounds),
        measurement_kind="not-executed-training-failure", mode=cfg["mode"],
        contract_scope="grouped" if len(task.quality_contract.groups)>1 else "global",
        reconstructor=cfg["reconstructor"], variant_id=cfg.get("variant_id","base"),loss=task.quality_contract.loss,
        independent_unit=provenance["independent_unit"],evaluation_scope=cfg.get("evaluation_scope","formal_test"),
        sample_panel=cfg.get("sample_manifest"),quality_level=cfg["quality_level"],budget_fraction=cfg["budget_fraction"],
        target_entries=task.n_entries)
    atomic_json(directory/"task_summary.json",summary)
    atomic_json(directory/"execution_spec.json",spec)
    atomic_json(directory/"source_record.json",provenance)
    atomic_json(directory/"training_failure.json",spec["training_failure"])
    row=record_external_failure(spec,json.dumps(spec["training_failure"],sort_keys=True),"training_failed",0.)
    row.update(failure_phase="offline_training",execution_started=False,
               training_failure_evidence=spec["training_failure"],true_quality_pass=False)
    atomic_json(directory/"run.json",row)
    return row
