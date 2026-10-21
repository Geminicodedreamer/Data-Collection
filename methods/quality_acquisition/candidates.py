from __future__ import annotations
from pathlib import Path
import time
import numpy as np
from scipy.ndimage import map_coordinates
from collectbench.utils import atomic_json, read_json, file_hash, digest, array_hash

class CandidateMismatch(RuntimeError):
    pass

def resample(array, shape):
    coordinates = np.meshgrid(*[np.linspace(0, old-1, new) for old, new in zip(array.shape, shape)], indexing="ij")
    return map_coordinates(np.asarray(array, float), np.asarray(coordinates), order=1, mode="nearest", prefilter=False)

class HistoricalModel:
    """Transparent training-only low-rank latent field model on a public lattice.

    Variable record lengths are mapped to a canonical lattice during fitting,
    then back to native target positions. Native values, targets and purchases
    are never resampled. The probabilistic variant samples the conditional
    Gaussian latent posterior. The lowrank variant uses the same fitted basis
    with shrinkage and historical residual coefficient draws.
    """
    def __init__(self, mean, basis, latent_std, residual_std, canonical_shape, metadata):
        self.mean, self.basis = np.asarray(mean), np.asarray(basis)
        self.latent_std = np.asarray(latent_std)
        self.residual_std = float(residual_std)
        self.shape = tuple(canonical_shape)
        self.metadata = dict(metadata)
        self._mapped = {}
    @classmethod
    def fit(cls, source, config, rng):
        if source.split != "train":
            raise ValueError("Historical reconstruction may fit official training records only")
        begin = time.perf_counter()
        fraction = float(config.get("history_fraction", 1.))
        if not 0 < fraction <= 1:
            raise ValueError("History fraction outside (0,1]")
        count = max(1, int(len(source) * fraction))
        maximum = config.get("max_history_records")
        if maximum is not None:
            count = min(count, int(maximum))
        ids = np.sort(rng.choice(len(source), count, replace=False))
        fields, records = [], []
        canonical = None
        for i in ids:
            values, valid, record = source.original(int(i))
            mean, std = source.column_normalization(record, values.shape[-1])
            normalized = np.where(valid, (values - mean) / std, 0.)
            if canonical is None:
                canonical = (int(config.get("image_bins", 16)), int(config.get("image_bins", 16)), 3) if source.dataset == "bsds500" else (int(config.get("time_bins", 64)), values.shape[-1])
            if normalized.ndim != len(canonical) or normalized.shape[-1] != canonical[-1]:
                raise ValueError("Training fields have incompatible channel semantics")
            fields.append(resample(normalized, canonical).reshape(-1))
            records.append(record["sample_id"])
        matrix = np.asarray(fields)
        center = matrix.mean(axis=0)
        centered = matrix-center
        _, singular, vt = np.linalg.svd(centered, full_matrices=False)
        rank = min(int(config.get("rank", 16)), max(0, len(matrix)-1), len(singular))
        basis = vt[:rank]
        latent_std = singular[:rank] / np.sqrt(max(1, len(matrix)-1))
        residual = centered - (centered @ basis.T) @ basis
        sigma = max(float(config.get("minimum_noise", .02)), float(np.sqrt(np.mean(residual**2))))
        metadata = dict(dataset=source.dataset, fit_split="train", record_ids=records,
                        history_records=len(records), rank=rank, normalization_hash=file_hash(source.directory/"normalization.json"),
                        training_seconds=time.perf_counter()-begin, training_config=config,
                        model_kind=config.get("kind", "probabilistic"), source_index_hash=file_hash(source.directory/"index.jsonl"))
        return cls(center, basis, latent_std, sigma, canonical, metadata)
    def save(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, mean=self.mean, basis=self.basis, latent_std=self.latent_std,
                            residual_std=np.array(self.residual_std), shape=np.array(self.shape))
        atomic_json(str(path)+".json", dict(self.metadata, checkpoint_hash=file_hash(path)))
    @classmethod
    def load(cls, path):
        metadata = read_json(str(path)+".json")
        if metadata["checkpoint_hash"] != file_hash(path):
            raise ValueError("Historical checkpoint hash mismatch")
        with np.load(path, allow_pickle=False) as saved:
            return cls(saved["mean"], saved["basis"], saved["latent_std"], saved["residual_std"], saved["shape"], metadata)
    def mapped(self, task):
        key = (task.shape, array_hash(task.target_ids))
        if key not in self._mapped:
            coordinates = np.asarray(np.unravel_index(task.target_ids, task.shape), float)
            for axis, (old, new) in enumerate(zip(self.shape, task.shape)):
                coordinates[axis] *= (old-1) / max(1, new-1)
            center = map_coordinates(self.mean.reshape(self.shape), coordinates, order=1, mode="nearest", prefilter=False)
            factors = np.column_stack([map_coordinates(b.reshape(self.shape), coordinates, order=1,
                                       mode="nearest", prefilter=False) * s for b, s in zip(self.basis, self.latent_std)]) if len(self.basis) else np.zeros((task.n_entries, 0))
            # Keep only one native task map resident per worker.
            self._mapped.clear()
            self._mapped[key] = center, factors
        return self._mapped[key]
    def predict_and_sample(self, task, state, count, rng, kind=None):
        if self.metadata["dataset"] != task.dataset or self.metadata["normalization_hash"] != task.public_metadata["normalization_hash"]:
            raise ValueError("Checkpoint dataset or normalization differs from the task")
        center, factors = self.mapped(task)
        observed = state.mask
        rank = factors.shape[1]
        noise = self.residual_std
        design = factors[observed]
        y = (state.values[observed]-task.means[observed]) / task.scales[observed]-center[observed]
        precision = np.eye(rank) + design.T @ design / noise**2
        covariance = np.linalg.inv(precision) if rank else np.empty((0,0))
        latent_mean = covariance @ (design.T @ y / noise**2)
        conditional_mean = center + factors @ latent_mean
        kind = kind or self.metadata.get("model_kind", "probabilistic")
        latent = rng.multivariate_normal(latent_mean, covariance, size=count) if rank else np.zeros((count, 0))
        samples = center[None, :] + latent @ factors.T
        if kind in ("probabilistic","mean","interpolation"):
            samples += rng.normal(0., noise, size=samples.shape)
        elif kind != "lowrank":
            raise ValueError("Unknown historical reconstruction kind")
        prediction = task.means + task.scales * conditional_mean
        samples = task.means[None, :] + task.scales[None, :] * samples
        if task.bounds is not None:
            prediction = np.clip(prediction, *task.bounds)
            samples = np.clip(samples, *task.bounds)
        if kind in ("mean","interpolation"):
            from collectbench.workflows import reference_reconstruction
            simple=task.means+task.scales*center if kind=="mean" else reference_reconstruction(task,state,kind,task.means+task.scales*center)
            samples+=simple[None,:]-prediction[None,:]
            prediction=simple
            if task.bounds is not None: samples=np.clip(samples,*task.bounds)
        prediction[observed] = state.values[observed]
        samples[:, observed] = state.values[observed]
        return prediction, samples

