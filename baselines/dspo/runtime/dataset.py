"""Unified loading and deterministic sparse observations for original and expanded reconstruction benchmarks."""
from pathlib import Path
import argparse, hashlib, json
import numpy as np

from .paths import default_data_root

ROOT = default_data_root()
DATASETS = ('electricity', 'har', 'bsds500')
EXPANSION_DATASETS = ('beijing_air', 'household_power', 'appliances_energy', 'mhealth', 'metro_traffic')
EXPANSION_V3_DATASETS = ('daily_sports', 'occupancy_detection', 'room_occupancy', 'seoul_bike', 'tetouan_power', 'movement_rss')
CONTINUOUS_DATASETS = EXPANSION_DATASETS + EXPANSION_V3_DATASETS
ALL_DATASETS = DATASETS + CONTINUOUS_DATASETS
RATES = (0.1, 0.2, 0.4, 0.6, 0.8)
PATTERNS = ('random', 'regular', 'block')
SEEDS = (0, 1, 2)
PROTOCOL_VERSION = '1.0.0'

def stable_seed(dataset, sample_id, rate, pattern, seed):
    payload = f'{PROTOCOL_VERSION}|{dataset}|{sample_id}|{float(rate):.8f}|{pattern}|{int(seed)}'
    return int.from_bytes(hashlib.sha256(payload.encode()).digest()[:8], 'little')

def make_unit_mask(valid_units, rate, pattern, rng_seed, time_only_block=False):
    """Select exact rounded count among eligible units; preserve missingness.

    Regular uses per-client temporal spacing for electricity; elsewhere valid
    positions in row-major order, with a
    seeded circular phase. Block hides a contiguous interval for signals or
    a rectangular region for images (clipped by naturally invalid units).
    """
    if not 0 < rate < 1:
        raise ValueError('rate must be strictly between zero and one')
    if pattern not in PATTERNS:
        raise ValueError(f'Unknown pattern: {pattern}')
    eligible = np.flatnonzero(np.asarray(valid_units, dtype=bool).ravel())
    n = len(eligible)
    if n < 2:
        raise ValueError('At least two eligible observation units are required')
    k = min(n - 1, max(1, int(np.floor(n * rate + 0.5))))
    rng = np.random.default_rng(rng_seed)
    mask = np.zeros(valid_units.shape, dtype=bool)
    if pattern == 'random':
        chosen = rng.choice(eligible, size=k, replace=False)
    elif pattern == 'regular' and time_only_block and valid_units.ndim == 2:
        column_counts = valid_units.sum(axis=0)
        quotas = np.floor(column_counts * rate).astype(np.int64)
        remainder = k - int(quotas.sum())
        fractions = column_counts * rate - quotas
        candidates = np.flatnonzero(quotas < column_counts)
        order = candidates[np.lexsort((rng.random(len(candidates)), -fractions[candidates]))]
        quotas[order[:remainder]] += 1
        for col, quota in enumerate(quotas):
            if quota == 0:
                continue
            times = np.flatnonzero(valid_units[:, col])
            ranks = np.floor((np.arange(quota) + 0.5) * len(times) / quota).astype(np.int64)
            ranks = (ranks + int(rng.integers(len(times)))) % len(times)
            mask[times[ranks], col] = True
        chosen = np.flatnonzero(mask)
    elif pattern == 'regular':
        ranks = np.floor((np.arange(k) + 0.5) * n / k).astype(np.int64)
        ranks = (ranks + int(rng.integers(n))) % n
        chosen = eligible[ranks]
    else:
        coordinates = np.unravel_index(eligible, valid_units.shape)
        center = rng.uniform(0.15, 0.85, size=valid_units.ndim)
        axes = [0] if time_only_block else range(valid_units.ndim)
        distances = np.zeros(n, dtype=np.float64)
        for axis in axes:
            scaled = coordinates[axis] / max(1, valid_units.shape[axis] - 1)
            distances = np.maximum(distances, np.abs(scaled - center[axis]))
        ordering = np.lexsort((eligible, distances))
        chosen = eligible[ordering[n - k:]]
    mask.flat[chosen] = True
    if np.count_nonzero(mask) != k or np.any(mask & ~valid_units):
        raise AssertionError('Invalid sparse mask')
    return mask

