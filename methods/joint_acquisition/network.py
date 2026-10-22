"""Shared masked field encoder, reconstruction decoder, and group-impact head."""
from __future__ import annotations

import torch
from torch import nn

FEATURES = (
    "row", "column", "channel", "observed", "paid_value", "prior_mean",
    "prior_std", "fine_residual", "coarse_residual", "global_residual",
    "fine_coverage", "coarse_coverage", "global_coverage", "unit_price",
    "budget_remaining", "unit_payload_fraction",
)


class JointNetwork(nn.Module):
    def __init__(self, hidden=64):
        super().__init__()
        self.encoder = nn.Sequential(nn.Linear(len(FEATURES), hidden), nn.SiLU(),
                                     nn.Linear(hidden, hidden), nn.SiLU())
        self.context = nn.Sequential(nn.Linear(2 * hidden, hidden), nn.SiLU())
        self.decoder = nn.Linear(hidden, 2)
        # Signed change: a new observation can worsen other entries' estimates.
        self.impact = nn.Sequential(nn.Linear(3 * hidden + 6, hidden), nn.SiLU(),
                                    nn.Linear(hidden, 1))
        nn.init.zeros_(self.decoder.weight)
        nn.init.zeros_(self.decoder.bias)

    def forward(self, features, observed):
        encoded = self.encoder(features)
        weights = observed.float()[:, None]
        context = (encoded * weights).sum(0) / weights.sum().clamp_min(1.)
        hidden = self.context(torch.cat((encoded, context.expand_as(encoded)), -1))
        decoded = self.decoder(hidden)
        mean = features[:, 5] + decoded[:, 0]
        std = features[:, 6] * torch.exp(decoded[:, 1].clamp(-3., 3.))
        return hidden, mean, std.clamp_min(1e-4)

    def pool(self, hidden, unit_index, groups, n_units):
        """Pool entry->unit and entry->group; no dense entry-by-entry graph."""
        pooled = hidden.new_zeros((n_units, hidden.shape[-1]))
        pooled.index_add_(0, unit_index, hidden)
        counts = torch.bincount(unit_index, minlength=n_units).clamp_min(1)
        pooled = pooled / counts[:, None]
        group_hidden = torch.stack([hidden[g].mean(0) for g in groups])
        return pooled, group_hidden, hidden.mean(0)

    def impacts(self, hidden, unit_index, groups, units, extras, n_units, context=None):
        pooled, group_hidden, global_hidden = self.pool(hidden, unit_index, groups, n_units) if context is None else context
        unit_hidden = pooled[units]
        shape = (len(units), len(groups), hidden.shape[-1])
        joined = torch.cat((unit_hidden[:, None].expand(shape),
                            group_hidden[None].expand(shape),
                            global_hidden.expand(shape), extras), -1)
        return self.impact(joined).squeeze(-1)
