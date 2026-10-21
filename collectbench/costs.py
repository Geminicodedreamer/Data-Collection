import numpy as np
from .utils import seed_for

def make_costs(count, model="unit", ratio=1., seed=0, coordinates=None):
    if not np.isfinite(ratio) or ratio < 1:
        raise ValueError("Cost ratio must be >=1")
    if model == "unit":
        return np.ones(count)
    if model == "independent":
        return np.random.default_rng(seed_for(seed, "costs")).uniform(1., ratio, count)
    if model == "public_coordinate":
        if coordinates is None:
            raise ValueError("Public coordinates required")
        return 1. + (ratio - 1.) * np.asarray(coordinates)[:, 1]
    raise ValueError(f"Unknown public cost model {model}")
