"""Lossless observation-unit adapters; selectors never receive reference arrays.

Coordinates describe the index lattice, NOT geographical locations. All windows
are retrospective reconstruction problems. No causal forecasting is implied.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from collections.abc import Iterator
import hashlib
import json
import numpy as np
from .dataset import SparseDataset, ALL_DATASETS

from .paths import default_data_root

DEFAULT_ROOT = default_data_root()

@dataclass(frozen=True)
class Layout:
    dataset: str
    grid_shape: tuple[int, int]
    features: int
    grouped: bool
    observation_unit: str
    geometry: str = "normalized_local_index_lattice"

    @property
    def units(self) -> int:
        return int(np.prod(self.grid_shape))

    def as_dict(self) -> dict:
        return dict(dataset=self.dataset, grid_shape=list(self.grid_shape),
                    features=self.features, grouped=self.grouped,
                    observation_unit=self.observation_unit, geometry=self.geometry)

    @classmethod
    def from_dict(cls, state: dict) -> Layout:
        return cls(**dict(state, grid_shape=tuple(state["grid_shape"])))

@dataclass(frozen=True)
class Problem:
    coordinates: np.ndarray
    eligible: np.ndarray
    grid_shape: tuple[int, int]
    features: int

    @property
    def size(self) -> int:
        return len(self.eligible)

@dataclass
class Tile:
    problem: Problem
    reference: np.ndarray
    entry_valid: np.ndarray
    slices: tuple[slice, slice]
    sample_id: str

@dataclass
class Selection:
    indices: np.ndarray
    prediction: np.ndarray
    metadata: dict

class ObservationOracle:
    """A budgeted measurement API. Reference data is not passed to selectors."""
    def __init__(self, tile: Tile, budget: int):
        if not 0 <= budget <= int(tile.problem.eligible.sum()):
            raise ValueError("Budget exceeds the eligible observation units")
        self.__reference = tile.reference
        self.__eligible = tile.problem.eligible
        self.budget = int(budget)
        self.__indices: list[int] = []

    def acquire(self, indices: np.ndarray | list[int]) -> np.ndarray:
        ids = np.asarray(indices, dtype=np.int64).reshape(-1)
        if len(np.unique(ids)) != len(ids):
            raise ValueError("A measurement request contains duplicate units")
        if np.any(ids < 0) or np.any(ids >= len(self.__eligible)):
            raise IndexError("Measurement index outside the candidate grid")
        if not np.all(self.__eligible[ids]):
            raise ValueError("Cannot acquire a naturally invalid or padded unit")
        if set(ids.tolist()).intersection(self.__indices):
            raise ValueError("A unit cannot be charged/acquired twice")
        if len(ids) + len(self.__indices) > self.budget:
            raise ValueError("Measurement budget exceeded")
        self.__indices.extend(ids.tolist())
        return self.__reference[ids].copy()

    def observed(self) -> tuple[np.ndarray, np.ndarray]:
        ids = np.asarray(self.__indices, dtype=np.int64)
        return ids, self.__reference[ids].copy()

    def dense(self) -> tuple[np.ndarray, np.ndarray]:
        values = np.zeros_like(self.__reference)
        mask = np.zeros(len(values), dtype=bool)
        ids, readings = self.observed()
        values[ids], mask[ids] = readings, True
        return values, mask

def grid_coordinates(shape: tuple[int, int]) -> np.ndarray:
    h, w = shape
    y = np.linspace(0, 1, h) if h > 1 else np.array([0.5])
    x = np.linspace(0, 1, w) if w > 1 else np.array([0.5])
    yy, xx = np.meshgrid(y, x, indexing="ij")
    return np.stack((xx, yy), axis=-1).reshape(-1, 2).astype(np.float32)

def budget_count(valid_count: int, rate: float) -> int:
    if not 0 < rate < 1:
        raise ValueError("rate must lie strictly between zero and one")
    if valid_count < 2:
        raise ValueError("A sample needs at least two eligible observation units")
    return min(valid_count - 1, max(1, int(np.floor(rate * valid_count + 0.5))))

def allocate_budget(counts: list[int], total: int) -> list[int]:
    """Largest-remainder quotas; exact sample budget, including zero/full tiles."""
    counts_array = np.asarray(counts, dtype=np.int64)
    if not 0 <= total <= int(counts_array.sum()):
        raise ValueError("Infeasible sample budget")
    if not counts_array.sum():
        return [0] * len(counts)
    ideal = counts_array.astype(np.float64) * total / counts_array.sum()
    quotas = np.floor(ideal).astype(np.int64)
    remaining = int(total - quotas.sum())
    order = np.argsort(-(ideal - quotas), kind="stable")
    quotas[order[:remaining]] += 1
    if int(quotas.sum()) != total or np.any(quotas > counts_array):
        raise AssertionError("Invalid quota allocation")
    return quotas.tolist()

class Benchmark:
    def __init__(self, dataset: str, split: str, root: Path = DEFAULT_ROOT,
                 tile_shape: tuple[int, int] | None = None):
        self.source = SparseDataset(dataset, split=split, root=root)
        if not len(self.source):
            raise ValueError(f"No records for {dataset}/{split}")
        meta = self.source.metadata
        grouped = dataset in ("har", "bsds500") or bool(meta.get("grouped_channels", False))
        record = self.source.records[0]
        if dataset == "bsds500":
            features, default_grid = 3, (16, 16)
        elif grouped:
            features = (record.get("channel_stop", len(meta["channels"]))
                        - record.get("channel_start", 0))
            default_grid = (128, 1)
        else:
            features, default_grid = 1, (32, 8)
        grid = tuple(tile_shape or default_grid)
        if len(grid) != 2 or min(grid) < 1:
            raise ValueError("tile_shape must contain two positive integers")
        if grouped and dataset != "bsds500" and grid[1] != 1:
            raise ValueError("Grouped temporal observations require tile_cols=1")
        self.layout = Layout(dataset, grid, features, grouped, meta["observation_unit"])

    def normalized(self, index: int | str) -> tuple[np.ndarray, np.ndarray, dict]:
        values, valid, record = self.source.original(index)
        valid = np.asarray(valid, dtype=bool) & np.isfinite(values)
        if self.layout.dataset == "bsds500":
            normalized = values.astype(np.float32) / 255.0
        else:
            norm = self.source.normalization
            mean, std = np.asarray(norm["mean"]), np.asarray(norm["std"])
            if "channel_start" in record:
                cols = slice(record["channel_start"], record["channel_stop"])
                mean, std = mean[cols], std[cols]
            if np.any(std <= 0) or not np.all(np.isfinite(std)):
                raise ValueError("Invalid training normalization scale")
            normalized = ((values - mean) / std).astype(np.float32)
        return np.where(valid, normalized, 0), valid, record

    def unit_view(self, values: np.ndarray) -> np.ndarray:
        if self.layout.grouped:
            return values[:, None, :] if values.ndim == 2 else values
        return values[..., None]

    def tiles(self, index: int | str) -> Iterator[Tile]:
        values, valid, record = self.normalized(index)
        unit_values = self.unit_view(values)
        unit_valid = self.unit_view(valid)
        if unit_values.shape[-1] != self.layout.features:
            raise ValueError("A dataset contains inconsistent feature groups")
        h, w = unit_values.shape[:2]
        th, tw = self.layout.grid_shape
        coordinates = grid_coordinates((th, tw))
        for row in range(0, h, th):
            for col in range(0, w, tw):
                hs, ws = min(th, h-row), min(tw, w-col)
                reference = np.zeros((th, tw, self.layout.features), dtype=np.float32)
                entry_valid = np.zeros(reference.shape, dtype=bool)
                reference[:hs, :ws] = unit_values[row:row+hs, col:col+ws]
                entry_valid[:hs, :ws] = unit_valid[row:row+hs, col:col+ws]
                eligible = entry_valid.all(axis=-1).reshape(-1)
                problem = Problem(coordinates, eligible, (th, tw), self.layout.features)
                yield Tile(problem, reference.reshape(-1, self.layout.features),
                           entry_valid.reshape(-1, self.layout.features),
                           (slice(row, row+hs), slice(col, col+ws)), record["sample_id"])

    def iter_training(self, limit: int | None = None, fold: int | None = None) -> Iterator[Tile]:
        if any(r["split"] != "train" for r in self.source.records):
            raise ValueError("Fitting is restricted to the official training split")
        for index, record in enumerate(self.source.records[:limit]):
            if fold is not None and index % 2 != fold:
                continue
            for tile in self.tiles(record["sample_id"]):
                if int(tile.problem.eligible.sum()) >= 2:
                    yield tile

    def denormalize(self, normalized: np.ndarray, record: dict) -> np.ndarray:
        if self.layout.dataset == "bsds500":
            return normalized * 255.0
        norm = self.source.normalization
        mean, std = np.asarray(norm["mean"]), np.asarray(norm["std"])
        if "channel_start" in record:
            cols = slice(record["channel_start"], record["channel_stop"])
            mean, std = mean[cols], std[cols]
        return normalized * std + mean

def check_selection(problem: Problem, oracle: ObservationOracle, selection: Selection) -> None:
    ids = np.asarray(selection.indices, dtype=np.int64)
    acquired, _ = oracle.observed()
    if (len(ids) != oracle.budget or len(np.unique(ids)) != len(ids)
            or not np.array_equal(ids, acquired)):
        raise ValueError("Selector must return its exact, ordered, budgeted acquisitions")
    if selection.prediction.shape != (problem.size, problem.features):
        raise ValueError("Reconstruction shape does not match the observation units")
    if not np.isfinite(selection.prediction).all():
        raise ValueError("Non-finite reconstruction")

def export_selection(benchmark: Benchmark, method, index: int, rate: float,
                     seed: int, output: Path) -> None:
    normalized, valid, record = benchmark.normalized(index)
    unit_values = benchmark.unit_view(normalized)
    unit_valid = benchmark.unit_view(valid)
    counts = [int(t.problem.eligible.sum()) for t in benchmark.tiles(index)]
    total = budget_count(sum(counts), rate)
    quotas = allocate_budget(counts, total)
    prediction = np.zeros(unit_values.shape, dtype=np.float32)
    selected = np.zeros(unit_values.shape[:2], dtype=bool)
    traces = []
    rng = np.random.default_rng(seed)
    for number, (tile, quota) in enumerate(zip(benchmark.tiles(index), quotas)):
        oracle = ObservationOracle(tile, quota)
        result = method.select(tile.problem, oracle, quota, rng)
        check_selection(tile.problem, oracle, result)
        th, tw = tile.problem.grid_shape
        rs, cs = tile.slices
        hs, ws = rs.stop-rs.start, cs.stop-cs.start
        local_mask = np.zeros(tile.problem.size, dtype=bool)
        local_mask[result.indices] = True
        selected[rs, cs] = local_mask.reshape(th, tw)[:hs, :ws]
        prediction[rs, cs] = result.prediction.reshape(th, tw, -1)[:hs, :ws]
        traces.append(dict(tile=number, budget=quota, **result.metadata))
    observed = np.broadcast_to(selected[..., None], unit_values.shape) & unit_valid
    prediction[observed] = unit_values[observed]
    if benchmark.layout.grouped:
        if normalized.ndim == 2:
            prediction, observed = prediction[:, 0], observed[:, 0]
    else:
        prediction, observed = prediction[..., 0], observed[..., 0]
    if int(selected.sum()) != total:
        raise AssertionError("Sample-wide observation budget was not preserved")
    target = valid & ~observed
    raw_prediction = benchmark.denormalize(prediction, record)
    metadata = dict(record, method=method.name, implementation="reference_core_direct_observation",
                    rate=rate, training_rate=method.config["rate"], seed=seed, budget=total, eligible_units=sum(counts),
                    tile_shape=benchmark.layout.grid_shape,
                    geometry=benchmark.layout.geometry, trace=traces,
                    mask_sha256=hashlib.sha256(np.packbits(selected).tobytes()).hexdigest())
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(output, prediction=raw_prediction, normalized_prediction=prediction,
                        valid_mask=valid, observed_mask=observed, target_mask=target,
                        x=np.where(observed, normalized, 0),
                        metadata_json=np.array(json.dumps(metadata, ensure_ascii=False)))

def describe(root: Path = DEFAULT_ROOT) -> list[dict]:
    """Read metadata only; do not load arrays, import ML engines or train models."""
    result = []
    for dataset in ALL_DATASETS:
        folder = Path(root) / "datasets" / "processed" / dataset
        meta = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
        result.append(dict(dataset=dataset, grouped_channels=(
            dataset in ("har", "bsds500") or meta.get("grouped_channels", False)),
            observation_unit=meta["observation_unit"],
            variable_window_length=meta.get("variable_window_length", False),
            split_counts=meta["split_counts"]))
    return result
