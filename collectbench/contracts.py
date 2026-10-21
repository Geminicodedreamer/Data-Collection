from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from types import MappingProxyType
from typing import Mapping
from functools import cached_property
import numpy as np
from .utils import digest, array_hash, readonly

class StopStatus(str, Enum):
    QUALITY_ESTIMATED = "quality_estimated"
    CERTIFIED = "certified"
    FULLY_OBSERVED = "fully_observed"
    BUDGET_EXHAUSTED = "budget_exhausted"
    MODEL_MISMATCH = "model_mismatch"
    TIMEOUT = "timeout"
    NUMERICAL_ERROR = "numerical_error"
    INVALID_RUN = "invalid_run"

@dataclass(frozen=True)
class AcquisitionUnit:
    unit_id: int
    entry_ids: tuple[int, ...]
    cost: float

@dataclass(frozen=True)
class QualityGroup:
    name: str
    entries: np.ndarray
    epsilon: float
    def __post_init__(self):
        ids = readonly(self.entries, np.int64)
        if len(ids) == 0 or len(np.unique(ids)) != len(ids) or np.any(ids < 0):
            raise ValueError("Quality groups must be nonempty sets of target positions")
        if not np.isfinite(self.epsilon) or self.epsilon <= 0:
            raise ValueError("Quality threshold must be positive and finite")
        object.__setattr__(self, "entries", ids)

@dataclass(frozen=True)
class QualityContract:
    groups: tuple[QualityGroup, ...]
    loss: str = "nmae"
    tolerance: float = 1.0
    alpha: float = .05
    strict: bool = False
    def __post_init__(self):
        if not self.groups or len({g.name for g in self.groups}) != len(self.groups):
            raise ValueError("Unique, nonempty quality groups required")
        if self.loss not in ("nmae", "exceedance") or not 0 < self.alpha < 1:
            raise ValueError("Invalid loss or alpha")
        if not np.isfinite(self.tolerance) or self.tolerance <= 0:
            raise ValueError("Invalid exceedance tolerance")
    @property
    def hash(self):
        return digest(dict(groups=[(g.name, array_hash(g.entries), g.epsilon) for g in self.groups],
                           loss=self.loss, tolerance=self.tolerance, alpha=self.alpha, strict=self.strict))

@dataclass(frozen=True)
class TaskSpec:
    task_id: str
    dataset: str
    dataset_release: str
    shape: tuple[int, ...]
    target_ids: np.ndarray
    unit_of_entry: np.ndarray
    unit_costs: np.ndarray
    columns: np.ndarray
    means: np.ndarray
    scales: np.ndarray
    coordinates: np.ndarray
    quality_contract: QualityContract
    budget_cap: float
    initial_units: tuple[int, ...] = ()
    public_metadata: Mapping = field(default_factory=dict)
    bounds: tuple[float, float] | None = None
    protocol_version: str = "quality-acquisition-v1"
    def __post_init__(self):
        for key, dtype in (("target_ids", int), ("unit_of_entry", int), ("columns", int),
                           ("unit_costs", float), ("means", float), ("scales", float),
                           ("coordinates", float)):
            object.__setattr__(self, key, readonly(getattr(self, key), dtype))
        object.__setattr__(self, "public_metadata", MappingProxyType(dict(self.public_metadata)))
        m, n = len(self.target_ids), len(self.unit_costs)
        if not m or not n or len(np.unique(self.target_ids)) != m:
            raise ValueError("Empty task or duplicate targets")
        if any(len(getattr(self, k)) != m for k in ("unit_of_entry", "columns", "means", "scales")):
            raise ValueError("Target metadata dimensions disagree")
        if np.any(self.target_ids < 0) or np.any(self.target_ids >= np.prod(self.shape)):
            raise ValueError("Targets outside original table")
        if np.any(self.unit_of_entry < 0) or np.any(self.unit_of_entry >= n):
            raise ValueError("Invalid unit mapping")
        if len(np.unique(self.unit_of_entry)) != n:
            raise ValueError("Every purchase unit must return target entries")
        if self.coordinates.shape != (n, 2) or not np.all(np.isfinite(self.coordinates)):
            raise ValueError("Unit coordinates missing")
        if np.any(self.scales <= 0) or not np.all(np.isfinite(self.scales)):
            raise ValueError("Training scales must be positive and finite")
        if not np.all(np.isfinite(self.means)):
            raise ValueError("Training mean is not finite")
        if np.any(self.unit_costs <= 0) or not np.all(np.isfinite(self.unit_costs)):
            raise ValueError("Unit costs must be positive and finite")
        if not np.isfinite(self.budget_cap) or not 0 <= self.budget_cap <= self.cost_full + 1e-8:
            raise ValueError("Budget outside [0,C_full]")
        for g in self.quality_contract.groups:
            if np.any(g.entries >= m):
                raise ValueError("Group outside fixed targets")
        if self.bounds is not None and not (np.isfinite(self.bounds).all() and self.bounds[0] < self.bounds[1]):
            raise ValueError("Invalid known domain")
        if self.quality_contract.strict and self.quality_contract.loss == "nmae" and self.bounds is None:
            raise ValueError("Strict MAE certification needs explicit known domain bounds")
        if any(u < 0 or u >= n for u in self.initial_units):
            raise ValueError("Invalid initial purchase")
        if self.unit_costs[list(set(self.initial_units))].sum() > self.budget_cap + 1e-8:
            raise ValueError("Initial purchase exceeds total budget")
    @property
    def cost_full(self):
        return float(self.unit_costs.sum())
    @property
    def n_entries(self):
        return len(self.target_ids)
    @property
    def n_units(self):
        return len(self.unit_costs)
    @cached_property
    def unit_entry_index(self):
        order = np.argsort(self.unit_of_entry, kind="stable")
        offsets = np.concatenate([[0], np.cumsum(np.bincount(self.unit_of_entry, minlength=self.n_units))])
        return readonly(order, int), readonly(offsets, int)
    def entries_for(self, unit):
        order, offsets = self.unit_entry_index
        return order[offsets[unit]:offsets[unit+1]]
    def public_view(self):
        return self
    @cached_property
    def hash(self):
        return digest(dict(task_id=self.task_id, release=self.dataset_release, target=array_hash(self.target_ids),
                           units=array_hash(self.unit_of_entry), costs=array_hash(self.unit_costs),
                           scales=array_hash(self.scales), means=array_hash(self.means),
                           contract=self.quality_contract.hash, budget=self.budget_cap,
                           initial=self.initial_units, protocol=self.protocol_version,
                           bounds=self.bounds, metadata=dict(self.public_metadata)))

@dataclass(frozen=True)
class ObservedState:
    values: np.ndarray
    purchased: np.ndarray
    cost_total: float
    version: int
    state_token: str | None = None
    def __post_init__(self):
        object.__setattr__(self, "values", readonly(self.values, float))
        object.__setattr__(self, "purchased", readonly(self.purchased, bool))
    @property
    def mask(self):
        return np.isfinite(self.values)
    @property
    def hash(self):
        return self.state_token or digest([array_hash(self.values), array_hash(self.purchased), self.cost_total, self.version])

@dataclass(frozen=True)
class Action:
    kind: str
    units: tuple[int, ...] = ()
    purpose: str = "acquisition"
    reason: str = ""
    def __post_init__(self):
        if self.kind not in ("acquire", "freeze_for_audit", "stop", "abstain"):
            raise ValueError("Unknown policy action")
