"""Paid-state-only complementary batches from JAR's frozen Gaussian prior."""
from __future__ import annotations

import numpy as np


class ConditionalBatchBuilder:
    """Discount redundant reports without changing the learned singleton scores.

    The latent covariance update conditions on report *locations*, never their
    unknown returns. Neural marginal scales are held fixed within a batch. This
    is a heuristic candidate constructor, not a model of actual decoder gains.
    """

    def __init__(self, task, state, field, residual_std):
        self.task = task
        self.factors = np.asarray(field.factors, dtype=float)
        self.covariance = np.asarray(field.covariance, dtype=float)
        self.noise = float(residual_std) ** 2
        if not np.isfinite(self.noise) or self.noise <= 0:
            raise ValueError("Complementary batches require positive finite prior noise")
        rank = self.factors.shape[1]
        if (self.factors.shape[0] != task.n_entries or self.covariance.shape != (rank, rank)
                or not np.isfinite(self.factors).all() or not np.isfinite(self.covariance).all()):
            raise ValueError("Invalid JAR conditional covariance layout")
        scale = np.square(np.asarray(field.std) / np.asarray(field.prior_std)) * ~state.mask
        if not np.isfinite(scale).all():
            raise ValueError("Invalid JAR marginal scales")
        self.moments = np.zeros((task.n_units, rank, rank))
        np.add.at(self.moments, task.unit_of_entry,
                  scale[:, None, None] * self.factors[:, :, None] * self.factors[:, None, :])
        self.independent = self.noise * np.bincount(task.unit_of_entry, weights=scale,
                                                   minlength=task.n_units)
        self.base = self._variance(self.covariance)

    def _variance(self, covariance):
        return self.independent + np.einsum("uij,ij->u", self.moments, covariance)

    def batch(self, available, scores, remaining, count):
        covariance = self.covariance.copy()
        pending = np.asarray(available, int).copy()
        result = []
        while len(pending) and len(result) < count:
            pending = pending[self.task.unit_costs[pending] <= remaining + 1e-9]
            if not len(pending):
                break
            novelty = np.divide(self._variance(covariance), self.base,
                                out=np.ones_like(self.base), where=self.base > 0)
            novelty = np.clip(novelty[pending], 0., 1.)
            raw = scores[pending]
            # Positive effects receive a multiplicative novelty discount. The
            # signed form never makes a negative effect look better by redundancy.
            discounted = raw - np.abs(raw) * (1. - novelty)
            index = np.lexsort((pending, -raw, -discounted))[0]
            unit = int(pending[index])
            result.append(unit)
            remaining -= self.task.unit_costs[unit]
            pending = pending[pending != unit]
            # Sequential Gaussian conditioning also handles multi-entry units;
            # the independent residual means repeated factors are not noiseless.
            for entry in self.task.entries_for(unit):
                factor = self.factors[entry]
                cross = covariance @ factor
                covariance -= np.outer(cross, cross) / (self.noise + factor @ cross)
                covariance = (covariance + covariance.T) * .5
        return tuple(result)
