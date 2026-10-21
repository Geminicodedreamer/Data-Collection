from __future__ import annotations
import math
import threading
import numpy as np
from .contracts import ObservedState
from .utils import array_hash, digest

class BudgetExceeded(RuntimeError):
    pass

class ObservationOracle:
    """Only executor and verifier hold this object; policies get copied observations.

    A whole batch is checked before any new reading is released. Repeated requests
    are idempotent. The journal contains only paid readings and public metadata.
    """
    def __init__(self, task, hidden_reference, journal=None):
        ref = np.array(hidden_reference, dtype=float, copy=True).reshape(-1)
        if ref.shape != (task.n_entries,) or not np.all(np.isfinite(ref)):
            raise ValueError("Reference must be finite on the fixed target")
        if task.bounds is not None and (np.any(ref < task.bounds[0]) or np.any(ref > task.bounds[1])):
            raise ValueError("Reference violates the declared known domain")
        self.__reference = ref
        self.task = task
        self.__values = np.full(task.n_entries, np.nan)
        self.__purchased = np.zeros(task.n_units, bool)
        self.__ledger = []
        self.__uses = []
        self.__version = 0
        self.__spent, self.__compensation = 0., 0.
        self.__count = 0
        self.__token = digest([task.hash, "empty_observation_state"])
        self.__journal = journal
        self.__lock = threading.RLock()
    @property
    def cost_total(self):
        return self.__spent
    @property
    def remaining_budget(self):
        return max(0., self.task.budget_cap - self.cost_total)
    @property
    def ledger(self):
        return [dict(r) for r in self.__ledger]
    @property
    def uses(self):
        return [dict(r) for r in self.__uses]
    def state(self):
        return ObservedState(self.__values, self.__purchased, self.cost_total, self.__version, self.__token)
    @property
    def visible_state_hash(self):
        return self.__token
    @property
    def fully_observed(self):
        return self.__count == self.task.n_units
    def is_purchased(self, unit):
        return bool(self.__purchased[unit])
    def cached_values(self, entries):
        ids = np.asarray(entries, int)
        if np.any(ids<0) or np.any(ids>=self.task.n_entries) or not np.isfinite(self.__values[ids]).all():
            raise ValueError("Attempt to read an unpaid entry from the cache")
        return self.__values[ids].copy()
    def acquire(self, units, purpose="acquisition"):
        if purpose not in ("initial", "acquisition", "audit"):
            raise ValueError("Unknown purchase purpose")
        raw = np.asarray(units)
        if raw.ndim != 1 or (raw.size and (not np.issubdtype(raw.dtype, np.integer))):
            raise ValueError("Purchase IDs must be a one dimensional integer array")
        ids = raw.astype(np.int64)
        if np.any(ids < 0) or np.any(ids >= self.task.n_units):
            raise ValueError("Unit outside the eligible purchase set")
        unique = np.unique(ids)
        with self.__lock:
            new = unique[~self.__purchased[unique]]
            charge = math.fsum(self.task.unit_costs[new].tolist())
            if charge > self.remaining_budget + 1e-9:
                raise BudgetExceeded("Atomic purchase would exceed the total cost cap")
            entries = np.sort(np.concatenate([self.task.entries_for(int(u)) for u in unique])) if len(unique) else np.empty(0, int)
            returned = self.__reference[entries].copy()
            receipt = dict(units=ids.tolist(), new_units=new.tolist(), purpose=purpose,
                           cost=charge, entry_ids=entries.tolist(), values=returned.tolist())
            # Durable write ahead of state mutation; resumed execution replays this receipt.
            if self.__journal is not None:
                self.__journal.append("purchase", dict(receipt,state_hash=digest([self.__token,receipt])))
            for unit in new:
                self.__ledger.append(dict(unit=int(unit), cost=float(self.task.unit_costs[unit]),
                                          purpose=purpose, transaction=self.__version))
            self.__uses.append(dict(units=ids.tolist(), purpose=purpose, transaction=self.__version))
            self.__purchased[new] = True
            self.__values[entries] = returned
            self.__version += 1
            increment = charge - self.__compensation
            following = self.__spent + increment
            self.__compensation = (following-self.__spent)-increment
            self.__spent = following
            self.__count += len(new)
            self.__token = digest([self.__token, receipt])
            return dict(receipt, state_hash=self.__token)
    def snapshot(self):
        state = self.state()
        return dict(task_hash=self.task.hash, values=np.where(state.mask, state.values, 0.),
                    observed=state.mask, purchased=state.purchased, ledger=self.ledger,
                    uses=self.uses, version=self.__version, state_token=self.__token,
                    spent=self.__spent, compensation=self.__compensation)
    def restore(self, snapshot):
        if snapshot["task_hash"] != self.task.hash:
            raise ValueError("Task hash changed across restart")
        bought = np.asarray(snapshot["purchased"], bool)
        mask = np.asarray(snapshot["observed"], bool)
        values = np.asarray(snapshot["values"], float)
        expected = bought[self.task.unit_of_entry]
        if not np.array_equal(mask, expected) or not np.array_equal(values[mask], self.__reference[mask]):
            raise ValueError("Saved observations are inconsistent")
        ledger = snapshot["ledger"]
        if len({r["unit"] for r in ledger}) != len(ledger) or {r["unit"] for r in ledger} != set(np.flatnonzero(bought)):
            raise ValueError("Duplicate or missing saved payment")
        if any(r["cost"] != self.task.unit_costs[r["unit"]] for r in ledger):
            raise ValueError("Saved costs changed")
        if math.fsum(r["cost"] for r in ledger) > self.task.budget_cap + 1e-9:
            raise ValueError("Saved payments exceed cap")
        self.__purchased = bought.copy()
        self.__values = np.where(mask, values, np.nan)
        self.__ledger = [dict(r) for r in ledger]
        self.__uses = [dict(r) for r in snapshot["uses"]]
        self.__version = int(snapshot["version"])
        if abs(math.fsum(r["cost"] for r in ledger)-snapshot["spent"])>1e-7:
            raise ValueError("Saved compensated sum differs from the payment ledger")
        self.__spent = float(snapshot["spent"])
        self.__compensation = float(snapshot["compensation"])
        self.__count = int(bought.sum())
        seen = set()
        token = digest([self.task.hash, "empty_observation_state"])
        for use in self.__uses:
            unique = np.unique(use["units"]).astype(int)
            new = np.array([u for u in unique if u not in seen], int)
            ids = np.sort(np.concatenate([self.task.entries_for(int(u)) for u in unique])) if len(unique) else np.empty(0, int)
            receipt = dict(units=use["units"],new_units=new.tolist(),purpose=use["purpose"],
                           cost=math.fsum(self.task.unit_costs[new].tolist()),entry_ids=ids.tolist(),
                           values=self.__values[ids].tolist())
            token = digest([token,receipt]); seen.update(unique.tolist())
        if token != snapshot["state_token"] or len(self.__uses)!=self.__version:
            raise ValueError("Saved transaction state hash differs from its paid journal")
        self.__token = token
    def costs_by_purpose(self):
        return {f"cost_{p}": math.fsum(r["cost"] for r in self.__ledger if r["purpose"] == p)
                for p in ("initial", "acquisition", "audit")}