class SparseDataset:
    """Read data lazily; masks are generated from a pinned reproducible recipe."""
    def __init__(self, dataset, split=None, root=ROOT, include_cold_start=False):
        if dataset not in ALL_DATASETS:
            raise ValueError(f'Expected one of {ALL_DATASETS}')
        self.dataset = dataset
        self.include_cold_start = include_cold_start
        self.root = Path(root)
        self.directory = self.root / 'datasets' / 'processed' / dataset
        self.metadata = json.loads((self.directory / 'metadata.json').read_text(encoding='utf-8'))
        self.normalization = json.loads((self.directory / 'normalization.json').read_text(encoding='utf-8'))
        records = [json.loads(line) for line in (self.directory / 'index.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
        self.records = [r for r in records if split is None or r['split'] == split]
        self.by_id = {r['sample_id']:r for r in self.records}
        self.values = self.valid = None
        if dataset in ('electricity', 'har') or dataset in CONTINUOUS_DATASETS:
            self.values = np.load(self.directory / 'values.npy', mmap_mode='r', allow_pickle=False)
            if dataset == 'electricity' or dataset in CONTINUOUS_DATASETS:
                self.valid = np.load(self.directory / 'valid_mask.npy', mmap_mode='r', allow_pickle=False)

    def __len__(self):
        return len(self.records)

    def original(self, index=0):
        record = self.by_id[index] if isinstance(index, str) else self.records[index]
        if self.dataset in CONTINUOUS_DATASETS:
            rows = slice(record['start'], record['stop'])
            cols = slice(record['channel_start'], record['channel_stop'])
            values = np.asarray(self.values[rows, cols])
            valid = np.asarray(self.valid[rows, cols])
        elif self.dataset == 'electricity':
            start, stop = record['start'], record['stop']
            values = np.asarray(self.values[start:stop])
            valid = np.asarray(self.valid[start:stop])
            if not self.include_cold_start:
                supported = np.asarray(self.normalization['training_valid_counts']) > 0
                valid = valid & supported[None, :]
        elif self.dataset == 'har':
            values = np.asarray(self.values[record['array_index']])
            valid = np.isfinite(values)
        else:
            values = np.load(self.directory / record['values_file'], allow_pickle=False)
            valid = np.ones(values.shape, dtype=bool)
        return values, valid, dict(record)

    def load(self, index=0, rate=0.2, pattern='random', seed=0):
        values, valid, record = self.original(index)
        grouped_channels = self.dataset in ('har', 'bsds500') or self.metadata.get('grouped_channels', False)
        valid_units = valid.all(axis=-1) if grouped_channels else valid
        rng_seed = stable_seed(self.dataset, record['sample_id'], rate, pattern, seed)
        units = make_unit_mask(valid_units, rate, pattern, rng_seed, time_only_block=self.dataset == 'electricity' or self.metadata.get('temporal_masks', False))
        observed = np.broadcast_to(units[..., None], values.shape).copy() if grouped_channels else units
        observed &= valid
        target = valid & ~observed
        source_valid = np.asarray(self.valid[record['start']:record['stop']]) if self.dataset == 'electricity' else valid
        if np.any(observed & target) or not np.array_equal(observed | target, valid):
            raise AssertionError('Observation/target partition failed')
        raw_observed = np.where(observed, values, 0)
        if self.dataset == 'bsds500':
            normalized = values.astype(np.float32) / 255.0
        else:
            mean = np.asarray(self.normalization['mean'], dtype=np.float64)
            std = np.asarray(self.normalization['std'], dtype=np.float64)
            if self.dataset in CONTINUOUS_DATASETS:
                cols = slice(record['channel_start'], record['channel_stop'])
                mean, std = mean[cols], std[cols]
            normalized = ((values - mean) / std).astype(np.float32)
        x = np.where(observed, normalized, np.float32(0))
        x[~valid] = 0
        metadata = dict(record, dataset=self.dataset, requested_rate=rate, actual_unit_rate=float(units.sum() / valid_units.sum()), pattern=pattern, seed=seed, rng_seed=rng_seed, protocol_version=PROTOCOL_VERSION, mask_sha256=hashlib.sha256(np.packbits(units, bitorder='little').tobytes()).hexdigest(), observation_unit=self.metadata['observation_unit'], include_cold_start=self.include_cold_start if self.dataset == 'electricity' else None, benchmark_valid_fraction=float(valid.mean()))
        return {'values':values, 'source_valid_mask':source_valid, 'valid_mask':valid, 'observed_mask':observed, 'target_mask':target, 'observed_values':raw_observed, 'x':x, 'metadata':metadata, 'sample_id':record['sample_id']}

def export_sample(sample, output):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    arrays = {key:value for key,value in sample.items() if isinstance(value, np.ndarray)}
    arrays['metadata_json'] = np.array(json.dumps(sample['metadata'], ensure_ascii=False))
    np.savez_compressed(output, **arrays)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', choices=ALL_DATASETS, required=True)
    parser.add_argument('--split', choices=['train','val','test'], default='test')
    parser.add_argument('--index', type=int, default=0)
    parser.add_argument('--rate', type=float, default=0.2)
    parser.add_argument('--pattern', choices=PATTERNS, default='random')
    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--include-cold-start', action='store_true', help='Include electricity users with no eligible training readings')
    args = parser.parse_args()
    dataset = SparseDataset(args.dataset, args.split, include_cold_start=args.include_cold_start)
    sample = dataset.load(args.index, args.rate, args.pattern, args.seed)
    print(json.dumps(dict(sample['metadata'], values_shape=list(sample['values'].shape), valid_values=int(sample['valid_mask'].sum()), observed_values=int(sample['observed_mask'].sum()), target_values=int(sample['target_mask'].sum())), ensure_ascii=False, indent=2))
    if args.output:
        export_sample(sample, args.output)
        print(f'Exported {args.output.resolve()}')
