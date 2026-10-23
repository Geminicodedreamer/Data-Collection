from __future__ import annotations
from dataclasses import asdict
from pathlib import Path
import time
import traceback
import json
import os
import numpy as np
import psutil
from .contracts import StopStatus
from .oracle import ObservationOracle, BudgetExceeded
from .quality import deliver
from .verification import FrozenVerifier, Certificate
from .traces import EventLog
from .checkpoint import save_checkpoint, load_checkpoint
from .utils import array_hash, digest, atomic_json, file_hash, seed_for, plain
from .artifacts import SCHEMA, REQUIRED
from methods.quality_acquisition.candidates import CandidateGenerator, CandidateMismatch
from methods.heuristics import SharedModelPolicy

class ResourceLimit(TimeoutError):
    pass

class AcquisitionRunner:
    """One full record, one cost cap, no evaluator callbacks during decisions."""
    def __init__(self, task, hidden_reference, directory, method, config, identity, model=None,
                 native=None, finite_tables=None, finite_prior=None, policy_override=None):
        self.task, self.directory, self.method = task, Path(directory), method
        self.directory.mkdir(parents=True, exist_ok=True)
        self.config, self.identity = dict(config), dict(identity)
        self.hidden_reference = np.asarray(hidden_reference, float)
        self.journal = EventLog(self.directory/"events.jsonl", resume=config.get("resume", False))
        self.oracle = ObservationOracle(task, hidden_reference, self.journal)
        self.native = native
        self.finite = finite_tables is not None
        self.finite_count=0 if finite_tables is None else len(finite_tables)
        master = int(identity["master_seed"])
        self.policy_rng = np.random.default_rng(identity["policy_seed"])
        self.audit_rng = np.random.default_rng(identity["audit_seed"])
        self.generator = CandidateGenerator(model, task, np.random.default_rng(identity["candidate_seed"]),
                                            config.get("candidates", {})) if model is not None else None
        if self.finite:
            from .synthetic import FinitePolicy
            self.policy = FinitePolicy(task, finite_tables, finite_prior, method, config, self.policy_rng)
        elif native is None:
            from methods.joint_acquisition import METHODS as JOINT_METHODS, MODEL_KINDS
            if method in JOINT_METHODS:
                if model is None or model.metadata.get("model_kind") not in MODEL_KINDS:
                    raise ValueError("Joint acquisition requires a frozen joint reconstructor")
                from methods.joint_acquisition.policy import JointPolicy
                self.policy = JointPolicy(model, method, config.get("policy", {}), self.policy_rng)
            else:
                self.policy = SharedModelPolicy(method, config.get("policy", {}), self.policy_rng)
            self.policy.reset(task.public_view(), self.oracle.state())
        else:
            self.policy = None
        if policy_override is not None:
            self.policy = policy_override
        self.phase, self.pending = "loop", None
        self.active_operation="initialization"
        self.iteration, self.model_version = 0, 0
        self.native_stage = 0
        self.prediction, self.certificate = None, None
        self.force_acquire = False
        self.audit_draws, self.audit_hits, self.acquisition_rounds = 0, 0, 0
        self.peak_memory, self.snapshot_count = 0, 0
        self.timings = dict(planner_seconds=0., reconstruction_seconds=0., audit_seconds=0.)
        self.elapsed_before = 0.
        self.start = time.monotonic()
        self.solver_status = None
        self.root_diagnostics = {}
        self.status, self.reason = None, None
        self._exception_log = ""
        self.error_log = None
        self.failure_phase, self.oom = None, False
        self.checkpoint_path = self.directory/"checkpoint.npz"
        if self.checkpoint_path.exists() and config.get("resume", False):
            self._restore()
        else:
            self.journal.append("start", dict(run_id=identity["run_id"], task_hash=task.hash,
                                             config_hash=identity["config_hash"],state_hash=self.oracle.visible_state_hash))
            self.phase = "initial"
            self._save()
    def _saved(self):
        return dict(run_id=self.identity["run_id"], task_hash=self.task.hash, phase=self.phase,
                    pending=self.pending, oracle=self.oracle.snapshot(), journal_cursor=self.journal.cursor,
                    policy=None if self.policy is None else self.policy.snapshot(),
                    generator=None if self.generator is None else self.generator.snapshot(),
                    audit_rng=self.audit_rng.bit_generator.state, policy_rng=self.policy_rng.bit_generator.state,
                    iteration=self.iteration, native_stage=self.native_stage, model_version=self.model_version, prediction=self.prediction,
                    force_acquire=self.force_acquire, audit_draws=self.audit_draws, audit_hits=self.audit_hits,
                    acquisition_rounds=self.acquisition_rounds, peak_memory=self.peak_memory,
                    snapshot_count=self.snapshot_count, timings=self.timings,
                    elapsed=self.elapsed_before+time.monotonic()-self.start, root_diagnostics=self.root_diagnostics,
                    solver_status=self.solver_status, status=None if self.status is None else self.status.value,
                    reason=self.reason, certificate=None if self.certificate is None else asdict(self.certificate))
    def _save(self):
        save_checkpoint(self.checkpoint_path, self._saved())
    def _restore(self):
        saved = load_checkpoint(self.checkpoint_path)
        if saved["run_id"] != self.identity["run_id"] or saved["task_hash"] != self.task.hash:
            raise ValueError("Resume refused: run or task identity changed")
        self.oracle.restore(saved["oracle"])
        self.journal.cursor = saved["journal_cursor"]
        if self.journal.cursor > len(self.journal.events):
            raise ValueError("Checkpoint is ahead of its durable journal")
        if self.policy is not None:
            self.policy.restore(saved["policy"])
        if self.generator is not None:
            self.generator.restore(saved["generator"])
        self.audit_rng.bit_generator.state = saved["audit_rng"]
        self.policy_rng.bit_generator.state = saved["policy_rng"]
        for key in ("phase", "pending", "iteration", "native_stage", "model_version", "prediction", "force_acquire", "audit_draws", "audit_hits", "acquisition_rounds", "peak_memory", "snapshot_count", "timings", "root_diagnostics", "solver_status"):
            setattr(self, key, saved[key])
        self.elapsed_before = saved["elapsed"]
        self.status = None if saved.get("status") is None else StopStatus(saved["status"])
        self.reason = saved.get("reason")
        self.certificate = None if saved.get("certificate") is None else Certificate(**saved["certificate"])
    def _record_timing(self,phase,seconds):
        entry=dict(phase=phase,seconds=float(seconds),iteration=self.iteration,model_version=self.model_version,
                   event_cursor=self.journal.cursor,replayed_work=self.journal.cursor<len(self.journal.events))
        with (self.directory/"timings.jsonl").open("a",encoding="utf-8",newline="\n") as f:
            f.write(json.dumps(entry,sort_keys=True)+"\n")
            f.flush()
    def _resources(self):
        rss = psutil.Process().memory_info().rss
        self.peak_memory = max(self.peak_memory, rss)
        limit = self.config.get("execution", {}).get("memory_mb")
        if limit and rss > limit*1024**2:
            raise MemoryError("Declared task resident-memory limit exceeded")
        timeout = self.config.get("execution", {}).get("task_seconds", 3600.)
        if self.elapsed_before+time.monotonic()-self.start > timeout:
            raise ResourceLimit("Declared task wall-clock limit exceeded")
    def _snapshot(self):
        if self.prediction is None:
            return
        state = self.oracle.state()
        prediction = deliver(self.prediction, state, self.task)
        directory = self.directory/"snapshots"; directory.mkdir(exist_ok=True)
        name = f"{self.snapshot_count:07d}.npz"
        path = directory/name
        # A snapshot is committed before its event; replay uses the same sequence number.
        with path.open("wb") as f:
            np.savez_compressed(f, prediction=prediction, observed_values=state.values,
                                purchased=state.purchased, cost=np.array(state.cost_total), version=np.array(state.version))
        self.journal.append("snapshot", dict(file="snapshots/"+name, prediction_hash=array_hash(prediction),
                                             state_hash=state.hash, model_version=self.model_version))
        self.snapshot_count += 1
    def _begin_action(self, action, decision=None):
        self.pending = dict(kind=action.kind, units=list(action.units), purpose=action.purpose, reason=action.reason, decision=decision)
        self.phase = "pending_action"
        self._save()
    def _native_reconstruction(self,tile,prediction,metadata):
        directory=self.directory/"native_rounds";directory.mkdir(exist_ok=True)
        name=f"stage_{self.iteration:05d}_tile_{tile:06d}_round_{metadata.get('stage',metadata.get('streaming_updates',0)):04d}.npz"
        with (directory/name).open("wb") as f:
            np.savez_compressed(f,prediction=prediction)
        self.journal.append("native_reconstruction",dict(tile=tile,file="native_rounds/"+name,
                           prediction_hash=array_hash(prediction),metadata=metadata))
    def _execute_pending(self):
        pending = self.pending
        if pending.get("decision") is not None:
            self.journal.append("decision", pending["decision"])
            self._snapshot()
        if pending["kind"] == "acquire":
            self.active_operation="acquisition"
            if pending["purpose"]!="acquisition": raise ValueError("Policy acquisition cannot relabel initial or audit payments")
            result = self.oracle.acquire(np.asarray(pending["units"], int), pending["purpose"])
            if self.policy is not None:
                self.policy.observe(result)
            self.acquisition_rounds += 1
            self.force_acquire = False
        elif pending["kind"] == "freeze_for_audit":
            self.active_operation="audit"
            supported = self.task.bounds is not None or self.task.quality_contract.loss == "exceedance"
            verifier_config = self.config.get("verifier", {})
            enabled = verifier_config.get("enabled", True) and self.method != "no_audit"
            if not supported or not enabled:
                if self.task.quality_contract.strict:
                    raise ValueError("Strict suite cannot degrade to an estimated-only stop")
                self.status, self.reason = StopStatus.QUALITY_ESTIMATED, "model_compatible; no applicable statistical certificate"
            else:
                begin = time.perf_counter()
                frozen = deliver(self.prediction, self.oracle.state(), self.task)
                self.journal.append("freeze", dict(model_version=self.model_version, prediction_hash=array_hash(frozen),
                                                   contract_hash=self.task.quality_contract.hash,state_hash=self.oracle.visible_state_hash))
                verifier = FrozenVerifier(self.task, frozen, self.oracle.state(), self.model_version,
                                          self.audit_rng, verifier_config.get("design", "sequential"),
                                          verifier_config.get("allocation", "round_robin"))
                budget = self.oracle.remaining_budget*float(verifier_config.get("budget_share", 1.))
                outcome = verifier.run(self.oracle, int(verifier_config.get("max_draws", 4096)), budget, self.journal)
                self.audit_draws += outcome["draws"]; self.audit_hits += outcome["cache_hits"]
                duration=time.perf_counter()-begin
                self.timings["audit_seconds"] += duration
                self._record_timing("audit_seconds",duration)
                self.prediction = outcome["prediction"]
                self.journal.append("audit_end", dict(status=outcome["status"], upper_bounds=outcome["upper_bounds"],
                        draws=outcome["draws"], alpha_allocated=outcome["alpha_allocated"], state_hash=self.oracle.state().hash))
                if outcome["status"] == "certified":
                    self.certificate = outcome["certificate"]
                    self.certificate.validate(self.task, self.prediction, self.oracle.state(), self.model_version)
                    self.status, self.reason = StopStatus.CERTIFIED, "independent frozen-output certificate"
                elif outcome["status"] == "fully_observed":
                    self.status, self.reason = StopStatus.FULLY_OBSERVED, "every target entry paid and written back"
                else:
                    self.force_acquire = True
                self._snapshot()
        elif pending["kind"] == "abstain":
            self.status, self.reason = StopStatus.MODEL_MISMATCH, pending["reason"]
        else:
            self.status, self.reason = StopStatus.BUDGET_EXHAUSTED, pending["reason"]
        self.pending, self.phase = None, "loop"
        self.iteration += 1
        self._save()
    def run(self):
        from .contracts import Action
        try:
            while self.status is None:
                self._resources()
                if self.phase == "initial":
                    self.active_operation="initial_purchase"
                    if self.task.initial_units:
                        self.oracle.acquire(np.asarray(self.task.initial_units, int), "initial")
                    self.phase = "loop"; self._save()
                if self.phase == "pending_action":
                    self._execute_pending(); continue
                if self.phase == "pending_native":
                    self.active_operation="native_selection_and_reconstruction"
                    rate = self.pending["rate"]
                    # Native stochastic engines are reseeded for this explicit task-stage.
                    stage_seed = seed_for(self.identity["policy_seed"], rate) % (2**31)
                    np.random.seed(stage_seed)
                    try:
                        import torch
                        torch.manual_seed(stage_seed)
                    except ImportError:
                        pass
                    if self.method == "sgp_aipp":
                        self.native.module.engine.tf.random.set_seed(stage_seed)
                    native_start=time.perf_counter()
                    p, diagnostics = self.native.execute_stage(self.task, self.oracle, rate, self.policy_rng,
                        lambda row: self.journal.append("native_round", row),self._native_reconstruction)
                    self._record_timing("native_reconstruction_and_selection_seconds",time.perf_counter()-native_start)
                    self.prediction = deliver(p, self.oracle.state(), self.task)
                    self.model_version += 1
                    self.acquisition_rounds += len(diagnostics["rounds"])
                    self.solver_status = diagnostics.get("capabilities", {}).get("implementation_label")
                    self._snapshot()
                    self.pending, self.phase = None, "loop"
                    self.iteration += 1; self.native_stage+=1
                    if self.config.get("mode") == "fixed_quality":
                        if self.generator is None:
                            raise ValueError("Native Q protocol requires a frozen shared candidate stopper checkpoint")
                        _,tables,information=self.generator.update(self.oracle.state())
                        error=np.abs(tables-self.prediction)/self.task.scales
                        if self.task.quality_contract.loss=="exceedance":
                            error=(error>self.task.quality_contract.tolerance).astype(float)
                        gamma=max(float(error[:,g.entries].mean(axis=1).max())/g.epsilon for g in self.task.quality_contract.groups)
                        self.journal.append("native_quality_estimate",dict(gamma=gamma,state_hash=self.oracle.visible_state_hash,
                                           candidate_metadata=information,prediction_hash=array_hash(self.prediction)))
                        if gamma<=1.+1e-8:
                            self._begin_action(Action("freeze_for_audit", reason="native_output_passes_shared_candidate_stopper"))
                        else:
                            # A native stage is consumed whether or not it triggers an audit.
                            self.iteration+=1
                            self._save()
                    else:
                        self._save()
                    continue
                state = self.oracle.state()
                if state.purchased.all():
                    self.prediction = state.values.copy()
                    self.status, self.reason = StopStatus.FULLY_OBSERVED, "all acquisition units observed"
                    break
                if self.native is not None:
                    stages = sorted(float(v) for v in self.config.get("native_stages", [.2, .4, .6]))
                    used = self.native_stage
                    if used >= len(stages):
                        self.status, self.reason = StopStatus.BUDGET_EXHAUSTED, "all predeclared native stages completed"
                        break
                    self.pending, self.phase = dict(rate=stages[used]), "pending_native"
                    self._save(); continue
                budget_terminal = (not self.finite and self.config.get("mode") == "fixed_budget"
                    and not np.any(~state.purchased &
                                   (self.task.unit_costs <= self.oracle.remaining_budget + 1e-9)))
                start = time.perf_counter()
                self.active_operation="terminal_reconstruction" if budget_terminal else "candidate_generation"
                try:
                    if self.finite:
                        tables, candidate_metadata = self.policy.condition(state)
                        prediction = None
                    elif budget_terminal:
                        # No more decisions can be made. Reconstruct from the final
                        # paid state without testing compatibility with the previous
                        # round's candidates. Keep the policy's usual reconstruction
                        # below: shared-model policies need its feasibility output,
                        # while JAR uses its learned decoder. The generator RNG is
                        # checkpointed, so this fresh terminal draw is replayable.
                        generator = self.generator
                        prediction, tables = generator.model.predict_and_sample(
                            self.task, state, int(generator.config.get("count", 32)),
                            generator.rng, generator.config.get("reconstructor"))
                        candidate_metadata = dict(terminal_reconstruction=True,
                            compatibility_check="skipped_no_affordable_unpurchased_unit",
                            regenerations=generator.regenerations,
                            assumptions=generator.assumptions)
                    else:
                        prediction, tables, candidate_metadata = self.generator.update(state)
                finally:
                    duration=time.perf_counter()-start
                    self.timings["reconstruction_seconds"] += duration
                    self._record_timing("reconstruction_seconds",duration)
                self.model_version += 1
                start = time.perf_counter()
                mode = "fixed_budget" if self.force_acquire else self.config.get("mode", "fixed_quality")
                self.active_operation="planning"
                try:
                    action = self.policy.next_action(state, self.oracle.remaining_budget, tables, mode)
                finally:
                    duration=time.perf_counter()-start
                    self.timings["planner_seconds"] += duration
                    self._record_timing("planner_seconds",duration)
                for phase,seconds in getattr(self.policy,"last_timings",{}).items(): self._record_timing(phase,seconds)
                self.prediction = deliver(self.policy.prediction, state, self.task)
                self.solver_status = self.policy.metadata.get("status", "heuristic")
                if not self.root_diagnostics:
                    self.root_diagnostics = dict(self.policy.metadata)
                decision = dict(action=asdict(action), state_hash=state.hash,
                    model_version=self.model_version, candidate_metadata=candidate_metadata,
                    diagnostics=self.policy.metadata, prediction_hash=array_hash(self.prediction))
                self._begin_action(action, decision)
            if self.prediction is not None:
                self.prediction = deliver(self.prediction, self.oracle.state(), self.task)
            self.phase = "finalization"
            self._save()
            self._snapshot()
            self.journal.append("terminal", dict(status=self.status.value, reason=self.reason,
                                                 state_hash=self.oracle.state().hash))
            self.journal.finish_replay()
        except CandidateMismatch as exc:
            self.status, self.reason = StopStatus.MODEL_MISMATCH, str(exc)
            self.failure_phase = self.active_operation
            self._exception_log = traceback.format_exc()
        except BudgetExceeded as exc:
            self.status, self.reason = StopStatus.BUDGET_EXHAUSTED, str(exc)
            self.failure_phase = self.active_operation
            self._exception_log = traceback.format_exc()
        except (ResourceLimit, TimeoutError) as exc:
            self.status, self.reason = StopStatus.TIMEOUT, str(exc)
            self.failure_phase = self.active_operation
            self._exception_log = traceback.format_exc()
        except MemoryError as exc:
            self.status, self.reason, self.oom = StopStatus.INVALID_RUN, str(exc), True
            self.failure_phase = self.active_operation
            self._exception_log = traceback.format_exc()
        except FloatingPointError as exc:
            self.status, self.reason = StopStatus.NUMERICAL_ERROR, str(exc)
            self.failure_phase = self.active_operation
            self._exception_log = traceback.format_exc()
        except Exception as exc:
            self.status, self.reason = StopStatus.INVALID_RUN, f"{type(exc).__name__}: {exc}"
            self.failure_phase = self.active_operation
            self._exception_log = traceback.format_exc()
        if self.failure_phase is not None:
            self.error_log = str(self.directory/"error.log")
            (self.directory/"error.log").write_text(self._exception_log+"\n"+str(self.reason), encoding="utf-8")
            self.journal.append("failure", dict(status=self.status.value, reason=self.reason,
                                                phase=self.failure_phase, state_hash=self.oracle.state().hash))
        return self.finalize()
    def finalize(self):
        state = self.oracle.state()
        task = self.task
        artifact_hashes = {}
        if self.prediction is not None:
            self.prediction = deliver(self.prediction, state, task)
            source = np.ones(task.n_entries, np.uint8)
            codes = {"initial": 2, "acquisition": 3, "audit": 4}
            for receipt in self.oracle.ledger:
                source[task.unit_of_entry == receipt["unit"]] = codes[receipt["purpose"]]
            values = np.full(np.prod(task.shape), np.nan)
            origins = np.zeros(np.prod(task.shape), np.uint8)
            values[task.target_ids], origins[task.target_ids] = self.prediction, source
            with (self.directory/"delivery.npz").open("wb") as f:
                np.savez_compressed(f, values=values.reshape(task.shape), provenance=origins.reshape(task.shape),
                                    target_ids=task.target_ids, target_prediction=self.prediction,
                                    model_version=np.array(self.model_version))
            artifact_hashes["delivery.npz"] = file_hash(self.directory/"delivery.npz")
        if self.certificate is not None:
            atomic_json(self.directory/"certificate.json", asdict(self.certificate))
            artifact_hashes["certificate.json"] = file_hash(self.directory/"certificate.json")
        atomic_json(self.directory/"ledger.json", dict(payments=self.oracle.ledger, uses=self.oracle.uses,
                                                      costs=self.oracle.costs_by_purpose()))
        artifact_hashes["ledger.json"] = file_hash(self.directory/"ledger.json")
        row = {k:None for k in REQUIRED}
        row.update(self.identity)
        row.update(schema=SCHEMA, measurement_kind=self.config.get("measurement_kind", "measured"),
                   dataset=task.dataset, task_id=task.task_id, method=self.method,
                   implementation_label=getattr(self.policy, "implementation_label", "reference-core direct-observation port"),
                   data_release=task.dataset_release, protocol_version=task.protocol_version,
                   target_hash=array_hash(task.target_ids), unit_map_hash=array_hash(task.unit_of_entry),
                   group_hash=task.quality_contract.hash, thresholds={g.name:g.epsilon for g in task.quality_contract.groups},
                   normalization_hash=task.public_metadata.get("normalization_hash"), cost_model=task.public_metadata.get("cost_model", "unit"),
                   budget_cap=task.budget_cap, loss_assumptions=dict(loss=task.quality_contract.loss, known_bounds=task.bounds,
                         candidate_model="deterministic_exact" if self.finite else "continuous_conditioned_heuristic"),
                   alpha=task.quality_contract.alpha, cost_total=state.cost_total, cost_full=task.cost_full,
                   unique_units=int(state.purchased.sum()), returned_entries=int(state.mask.sum()),target_entries=task.n_entries,
                   stop_status=self.status.value, stop_reason=self.reason,
                   prediction_hash=None if self.prediction is None else array_hash(self.prediction),
                   model_version=self.model_version, certificate_version=None if self.certificate is None else self.certificate.model_version,
                   acquisition_rounds=self.acquisition_rounds, audit_draws=self.audit_draws, audit_cache_hits=self.audit_hits,
                   end_to_end_seconds=self.elapsed_before+time.monotonic()-self.start,
                   peak_memory=self.peak_memory, timeout=self.status==StopStatus.TIMEOUT, oom=self.oom,
                   solver_status=self.solver_status, budget_remaining=self.oracle.remaining_budget,
                   failure_phase=self.failure_phase, error_log_path=self.error_log,
                   quality_level=self.config.get("quality_level"), budget_fraction=self.config.get("budget_fraction",task.budget_cap/task.cost_full),
                   budget_fraction_actual=task.budget_cap/task.cost_full,
                   mode=self.config.get("mode"),contract_scope="grouped" if len(task.quality_contract.groups)>1 else "global", reconstructor=self.config.get("reconstructor", "finite"),
                   variant_id=self.config.get("variant_id", "base"), loss=task.quality_contract.loss,
                   independent_unit=self.identity.get("independent_unit"),
                   artifact_hashes=artifact_hashes, root_diagnostics=self.root_diagnostics)
        if self.finite: row["candidate_count"]=self.finite_count
        row.update(self.oracle.costs_by_purpose()); row.update(self.timings)
        row["cost_audit_share"]=row["cost_audit"]/row["cost_total"] if row["cost_total"]>0. else None
        row["audit_cache_hit_rate"]=self.audit_hits/self.audit_draws if self.audit_draws else None
        timing_file=self.directory/"timings.jsonl"
        if timing_file.exists():
            timings=[json.loads(line) for line in timing_file.read_text(encoding="utf-8").splitlines()]
            for phase in sorted({t["phase"] for t in timings}|{"planner_seconds","reconstruction_seconds","audit_seconds","native_reconstruction_and_selection_seconds"}):
                samples=[t["seconds"] for t in timings if t["phase"]==phase]
                row[phase]=float(sum(samples))
                row[phase+"_median"]=float(np.median(samples)) if samples else None
                row[phase+"_p95"]=float(np.quantile(samples,.95)) if samples else None
            artifact_hashes["timings.jsonl"]=file_hash(timing_file)
        atomic_json(self.directory/"run.json", row)
        return row
