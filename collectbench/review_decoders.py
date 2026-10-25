"""Train-only external imputers with a paid-state-only deployment interface.

These are explicitly documented adaptations, not wrappers around original
paper releases. See docs/REVIEW_DECODER_ADAPTATIONS.md. No prediction method
accepts a dense evaluation reference; the caller evaluates after prediction.
"""
from __future__ import annotations

from dataclasses import dataclass
import warnings

import numpy as np

from .quality import deliver
from .utils import array_hash, digest


METHODS = ("mean", "knn", "weighted_knn", "mice", "iterative_imputer", "softimpute")
DEFAULTS = dict(neighbors=5, iterative_max_iter=10, iterative_nearest_features=16,
    softimpute_shrinkage=.05, softimpute_max_iter=100, softimpute_tolerance=1e-5,
    max_training_rows=4096, lag_radius=2, mice_imputations=5)


@dataclass(frozen=True)
class TrainingRecord:
    sample_id: str
    normalized: np.ndarray
    split: str = "train"
    unit_of_entry: np.ndarray | None = None


def lag_embed(matrix, radius=2):
    """A fixed temporal window; no wrapping and no crossing record boundaries."""
    matrix = np.asarray(matrix, float)
    if matrix.ndim != 2 or radius < 0:
        raise ValueError("Temporal lag embedding requires a two-dimensional table")
    padded = np.pad(matrix, ((radius, radius), (0, 0)), constant_values=np.nan)
    return np.concatenate([padded[i:i + len(matrix)] for i in range(2 * radius + 1)], axis=1)


def assemble_training(records, *, forbidden_ids=(), seed=0, max_rows=4096, lag_radius=0):
    """Retain record provenance before deterministic row subsampling."""
    records = list(records)
    identifiers = [r.sample_id for r in records]
    if not records or len(set(identifiers)) != len(identifiers):
        raise ValueError("A nonempty, unique training record population is required")
    if any(r.split != "train" for r in records):
        raise ValueError("Only the actual training split may fit external decoders")
    if set(identifiers) & set(forbidden_ids):
        raise ValueError("Decoder fitting overlaps evaluation/development records")
    widths = {np.asarray(r.normalized).shape[-1] for r in records}
    if len(widths) != 1 or any(np.asarray(r.normalized).ndim < 2 for r in records):
        raise ValueError("Training records must have a common channel dimension")
    matrices = [lag_embed(np.asarray(r.normalized, dtype=float).reshape(-1, next(iter(widths))), lag_radius)
        for r in records]
    if any(np.isinf(a).any() for a in matrices):
        raise ValueError("Training data may contain NaN structural gaps, not infinity")
    matrix = np.concatenate(matrices)
    if max_rows < 1:
        raise ValueError("max_training_rows must be positive")
    retained = np.sort(np.random.default_rng(seed).choice(len(matrix), min(len(matrix), max_rows), replace=False))
    fitted = matrix[retained].copy()
    if not np.isfinite(fitted).any():
        raise ValueError("Training population has no finite values")
    audit = dict(training_ids=identifiers, excluded_evaluation_ids=sorted(set(forbidden_ids)),
        training_record_hashes={r.sample_id: array_hash(a) for r, a in zip(records, matrices)},
        training_rows_total=len(matrix), training_rows_retained=len(fitted),
        retained_row_indices_hash=array_hash(retained), normalized_training_hash=array_hash(fitted),
        seed=int(seed), lag_radius=lag_radius, native_channels=next(iter(widths)),
        normalization="frozen source normalization fitted on training split",
        hyperparameter_selection="fixed preregistered settings; no development/evaluation tuning")
    return fitted, audit


def paid_matrix(task, state):
    """Recreate the native table from the public specification and paid payload."""
    if not np.array_equal(state.mask, state.purchased[task.unit_of_entry]):
        raise ValueError("Observed values and purchased native units disagree")
    result = np.full(int(np.prod(task.shape)), np.nan, dtype=float)
    ids = task.target_ids[state.mask]
    result[ids] = (state.values[state.mask] - task.means[state.mask]) / task.scales[state.mask]
    return result.reshape(-1, task.shape[-1])


def softimpute(matrix, *, shrinkage=.05, max_iter=100, tolerance=1e-5, device="cpu"):
    """Singular-value soft thresholding with fixed observed-entry projection.

    Relative shrinkage is defined against the first mean-filled singular value.
    Every iteration minimizes the standard nuclear-norm completion objective;
    deployment observations are clamped only on the next iteration and delivery.
    """
    matrix = np.asarray(matrix, float)
    observed = np.isfinite(matrix)
    count = observed.sum(axis=0)
    mean = np.divide(np.nansum(matrix, axis=0), count, out=np.zeros(matrix.shape[1]), where=count > 0)
    initial = np.where(observed, matrix, mean)
    if not 0 <= shrinkage < 1 or max_iter < 1 or tolerance <= 0:
        raise ValueError("Invalid SoftImpute settings")
    if device.startswith("cuda"):
        import torch
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA requested for SoftImpute but CUDA is unavailable")
        with torch.no_grad():
            current = torch.as_tensor(initial, dtype=torch.float64, device=device)
            known = torch.as_tensor(observed, device=device)
            values = current.clone()
            penalty = float(torch.linalg.svdvals(current)[0].item()) * shrinkage
            relative = float("inf")
            for iteration in range(max_iter):
                previous = current
                u, s, vh = torch.linalg.svd(torch.where(known, values, current), full_matrices=False)
                current = (u * torch.clamp(s - penalty, min=0)) @ vh
                relative = float((torch.linalg.vector_norm(current - previous) /
                    torch.clamp(torch.linalg.vector_norm(previous), min=1e-12)).item())
                if relative <= tolerance:
                    break
            output = current.cpu().numpy()
    else:
        current = initial
        penalty = float(np.linalg.svd(current, compute_uv=False)[0]) * shrinkage
        relative = float("inf")
        for iteration in range(max_iter):
            previous = current
            u, s, vh = np.linalg.svd(np.where(observed, matrix, current), full_matrices=False)
            current = (u * np.maximum(s - penalty, 0)) @ vh
            relative = float(np.linalg.norm(current - previous) / max(np.linalg.norm(previous), 1e-12))
            if relative <= tolerance:
                break
        output = current
    output = np.where(observed, matrix, output)
    return output, dict(iterations=iteration + 1, converged=relative <= tolerance,
        relative_change=relative, penalty=penalty, device=device)


