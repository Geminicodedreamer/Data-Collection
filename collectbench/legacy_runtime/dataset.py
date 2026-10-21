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

from collectbench.data import SparseDataset as _CurrentDataset

class SparseDataset(_CurrentDataset):
    def __init__(self, dataset, split=None, root=ROOT, include_cold_start=False, layout="current"):
        super().__init__(dataset, split, root, layout, include_cold_start)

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
