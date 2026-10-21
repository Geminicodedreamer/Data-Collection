from __future__ import annotations
from collections import Counter
from pathlib import Path
import json
import os
import numpy as np
from .contracts import TaskSpec, QualityContract, QualityGroup
from .costs import make_costs
from .utils import ROOT, array_hash, file_hash, digest, seed_for, read_json

DATASETS = ("electricity", "beijing_air", "household_power", "appliances_energy", "metro_traffic",
            "seoul_bike", "tetouan_power", "occupancy_detection", "room_occupancy", "har",
            "mhealth", "daily_sports", "movement_rss", "bsds500")

def default_data_root():
    return Path(os.environ.get("COLLECTBENCH_DATA_ROOT", os.environ.get("SPARSE_DATA_ROOT",str(ROOT / "data/sparse_data")))).expanduser().resolve()

def resolve_dataset(root, dataset, layout="current"):
    root = Path(root).expanduser().resolve()
    if layout == "current":
        directory = root / dataset
    elif layout == "legacy":
        directory = root / "datasets/processed" / dataset
    else:
        raise ValueError("Data layout must be explicitly current or legacy")
    if not (directory / "metadata.json").is_file():
        raise FileNotFoundError(f"Missing {directory}/metadata.json; --data-root names the data collection root")
    return directory

def checked_npy(path, mmap_mode="r"):
    path = Path(path)
    with path.open("rb") as f:
        prefix = f.read(128)
    if prefix.startswith(b"version https://git-lfs.github.com/spec/"):
        raise ValueError(f"Unresolved Git LFS pointer: {path}")
    return np.load(path, mmap_mode=mmap_mode, allow_pickle=False)

