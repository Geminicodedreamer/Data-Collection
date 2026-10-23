"""PHS3 RBF-FD interpolation and location derivatives, as in DSPO.

Solves the same polynomial-augmented local RBF system used by the bundled
rbf.pde.fd.weight_matrix. A NumPy/SciPy solve removes its machine-specific
precompiled extensions. Every stencil uses training values only.
"""
from collections import Counter
from itertools import product
import numpy as np
from scipy.spatial import cKDTree


def powers(dimension, order):
    return [p for p in product(range(order+1), repeat=dimension) if sum(p) <= order]


class RBFFD:
    def __init__(self, neighbors=100, order=5, regularization=1e-12):
        self.neighbors, self.order = int(neighbors), int(order)
        self.regularization = float(regularization)
        self.effective_orders = Counter()

    def evaluate(self, coordinates, values, queries):
        coordinates, values, queries = map(lambda x: np.asarray(x, dtype=np.float64),
                                           (coordinates, values, queries))
        if not len(coordinates):
            raise ValueError("RBF-FD requires valid training nodes")
        active = np.ptp(coordinates, axis=0) > 1e-12
        result = np.empty((len(queries), values.shape[-1]))
        derivative = np.zeros((len(queries), values.shape[-1], coordinates.shape[-1]))
        if not np.any(active):
            result[:] = values.mean(axis=0)
            return result, derivative
        x, q = coordinates[:, active], queries[:, active]
        count = min(self.neighbors, len(x))
        tree = cKDTree(x)
        indices = np.asarray(tree.query(q, k=count)[1]).reshape(len(q), count)
        for i, (point, ids) in enumerate(zip(q, indices)):
            centers = x[ids]
            origin = centers.mean(axis=0)
            scale = max(float(np.max(np.linalg.norm(centers-origin, axis=1))), 1e-12)
            z, at = (centers-origin)/scale, (point-origin)/scale
            # Edge tiles can have enough nodes but too few distinct coordinates
            # along one axis for the requested polynomial basis (e.g. four
            # columns cannot support degree five). Adapt to training geometry.
            for order in range(self.order, -1, -1):
                exponents = np.asarray(powers(x.shape[1], order), dtype=int)
                if len(exponents) >= count:
                    continue
                polynomial = np.prod(z[:, None, :]**exponents[None], axis=-1)
                if np.linalg.matrix_rank(polynomial) == len(exponents):
                    break
            else:
                raise ValueError("No full-rank polynomial basis for RBF-FD training stencil")
            self.effective_orders[order] += 1
            distances = np.linalg.norm(z[:, None]-z[None], axis=-1)
            kernel = distances**3
            kernel += self.regularization*np.eye(count)
            system = np.block([[kernel, polynomial],
                [polynomial.T, np.zeros((len(exponents), len(exponents)))]])
            delta = at-z
            radial = np.linalg.norm(delta, axis=-1)
            rhs = [np.concatenate((radial**3, np.prod(at[None]**exponents, axis=-1)))]
            for axis in range(x.shape[1]):
                poly_grad = np.zeros(len(exponents))
                for j, exponent in enumerate(exponents):
                    if exponent[axis]:
                        lowered = exponent.copy()
                        lowered[axis] -= 1
                        poly_grad[j] = exponent[axis]*np.prod(at**lowered)
                rhs.append(np.concatenate((3*radial*delta[:, axis], poly_grad))/scale)
            try:
                weights = np.linalg.solve(system, np.stack(rhs, axis=-1))[:count]
            except np.linalg.LinAlgError as error:
                raise ValueError("Degenerate RBF-FD stencil; adjust neighbors/order") from error
            result[i] = weights[:, 0]@values[ids]
            derivative[i, :, active] = (weights[:, 1:].T@values[ids])
        return result, derivative
