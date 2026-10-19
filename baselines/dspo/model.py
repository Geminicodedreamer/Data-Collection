"""The author's DSPO MLP reconstruction branch and sensor coordinates."""
import numpy as np
import torch
from torch import nn
from .runtime.data import budget_count
from .runtime.vendor import load_source


class DSPOModel(nn.Module):
    def __init__(self, layout, coordinates, config):
        super().__init__()
        # One extra slot accommodates global largest-remainder edge quotas.
        self.capacity = min(layout.units, budget_count(layout.units, config["rate"])+1)
        rng = np.random.default_rng(config["seed"])
        order = rng.permutation(layout.units)[:self.capacity]
        self.positions = nn.Parameter(coordinates[order].clone())
        reference = load_source("mlp", "upstream/model/mlp.py")
        self.reconstructor = reference.MLP([self.capacity*layout.features, 64, 64, 64,
                                           layout.units*layout.features])