class SparseDataset:
    def __init__(self, dataset, split=None, root=None, layout="current", include_cold_start=False):
        if dataset not in DATASETS or split not in (None, "train", "val", "test"):
            raise ValueError("Unknown dataset or split")
        self.dataset, self.split, self.include_cold_start = dataset, split, include_cold_start
        self.directory = resolve_dataset(root or default_data_root(), dataset, layout)
        self.metadata = read_json(self.directory / "metadata.json")
        self.normalization = read_json(self.directory / "normalization.json")
        fit = self.normalization.get("fit_split", "")
        if dataset != "bsds500" and fit != "train":
            raise ValueError("Normalization must explicitly use training values only")
        self.all_records = []
        for line_number, line in enumerate((self.directory / "index.jsonl").read_text(encoding="utf-8").splitlines()):
            if not line.strip():
                raise ValueError("Blank index lines would make physical mask row mapping ambiguous")
            record = json.loads(line)
            record["_index_row"] = line_number
            if record.get("mask_array_index", line_number) != line_number:
                raise ValueError("Physical mask row differs from original index row")
            self.all_records.append(record)
        ids = [r["sample_id"] for r in self.all_records]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate source sample ID")
        self.records = [r for r in self.all_records if split is None or r["split"] == split]
        self.by_id = {r["sample_id"]: r for r in self.records}
        self.values = checked_npy(self.directory / "values.npy") if (self.directory / "values.npy").exists() else None
        self.valid = checked_npy(self.directory / "valid_mask.npy") if (self.directory / "valid_mask.npy").exists() else None
        self.source_valid=checked_npy(self.directory/"source_valid_mask.npy") if dataset=="electricity" and (self.directory/"source_valid_mask.npy").exists() else self.valid
        if dataset=="electricity" and include_cold_start: self.valid=self.source_valid
        self.grouped = dataset in ("har", "bsds500") or bool(self.metadata.get("grouped_channels", False))
    def __len__(self):
        return len(self.records)
    def record(self, index):
        return self.by_id[index] if isinstance(index, str) else self.records[index]
    def original(self, index=0):
        record = self.record(index)
        if self.dataset == "bsds500":
            values = checked_npy(self.directory / record["values_file"], mmap_mode=None)
            valid = np.isfinite(values)
        elif "array_index" in record:
            values = np.asarray(self.values[record["array_index"]])
            valid = np.isfinite(values) if self.valid is None else np.asarray(self.valid[record["array_index"]], bool)
        else:
            columns = slice(record.get("channel_start", 0), record.get("channel_stop", self.values.shape[-1]))
            values = np.asarray(self.values[record["start"]:record["stop"], columns])
            valid = np.isfinite(values) if self.valid is None else np.asarray(self.valid[record["start"]:record["stop"], columns], bool)
        valid = valid & np.isfinite(values)
        if self.dataset == "electricity" and not self.include_cold_start:
            valid = valid & (np.asarray(self.normalization["training_valid_counts"]) > 0)[None, :]
        return np.array(values, copy=True), np.array(valid, copy=True), dict(record)
    def column_normalization(self, record, channels):
        if self.dataset == "bsds500":
            return np.zeros(channels), np.full(channels, 255.)
        start = record.get("channel_start", 0)
        mean = np.asarray(self.normalization["mean"], float)[start:start + channels]
        std = np.asarray(self.normalization["std"], float)[start:start + channels]
        if mean.shape != (channels,) or std.shape != (channels,) or np.any(std <= 0) or not np.isfinite(std).all():
            raise ValueError("Invalid frozen training normalization")
        return mean, std
    def stored_mask(self, index=0, rate=.2, pattern="random", seed=0):
        values, valid, record = self.original(index)
        directory = self.directory / "masks"
        metadata = read_json(directory / "metadata.json")
        if metadata.get("bitorder") != "little":
            raise ValueError("Unsupported packed mask bit order")
        if metadata.get("index_sha256") != file_hash(self.directory / "index.jsonl"):
            raise ValueError("Stored mask index hash mismatch")
        conditions = read_json(directory / "conditions.json")["conditions"]
        matches = [c["index"] for c in conditions if abs(c["retention_rate"]-rate) < 1e-10 and c["pattern"] == pattern and c["seed"] == seed]
        if len(matches) != 1:
            raise ValueError("Requested fixed mask condition is not stored")
        row = record["_index_row"]
        shape = values.shape[:-1] if self.grouped else values.shape
        count = int(checked_npy(directory / "unit_counts.npy")[row])
        if count != int(np.prod(shape)):
            raise ValueError("Native tail shape and packed mask length disagree")
        packed = checked_npy(directory / "observed_masks.npy")[row, matches[0]]
        bits = np.unpackbits(packed, bitorder="little")
        if bits[count:].any():
            raise ValueError("Nonzero padding in physical mask")
        units = bits[:count].reshape(shape).astype(bool)
        eligible = valid.all(axis=-1) if self.grouped else valid
        if np.any(units & ~eligible):
            raise ValueError("Fixed mask buys invalid units")
        return np.broadcast_to(units[..., None], values.shape).copy() if self.grouped else units
    def load(self, index=0, rate=.2, pattern="random", seed=0):
        values, valid, record = self.original(index)
        observed = self.stored_mask(index, rate, pattern, seed)
        mean, scale = self.column_normalization(record, values.shape[-1])
        x = np.where(observed, (values - mean) / scale, 0.).astype(np.float32)
        return dict(values=values, source_valid_mask=(np.asarray(self.source_valid[record["start"]:record["stop"]],bool) if self.dataset=="electricity" else valid), valid_mask=valid, observed_mask=observed,
                    target_mask=valid & ~observed, observed_values=np.where(observed, values, 0.), x=x,
                    sample_id=record["sample_id"], metadata=dict(record, dataset=self.dataset, mask_protocol="stored-fixed-v1",
                    mask_sha256=array_hash(observed), pattern=pattern, seed=seed, requested_rate=rate))
    def identity(self, full_hashes=True):
        names = ["metadata.json", "index.jsonl", "normalization.json", "masks/metadata.json", "masks/conditions.json"]
        if full_hashes:
            names.extend(str(p.relative_to(self.directory)).replace("\\", "/") for p in self.directory.rglob("*.npy"))
        hashes = {name: file_hash(self.directory / name) for name in sorted(set(names))}
        return dict(dataset=self.dataset, release=self.metadata.get("completion_release", "legacy"),
                    files=hashes, data_hash=digest(hashes), hash_scope="full" if full_hashes else "metadata_only")

