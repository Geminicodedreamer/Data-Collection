"""PyTorch utilities loaded only for neural baseline fit/select commands."""
from __future__ import annotations
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from .data import Layout, Problem, Tile



def tile_tensors(tile: Tile, device):
    return (torch.as_tensor(tile.problem.coordinates, device=device),
            torch.as_tensor(tile.reference, device=device),
            torch.as_tensor(tile.entry_valid, device=device),
            torch.as_tensor(tile.problem.eligible, device=device))

def masked_mse(prediction, target, valid):
    weights = valid.to(prediction.dtype)
    return ((prediction-target).square()*weights).sum() / weights.sum().clamp_min(1)

def sample_training_field(target, entry_valid, positions, grid_shape):
    """Differentiable interpolation of TRAINING references, never test references."""
    h, w = grid_shape
    channels = target.shape[-1]
    field = target.T.reshape(1, channels, h, w)
    validity = entry_valid.to(target.dtype).T.reshape(1, channels, h, w)
    grid = (positions*2-1).reshape(1, 1, -1, 2)
    numerator = F.grid_sample(field*validity, grid, align_corners=True, padding_mode="border")
    denominator = F.grid_sample(validity, grid, align_corners=True, padding_mode="border")
    return (numerator / denominator.clamp_min(1e-6)).reshape(channels, -1).T


def project_box_(positions, grid_shape):
    with torch.no_grad():
        positions.clamp_(0, 1)
        if grid_shape[1] == 1:
            positions[:, 0] = 0.5
        if grid_shape[0] == 1:
            positions[:, 1] = 0.5

def unique_projection(positions: np.ndarray, problem: Problem, count: int) -> np.ndarray:
    """Map continuous sensors to distinct, truly available acquisition units."""
    available = np.flatnonzero(problem.eligible).tolist()
    if count > len(available):
        raise ValueError("Too few eligible units for the optimized placement")
    output = []
    for position in positions[:count]:
        distances = np.sum((problem.coordinates[available]-position)**2, axis=1)
        chosen = int(np.argmin(distances))
        output.append(available.pop(chosen))
    return np.asarray(output, dtype=np.int64)

def separation_loss(positions, minimum: float = 0.02):
    if len(positions) < 2:
        return positions.sum()*0
    distances = torch.cdist(positions, positions)
    mask = ~torch.eye(len(positions), device=positions.device, dtype=torch.bool)
    return F.relu(minimum-distances[mask]).square().mean()

class TorchBaseline:
    name = "abstract"
    requires_outer = False
    def __init__(self, layout: Layout, config: dict, device: str = "cpu"):
        self.layout, self.config = layout, dict(config)
        self.device = torch.device(device)
        torch.manual_seed(int(config.get("seed", 0)))
        self.model = self.build_model().to(self.device)



    def save(self, path: Path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        torch.save(dict(format_version=2, method=self.name, layout=self.layout.as_dict(),
                        config=self.config, state=self.model.state_dict()), path)

    @classmethod
    def load(cls, path: Path, device: str = "cpu"):
        state = torch.load(path, map_location=device, weights_only=True)
        if state.get("method") != cls.name or state.get("format_version") != 2:
            raise ValueError("Checkpoint belongs to a different method/format")
        instance = cls(Layout.from_dict(state["layout"]), state["config"], device)
        instance.model.load_state_dict(state["state"])
        instance.model.eval()
        return instance
