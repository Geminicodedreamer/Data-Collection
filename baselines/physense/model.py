"""Full twelve-block reference PhySense transformer and direct-field interface."""
from types import SimpleNamespace
import math
import torch
from torch import nn
from torch.nn import functional as F
from .runtime.vendor import load_source


class ConditionalFlow(nn.Module):
    def __init__(self, layout, config):
        super().__init__()
        self.layout = layout
        h, w = layout.grid_shape
        ph, pw = tuple(config.get("patch_size", [3, 3]))
        self.padded_shape = (math.ceil(h/ph)*ph, math.ceil(w/pw)*pw)
        source = load_source("physense_full", "vendor/physense.py")
        args = SimpleNamespace(model=SimpleNamespace(image_size=self.padded_shape,
            patch_size=(ph, pw), in_channels=layout.features+1, out_channels=layout.features))
        dim = config["width"]
        self.net = source.Model(dim=dim, depth=config["depth"], heads=config["heads"],
            mlp_dim=dim, dim_head=config["head_dim"], out_channels=layout.features, args=args)

    def field(self, values):
        h, w = self.layout.grid_shape
        hp, wp = self.padded_shape
        field = values.T.reshape(1, self.layout.features, h, w)
        return F.pad(field, (0, wp-w, 0, hp-h)).permute(0, 2, 3, 1)

    def sensor_embedding(self, positions):
        h, w = self.layout.grid_shape
        hp, wp = self.padded_shape
        scale = positions.new_tensor([(w-1)/max(1, wp-1), (h-1)/max(1, hp-1)])
        grid = (positions*scale*2-1).reshape(1, 1, -1, 2)
        if len(positions) == 0:
            return self.net.pos.new_zeros(1, 0, self.net.ref*self.net.ref)
        embedded = F.grid_sample(self.net.pos.permute(0, 3, 1, 2), grid, align_corners=True)
        return embedded[0, :, 0].T[None]

    def forward(self, state, time, sensor_coords, readings, valid):
        h, w = self.layout.grid_shape
        condition = self.field(valid.all(-1, keepdim=True).expand(-1, self.layout.features).to(state.dtype))
        condition = condition[..., :1]
        inputs = torch.cat((self.field(state), condition), dim=-1)
        # Independent records have no shared physical timestamp. Zero context
        # preserves the reference real-time embedding without inventing ordering.
        real_time = state.new_zeros(1, 2)
        output = self.net(inputs, time.reshape(1), real_time, None, None,
            readings[None], self.sensor_embedding(sensor_coords))
        return output[0, :h, :w].reshape(-1, self.layout.features)

    def integrate(self, sensor_coords, readings, noise, valid, steps):
        state = noise
        for step in range(steps):
            time = state.new_tensor(step/steps)
            state = state+self(state, time, sensor_coords, readings, valid)/steps
        return state


class PhySenseModel(nn.Module):
    def __init__(self, layout, coordinates, config):
        super().__init__()
        self.flow = ConditionalFlow(layout, config)
        self.positions = nn.Parameter(coordinates[torch.randperm(layout.units)].clone())
