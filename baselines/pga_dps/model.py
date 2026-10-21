"""Reference PGA-DPS MRI architecture transported to grouped direct acquisition.

Preserves per-round SampleNets, LSTM, reference DPS, and three proximal steps.
The complete original Fourier/MRI branch is retained in upstream/.
"""
import math
from types import SimpleNamespace
import torch
from torch import nn
from torch.nn import functional as F
from .runtime.vendor import load_source


def sampling_rounds(budget, prior_fraction, group_fraction):
    if budget == 0:
        return []
    first = min(budget, math.floor(budget * prior_fraction))
    group = max(1, math.floor(budget * group_fraction))
    sizes, remaining = [first], budget-first
    while remaining:
        sizes.append(min(group, remaining))
        remaining -= sizes[-1]
    return sizes


class Proximal(nn.Module):
    """Three unfolded proximal-gradient steps from the reference reconstruction."""
    def __init__(self, features):
        super().__init__()
        self.alpha = nn.ModuleList([nn.Conv2d(features, features, 3, padding=1) for _ in range(3)])
        self.prox = nn.ModuleList([nn.Sequential(
            nn.Conv2d(features, 16, 3, padding=1), nn.ReLU(),
            nn.Conv2d(16, 16, 3, padding=1), nn.ReLU(),
            nn.Conv2d(16, 16, 3, padding=1), nn.ReLU(),
            nn.Conv2d(16, features, 3, padding=1)) for _ in range(3)])

    def forward(self, observed, mask):
        state0 = self.alpha[0](observed)
        image = self.prox[0](state0)
        for step in (1, 2):
            image = self.prox[step](image-self.alpha[step](image*mask)+state0)
        return image


class PGADPSModel(nn.Module):
    def __init__(self, layout, config):
        super().__init__()
        self.layout, self.config = layout, dict(config)
        self.width = int(config.get("width", 64))
        self.logit_parameter = nn.Parameter(torch.randn(layout.units)/4)
        count = max(len(self.rounds(k)) for k in range(1, layout.units+1))
        self.proximal = nn.ModuleList([Proximal(layout.features) for _ in range(count)])
        self.sample_net = nn.ModuleList([nn.Sequential(
            nn.Conv2d(layout.features, 16, 3), nn.ReLU(),
            nn.Conv2d(16, 32, 3), nn.ReLU(),
            nn.Conv2d(32, self.width, 3), nn.ReLU(),
            nn.AdaptiveAvgPool2d(1), nn.Flatten()) for _ in range(count)])
        self.lstm = nn.LSTM(self.width+layout.units, self.width, num_layers=1)
        self.final_fc = nn.ModuleList([nn.Linear(self.width, layout.units) for _ in range(count)])
        source = load_source("dps", "upstream/MRI_Reconstruction/DPSLayerMemory.py")
        self.dps = source.DPS(SimpleNamespace(mux_in=layout.units,
            temperature=config["temperature"], device="cpu", batch_size=1))
        discriminator = load_source("discriminator", "vendor/discriminator.py")
        self.discriminator = discriminator.Discriminator(SimpleNamespace(device="cpu", features=layout.features))

    def rounds(self, budget):
        return sampling_rounds(budget, self.config["prior_fraction"], self.config["group_fraction"])

    def iter_acquire_and_reconstruct(self, budget, eligible, acquire):
        device = self.logit_parameter.device
        h, w = self.layout.grid_shape
        self.dps.device = device
        self.dps.initialize_sample_memory()
        mask = torch.zeros(self.layout.units, device=device)
        values = torch.zeros(self.layout.units, self.layout.features, device=device)
        hidden = torch.zeros(1, 1, self.width, device=device)
        cell = hidden.clone()
        outputs = []
        for stage, count in enumerate(self.rounds(budget)):
            logits = self.logit_parameter if stage == 0 else self.final_fc[stage](hidden[0, 0])
            available = eligible & ~(mask.detach() > .5)
            logits = logits.masked_fill(~available, -torch.inf)
            previous = mask
            # The reference zero-sized DPS tensor cannot be indexed. Retain
            # the zero-prior round while bypassing that unsupported call.
            if count:
                mask = self.dps(logits[None], count)[0]
            values = acquire(mask, previous, values)
            image = values.T.reshape(1, self.layout.features, h, w)
            image = self.proximal[stage](image, mask.reshape(1, 1, h, w))
            outputs.append(image.reshape(self.layout.features, -1).T)
            # Preserve valid convolutions; pad only the encoder input for thin fields.
            padded = F.pad(image, (0, max(0, 7-w), 0, max(0, 7-h)))
            context = self.sample_net[stage](padded).unsqueeze(0)
            recurrent_input = torch.cat((context, mask[None, None]), dim=-1)
            _, (hidden, cell) = self.lstm(recurrent_input, (hidden, cell))
            yield outputs[-1], mask, stage
        if not outputs:
            image = values.T.reshape(1, self.layout.features, h, w)
            outputs = [self.proximal[0](image, mask.reshape(1, 1, h, w)).reshape(self.layout.features, -1).T]
            yield outputs[-1], mask, 0

    def acquire_and_reconstruct(self, budget, eligible, acquire):
        outputs, mask = [], None
        for output, mask, stage in self.iter_acquire_and_reconstruct(budget, eligible, acquire):
            outputs.append(output)
        return outputs, mask