def make_groups(target_ids, shape, thresholds, columns=True, time_segments=4, column_groups=4, minimum_size=1, diagnostics=None):
    grid = np.unravel_index(target_ids, shape)
    m = len(target_ids)
    groups = []
    def add(name, mask):
        ids = np.flatnonzero(mask)
        if len(ids)>0 and (name=="global" or len(ids)>=minimum_size):
            epsilon = thresholds.get(name, thresholds.get("default")) if isinstance(thresholds, dict) else thresholds
            if epsilon is None:
                raise ValueError(f"No frozen threshold for {name}")
            groups.append(QualityGroup(name, ids, float(epsilon)))
        elif diagnostics is not None:
            diagnostics.append(dict(group=name,entries=len(ids),reason="empty" if not len(ids) else "below_frozen_minimum"))
    add("global", np.ones(m, bool))
    if columns:
        for k, cols in enumerate(np.array_split(np.arange(shape[-1]), min(column_groups, shape[-1]))):
            add(f"columns_{k}", np.isin(grid[-1], cols))
    if time_segments:
        boundaries = np.linspace(0, shape[0], time_segments+1, dtype=int)
        for k in range(time_segments):
            add(f"rows_{k}", (grid[0] >= boundaries[k]) & (grid[0] < boundaries[k+1]))
    return tuple(groups)

def build_task(source, index, thresholds, config, master_seed=0):
    values, valid, record = source.original(index)
    grouped = source.grouped
    unit_shape = values.shape[:-1] if grouped else values.shape
    eligible = valid.all(axis=-1) if grouped else valid
    raw_units = np.flatnonzero(eligible)
    target = np.broadcast_to(eligible[..., None], values.shape) if grouped else eligible
    target_ids = np.flatnonzero(target)
    if not len(target_ids):
        raise ValueError("No valid acquirable targets")
    native_unit_of_entry = target_ids // values.shape[-1] if grouped else target_ids
    unit_of_entry = np.searchsorted(raw_units, native_unit_of_entry)
    unit_grid = np.unravel_index(raw_units, unit_shape)
    y = unit_grid[0] / max(1, unit_shape[0]-1)
    x = unit_grid[1] / max(1, unit_shape[1]-1) if len(unit_shape) > 1 else np.full(len(raw_units), .5)
    coordinates = np.column_stack([x, y])
    bundle_size=int(config.get("bundle_size",1))
    if bundle_size<1: raise ValueError("Positive simulated bundle size required")
    if bundle_size>1:
        unit_of_entry=unit_of_entry//bundle_size
        coordinates=np.asarray([coordinates[start:start+bundle_size].mean(axis=0) for start in range(0,len(raw_units),bundle_size)])
    unit_count=len(coordinates)
    costs = make_costs(unit_count, config.get("cost_model", "unit"), config.get("cost_ratio", 1.),
                       seed_for(master_seed, source.dataset, record["sample_id"]), coordinates)
    fraction = float(config.get("budget_fraction", .6))
    if not 0 <= fraction <= 1:
        raise ValueError("Budget fraction outside [0,1]")
    cap = float(costs.sum() * fraction)
    init_fraction = float(config.get("initial_fraction", .01))
    if not 0 <= init_fraction <= 1:
        raise ValueError("Initial fraction outside [0,1]")
    init_rng = np.random.default_rng(seed_for(master_seed, source.dataset, record["sample_id"], "initial"))
    initial = init_rng.permutation(unit_count)[:int(np.floor(init_fraction * unit_count))].tolist()
    mean, scale = source.column_normalization(record, values.shape[-1])
    column_ids = np.unravel_index(target_ids, values.shape)[-1]
    group_config = config.get("groups", {})
    group_diagnostics=[]
    groups = make_groups(target_ids, values.shape, thresholds, diagnostics=group_diagnostics,**group_config)
    contract = QualityContract(groups, config.get("loss", "nmae"), config.get("tolerance", 1.),
                               config.get("verifier", {}).get("alpha", .05), bool(config.get("strict", False)))
    public = dict(include_cold_start=source.include_cold_start,group_exclusions=group_diagnostics,index_row=record["_index_row"], sample_id=record["sample_id"], split=record["split"],
                  grouped_channels=grouped, unit_shape=list(unit_shape), raw_unit_ids=raw_units.tolist(),
                  normalization_hash=file_hash(source.directory / "normalization.json"),
                  column_names=source.metadata.get("channels", []),
                  cost_model=config.get("cost_model", "unit"),simulated_bundle_size=bundle_size, geometry="normalized_index_lattice")
    # Labels/activity/derived signals are deliberately excluded from the public view.
    task = TaskSpec(f"{source.dataset}/{record['sample_id']}", source.dataset,
                    source.metadata.get("completion_release", "legacy"), tuple(values.shape), target_ids,
                    unit_of_entry, costs, column_ids, mean[column_ids], scale[column_ids], coordinates,
                    contract, cap, tuple(initial), public, (0., 255.) if source.dataset == "bsds500" else None)
    reference = values.reshape(-1)[target_ids].astype(float)
    cluster = record.get("image_id", record.get("subject_id", record.get("session_id", record.get("environment_id"))))
    if cluster is None and "time_start" in record:
        # Week blocks preserve within-week temporal dependence across short windows.
        day = np.datetime64(record["time_start"][:10], "D").astype(int)
        cluster = f"week_block_{int(day)//7}"
    if cluster is None:
        cluster = record["sample_id"]
    return task, reference, dict(record=record, independent_unit=str(cluster), reference_hash=array_hash(reference))