class CandidateGenerator:
    def __init__(self, model, task, rng, config):
        self.model, self.task, self.rng, self.config = model, task, rng, dict(config)
        self.previous, self.previous_mask = None, np.zeros(task.n_entries, bool)
        self.regenerations = 0
        self.model_version = 0
        self.assumptions = "continuous_conditioned_heuristic"
    def update(self, state):
        new = state.mask & ~self.previous_mask
        mismatch = False
        if self.previous is not None and new.any():
            tolerance = float(self.config.get("observation_tolerance", 3.))
            distance = np.sqrt(np.mean(((self.previous[:, new]-state.values[new]) / self.task.scales[new])**2, axis=1))
            mismatch = not np.any(distance <= tolerance)
            if mismatch:
                self.regenerations += 1
                if self.regenerations > int(self.config.get("max_regenerations", 3)):
                    raise CandidateMismatch("Paid observations repeatedly reject the frozen candidate tolerance")
        prediction, tables = self.model.predict_and_sample(self.task, state, int(self.config.get("count", 32)),
                                                          self.rng, self.config.get("reconstructor"))
        self.previous = tables
        self.previous_mask = state.mask.copy()
        self.model_version += 1
        return prediction, tables, dict(model_version=self.model_version, mismatch=mismatch,
                                       regenerations=self.regenerations, assumptions=self.assumptions)
    def snapshot(self):
        return dict(rng=self.rng.bit_generator.state, regenerations=self.regenerations,
                    model_version=self.model_version, previous=self.previous,
                    previous_mask=self.previous_mask)
    def restore(self, snapshot):
        self.rng.bit_generator.state = snapshot["rng"]
        self.regenerations, self.model_version = snapshot["regenerations"], snapshot["model_version"]
        self.previous = None if snapshot["previous"] is None else np.asarray(snapshot["previous"], float)
        self.previous_mask = np.asarray(snapshot["previous_mask"], bool)
