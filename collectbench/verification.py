from __future__ import annotations
from dataclasses import dataclass
import math
import numpy as np
from .quality import deliver
from .oracle import BudgetExceeded
from .utils import array_hash, digest

@dataclass(frozen=True)
class Certificate:
    model_version: int
    contract_hash: str
    frozen_hash: str
    prediction_hash: str
    observed_hash: str
    alpha_allocated: float
    upper_bounds: dict
    draws: int
    kind: str
    @property
    def hash(self):
        return digest(self.__dict__)
    def validate(self, task, prediction, state, model_version):
        if self.contract_hash != task.quality_contract.hash or self.model_version != model_version:
            raise ValueError("Certificate belongs to another output/contract version")
        if self.prediction_hash != array_hash(deliver(prediction, state, task)) or self.observed_hash != state.hash:
            raise ValueError("Certificate is stale after output or observations changed")
        if any(self.upper_bounds[g.name] > g.epsilon + 1e-12 for g in task.quality_contract.groups):
            raise ValueError("Certificate does not meet every quality group")
        return True

class FrozenVerifier:
    """Uniform entry sampling with replacement on each frozen residual group.

    At output version v>=1, allocate alpha/[v(v+1)]. Across G groups and
    sequential looks n use delta=alpha_v/[G n(n+1)]. Hoeffding plus a union
    bound controls any false certificate, conditional on arbitrary past data.
    Exact paid losses are subtracted from the bound after deterministic writeback.
    New purchases only overwrite the frozen prediction; there is no refitting
    in this session. A sampled loss is computed against the pre-overwrite value.
    """
    def __init__(self, task, prediction, initial_state, version, rng, kind="sequential", allocation="round_robin"):
        if version < 1 or kind not in ("sequential", "fixed"):
            raise ValueError("Invalid verifier version or design")
        self.task, self.rng, self.version = task, rng, version
        self.kind, self.allocation = kind, allocation
        self.frozen = deliver(prediction, initial_state, task)
        self.alpha = task.quality_contract.alpha / (version * (version + 1))
        if task.quality_contract.loss == "nmae" and task.bounds is None:
            raise ValueError("No finite, deployment-valid bound for MAE")
        self.residual = [g.entries[~initial_state.mask[g.entries]] for g in task.quality_contract.groups]
        self.counts = np.zeros(len(self.residual), dtype=int)
        self.seen=initial_state.mask.copy()
        self.removed=np.zeros(len(self.residual))
        self.removed_compensation=np.zeros(len(self.residual))
        self.group_sorted=[np.sort(g.entries) for g in task.quality_contract.groups]
        self.sums = np.zeros(len(self.residual))
        self.total_draws = 0
        self.cache_hits = 0
        self.bounds = []
        for ids in self.residual:
            if not len(ids):
                self.bounds.append(0.)
            elif task.quality_contract.loss == "exceedance":
                self.bounds.append(1.)
            else:
                lo, hi = task.bounds
                maximum = np.maximum(np.abs(self.frozen[ids] - lo), np.abs(hi - self.frozen[ids])) / task.scales[ids]
                self.bounds.append(float(maximum.max()))
    def upper_bounds(self, fixed_draws=None):
        result = {}
        groups = self.task.quality_contract.groups
        for j, (g, ids, bound) in enumerate(zip(groups, self.residual, self.bounds)):
            n = int(self.counts[j])
            if not len(ids):
                upper = 0.
            elif n == 0:
                upper = bound
            else:
                if self.kind == "fixed":
                    # Fixed-time intervals are inspected only at the specified design size.
                    if fixed_draws is None or self.total_draws < fixed_draws:
                        upper = bound
                        result[g.name] = max(0.,len(ids) / len(g.entries) * upper-self.removed[j]/len(g.entries))
                        continue
                    delta = self.alpha / len(groups)
                else:
                    delta = self.alpha / (len(groups) * n * (n + 1))
                upper = min(bound, self.sums[j] / n + bound * math.sqrt(math.log(1. / delta) / (2. * n)))
            result[g.name] = max(0.,len(ids) / len(g.entries) * upper-self.removed[j]/len(g.entries))
        return result
    def run(self, oracle, max_draws=4096, cost_cap=None, journal=None):
        if max_draws < 1:
            raise ValueError("Positive draw limit required")
        begin_cost = oracle.cost_total
        status = "inconclusive"
        for _ in range(max_draws):
            upper = self.upper_bounds(max_draws)
            unresolved = [j for j, g in enumerate(self.task.quality_contract.groups)
                          if upper[g.name] > g.epsilon]
            if not unresolved:
                status = "certified"
                break
            if oracle.fully_observed:
                status = "fully_observed"
                break
            if self.allocation == "cost_aware" and self.kind == "sequential":
                def priority(j):
                    g = self.task.quality_contract.groups[j]
                    mean_cost = np.mean(self.task.unit_costs[self.task.unit_of_entry[self.residual[j]]])
                    return (upper[g.name] / g.epsilon) / max(1., self.counts[j]) / mean_cost
                j = max(unresolved, key=priority)
            else:
                j = min(unresolved, key=lambda k: (self.counts[k], k))
            # The draw is never rejected in favour of a cheaper unit.
            entry = int(self.rng.choice(self.residual[j]))
            unit = int(self.task.unit_of_entry[entry])
            cached = oracle.is_purchased(unit)
            incremental = 0. if cached else float(self.task.unit_costs[unit])
            if cost_cap is not None and oracle.cost_total - begin_cost + incremental > cost_cap + 1e-9:
                status = "audit_budget_exhausted"
                break
            try:
                receipt=oracle.acquire(np.array([unit], dtype=int), "audit")
            except BudgetExceeded:
                status = "budget_exhausted"
                break
            returned=np.asarray(receipt["entry_ids"],int)
            new_entries=returned[~self.seen[returned]]
            if len(new_entries):
                readings=oracle.cached_values(new_entries)
                paid_losses=np.abs(self.frozen[new_entries]-readings)/self.task.scales[new_entries]
                if self.task.quality_contract.loss=="exceedance":
                    paid_losses=(paid_losses>self.task.quality_contract.tolerance).astype(float)
                for group_id,indices in enumerate(self.group_sorted):
                    locations=np.searchsorted(indices,new_entries)
                    valid=locations<len(indices)
                    membership=np.zeros(len(new_entries),bool)
                    membership[valid]=indices[locations[valid]]==new_entries[valid]
                    increment=float(paid_losses[membership].sum())-self.removed_compensation[group_id]
                    following=self.removed[group_id]+increment
                    self.removed_compensation[group_id]=(following-self.removed[group_id])-increment
                    self.removed[group_id]=following
                self.seen[new_entries]=True
            truth = float(oracle.cached_values(np.array([entry]))[0])
            error = abs(self.frozen[entry] - truth) / self.task.scales[entry]
            loss = float(error > self.task.quality_contract.tolerance) if self.task.quality_contract.loss == "exceedance" else float(error)
            if loss > self.bounds[j] + 1e-9:
                raise ValueError("Observed loss violates declared statistical bound")
            self.counts[j] += 1
            self.sums[j] += loss
            self.total_draws += 1
            self.cache_hits += int(cached)
            if journal:
                journal.append("audit_draw", dict(version=self.version, group=j, entry=entry, unit=unit,
                               loss=loss, cached=cached, draw=self.total_draws, state_hash=oracle.visible_state_hash))
        state = oracle.state()
        prediction = deliver(self.frozen, state, self.task)
        upper = self.upper_bounds(max_draws)
        if state.purchased.all():
            status = "fully_observed"
        elif all(upper[g.name] <= g.epsilon for g in self.task.quality_contract.groups):
            status = "certified"
        certificate = None
        if status == "certified":
            certificate = Certificate(self.version, self.task.quality_contract.hash,
                                      array_hash(self.frozen), array_hash(prediction), state.hash,
                                      self.alpha, upper, self.total_draws,
                                      "uniform_with_replacement_hoeffding_" + self.kind)
        return dict(status=status, prediction=prediction, certificate=certificate, upper_bounds=upper,
                    draws=self.total_draws, cache_hits=self.cache_hits, alpha_allocated=self.alpha)