def preflight_dataset(source, full_hashes=True):
    counts = dict(Counter(r["split"] for r in source.all_records))
    if counts != source.metadata.get("split_counts"):
        raise ValueError(f"Index split counts differ from metadata for {source.dataset}: {counts}")
    mm = read_json(source.directory / "masks/metadata.json")
    if mm["bitorder"] != "little" or mm["index_sha256"] != file_hash(source.directory / "index.jsonl"):
        raise ValueError("Mask protocol/index mismatch")
    if source.values is not None:
        shape=source.metadata.get("reference_shape",source.metadata.get("shape"))
        if isinstance(shape,list) and tuple(shape)!=source.values.shape: raise ValueError("Reference shape differs from source metadata")
        dtype=source.metadata.get("reference_dtype",source.metadata.get("dtype"))
        if dtype and np.dtype(dtype)!=source.values.dtype: raise ValueError("Reference dtype differs from source metadata")
        if source.valid is not None and (source.valid.shape!=source.values.shape or source.valid.dtype!=np.bool_):
            raise ValueError("Validity array has an incompatible shape or dtype")
    masks = checked_npy(source.directory / "masks/observed_masks.npy")
    if masks.dtype!=np.uint8: raise ValueError("Packed masks must use uint8")
    lengths = checked_npy(source.directory / "masks/unit_counts.npy")
    if list(masks.shape) != mm["shape"] or len(lengths) != len(source.all_records):
        raise ValueError("Physical packed array shape mismatch")
    for r in source.all_records:
        row = r["_index_row"]
        if "shape" in r:
            shape = r["shape"]
        elif "array_index" in r:
            shape = source.values.shape[1:]
        else:
            shape = (r["stop"]-r["start"], r.get("channel_stop", source.values.shape[-1])-r.get("channel_start", 0))
        expected = int(np.prod(shape[:-1] if source.grouped else shape))
        if int(lengths[row]) != expected:
            raise ValueError(f"Packed native length mismatch at row {row}")
    result = source.identity(full_hashes)
    if full_hashes and result["files"]["masks/observed_masks.npy"] != mm["sha256"]:
        raise ValueError("Physical mask hash differs from source metadata")
    result.update(split_counts=counts, grouped_channels=source.grouped,
                  mask_shape=list(masks.shape), normalization_fit=source.normalization.get("fit_split"))
    return result