class ExternalDecoder:
    def __init__(self, method, *, seed=0, device="cpu", settings=None):
        if method not in METHODS:
            raise ValueError(f"Unimplemented external decoder {method!r}; available: {METHODS}")
        self.method, self.seed, self.device = method, int(seed), device
        self.settings = dict(DEFAULTS, **(settings or {}))
        self.audit = None
        self.last_inference = {}

    def fit(self, records, *, forbidden_ids=()):
        self.training, audit = assemble_training(records, forbidden_ids=forbidden_ids,
            seed=self.seed, max_rows=self.settings["max_training_rows"],
            lag_radius=0 if self.method == "mean" else self.settings["lag_radius"])
        self.native_channels = audit["native_channels"]
        self.lag_radius = audit["lag_radius"]
        observed = np.isfinite(self.training)
        count = observed.sum(axis=0)
        self.mean = np.divide(np.nansum(self.training, axis=0), count,
            out=np.zeros(self.training.shape[1]), where=count > 0)
        self.estimator = None
        self.estimator_columns=np.flatnonzero(observed.any(axis=0))
        fit_warnings = []
        if self.method in ("knn", "weighted_knn"):
            from sklearn.impute import KNNImputer
            self.estimator = KNNImputer(n_neighbors=self.settings["neighbors"],
                weights="distance" if self.method == "weighted_knn" else "uniform", keep_empty_features=True)
        elif self.method in ("iterative_imputer", "mice"):
            from sklearn.experimental import enable_iterative_imputer  # noqa: F401
            from sklearn.impute import IterativeImputer
            self.estimator = IterativeImputer(max_iter=self.settings["iterative_max_iter"],
                n_nearest_features=min(self.settings["iterative_nearest_features"], self.training.shape[1]),
                random_state=self.seed, sample_posterior=self.method == "mice", skip_complete=False,
                keep_empty_features=False, initial_strategy="mean")
        if self.estimator is not None:
            with warnings.catch_warnings(record=True) as captured:
                warnings.simplefilter("always")
                fitted=self.training[:,self.estimator_columns] if self.method in ("iterative_imputer","mice") else self.training
                self.estimator.fit(fitted)
            fit_warnings = [str(w.message) for w in captured]
            if self.method == "mice":
                self.posterior_initial_state = self.estimator.random_state_.get_state()
        self.audit = dict(audit, method=self.method, settings=self.settings,
            requested_device=self.device,
            compute_device=self.device if self.method == "softimpute" else "cpu",
            fit_warnings=fit_warnings,
            implementation="local documented adaptation; not original author release")
        self.audit["fit_identity"] = digest(self.audit)
        return self

    def predict(self, task, state):
        if self.audit is None:
            raise RuntimeError("Fit training-only decoder before prediction")
        if task.task_id.split("/", 1)[-1] in self.audit["training_ids"]:
            raise ValueError("Evaluation record was used for fitting")
        native = paid_matrix(task, state)
        if native.shape[1] != self.native_channels:
            raise ValueError("Native feature dimension differs from training")
        embedded = lag_embed(native, self.lag_radius)
        self.last_inference = dict(paid_entry_mask_hash=array_hash(state.mask),
            purchased_mask_hash=array_hash(state.purchased))
        if self.method == "mean":
            normalized = np.broadcast_to(self.mean, embedded.shape).copy()
        elif self.method == "softimpute":
            combined = np.concatenate([self.training, embedded])
            completed, details = softimpute(combined, shrinkage=self.settings["softimpute_shrinkage"],
                max_iter=self.settings["softimpute_max_iter"], tolerance=self.settings["softimpute_tolerance"],
                device=self.device)
            normalized = completed[-len(native):]
            self.last_inference.update(details)
        else:
            query=embedded[:,self.estimator_columns] if self.method in ("iterative_imputer","mice") else embedded
            with warnings.catch_warnings(record=True) as captured:
                warnings.simplefilter("always")
                if self.method == "mice":
                    # transform consumes the estimator RNG. Reset to the same
                    # post-fit state for every case to make ordering/resume inert.
                    self.estimator.random_state_.set_state(self.posterior_initial_state)
                    draws = np.stack([self.estimator.transform(query)
                        for _ in range(self.settings["mice_imputations"])])
                    normalized = draws.mean(axis=0)
                    self.last_inference.update(imputations=len(draws),
                        posterior_mean_variance=float(draws.var(axis=0).mean()))
                else:
                    normalized = self.estimator.transform(query)
            self.last_inference["warnings"] = [str(w.message) for w in captured]
            if self.method in ("iterative_imputer","mice"):
                restored=np.zeros_like(embedded)
                restored[:,self.estimator_columns]=normalized
                normalized=restored
        normalized = normalized[:, self.lag_radius * self.native_channels:(self.lag_radius + 1) * self.native_channels]
        raw = normalized.reshape(-1)[task.target_ids] * task.scales + task.means
        return deliver(raw, state, task)
