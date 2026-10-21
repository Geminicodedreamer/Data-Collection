from __future__ import annotations
import numpy as np

class UniformWithinMatrixAllocator:
    """Declared MAlocate-inspired port: public matrix selection + uniform draws.

    Unlike the original noisy trace-regression algorithm, this paid-truth port
    uses a supplied honest error bound and cached noiseless readings. It is
    intentionally named differently and does not claim original guarantees.
    Source: https://proceedings.mlr.press/v89/locatelli19a.html
    """
    implementation_label = "uniform-within-matrix bound-allocation adaptation"
    def __init__(self, matrix_entries, dimensions, rng, p=float("inf")):
        self.entries = [np.asarray(x, int) for x in matrix_entries]
        self.dimensions, self.rng, self.p = np.asarray(dimensions), rng, p
        if len(self.entries) != len(self.dimensions) or any(not len(x) for x in self.entries):
            raise ValueError("Nonempty matrix action spaces required")
        self.draws = np.zeros(len(self.entries), int)
    def draw(self, honest_error_bounds):
        bounds = np.asarray(honest_error_bounds, float)
        factor = np.ones(len(bounds)) if np.isinf(self.p) else np.maximum(1, self.draws)**(-1./self.p)
        priority = self.dimensions**2 * bounds * factor
        matrix = int(np.argmax(priority))
        entry = int(self.rng.choice(self.entries[matrix]))
        self.draws[matrix] += 1
        return matrix, entry
