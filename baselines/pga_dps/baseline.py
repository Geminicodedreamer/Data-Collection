"""PGA-DPS with the reference sampler, LSTM, and multistage proximal network."""
import numpy as np
import torch
from torch.nn import functional as F
from .model import PGADPSModel
from .runtime.data import Selection, budget_count
from .runtime.torch_support import TorchBaseline, tile_tensors, masked_mse


class PGADPS(TorchBaseline):
    name = "pga_dps"

    def build_model(self):
        return PGADPSModel(self.layout, self.config)

    def training_loss(self, tile, rng, other=None):
        _, target, valid, eligible = tile_tensors(tile, self.device)
        budget = budget_count(int(eligible.sum()), self.config["rate"])
        outputs, _ = self.model.acquire_and_reconstruct(budget, eligible,
            lambda mask, previous, values: target*mask[:, None])
        return torch.stack([masked_mse(output, target, valid) for output in outputs]).mean()

    def fit(self, training_factory, outer_factory=None):
        critic = self.model.discriminator
        other = [p for name, p in self.model.named_parameters()
                 if name != "logit_parameter" and not name.startswith("discriminator.")]
        generator = torch.optim.Adam([
            {"params": other, "lr": self.config["learning_rate"]},
            {"params": [self.model.logit_parameter], "lr": self.config["logit_learning_rate"]}], eps=1e-7)
        discriminator = torch.optim.Adam(critic.parameters(), lr=self.config["learning_rate"], eps=1e-7)
        history = []
        h, w = self.layout.grid_shape
        for epoch in range(self.config["epochs"]):
            self.model.train()
            generator_losses, critic_losses = [], []
            for tile in training_factory():
                _, target, valid, eligible = tile_tensors(tile, self.device)
                budget = budget_count(int(eligible.sum()), self.config["rate"])
                acquire = lambda mask, previous, values: target*mask[:, None]
                with torch.no_grad():
                    outputs, _ = self.model.acquire_and_reconstruct(budget, eligible, acquire)
                def images(values):
                    return torch.stack([value.T.reshape(self.layout.features, h, w) for value in values])
                truth = images([target]*len(outputs))
                validity = images([valid]*len(outputs))
                for p in critic.parameters():
                    p.requires_grad_(True)
                discriminator.zero_grad(set_to_none=True)
                fake = images(outputs)*validity
                labels, features = critic(torch.cat((truth, fake)))
                truth_labels = torch.cat((torch.ones_like(labels[:len(outputs)]),
                                          torch.zeros_like(labels[len(outputs):])))
                critic_loss = F.binary_cross_entropy(labels, truth_labels)
                if not torch.isfinite(critic_loss):
                    raise FloatingPointError("Non-finite PGA-DPS discriminator loss")
                critic_loss.backward()
                discriminator.step()
                real_features = features[:len(outputs)].detach()
                for p in critic.parameters():
                    p.requires_grad_(False)
                generator.zero_grad(set_to_none=True)
                outputs, _ = self.model.acquire_and_reconstruct(budget, eligible, acquire)
                labels, fake_features = critic(images(outputs)*validity)
                mse = torch.stack([masked_mse(output, target, valid) for output in outputs]).mean()
                loss = (self.config["weight_mse"]*mse
                    +self.config["weight_disc"]*F.binary_cross_entropy(labels, torch.ones_like(labels))
                    +self.config["weight_disc_features"]*F.mse_loss(fake_features, real_features))
                if not torch.isfinite(loss):
                    raise FloatingPointError("Non-finite PGA-DPS generator loss")
                loss.backward()
                generator.step()
                generator_losses.append(float(loss.detach().cpu()))
                critic_losses.append(float(critic_loss.detach().cpu()))
            if not generator_losses:
                raise ValueError("No training fields")
            history.append(dict(epoch=epoch, reconstruction=float(np.mean(generator_losses)),
                                discriminator=float(np.mean(critic_losses))))
        self.model.eval()
        return history

    def iter_select(self, problem, oracle, budget, rng):
        with torch.no_grad():
            self.model.eval()
            eligible = torch.as_tensor(problem.eligible, device=self.device)
            def acquire(mask, previous, values):
                ids = torch.nonzero((mask > .5) & ~(previous > .5)).flatten()
                readings = oracle.acquire(ids.cpu().numpy())
                updated = values.clone()
                updated[ids] = torch.as_tensor(readings, device=self.device)
                return updated
            for output, mask, stage in self.model.iter_acquire_and_reconstruct(budget, eligible, acquire):
                ids, _ = oracle.observed()
                yield Selection(np.asarray(ids), output.cpu().numpy(),
                    dict(acquisition="reference_dps_lstm_multistage_proximal",stage=stage,
                         round_sizes=self.model.rounds(budget),observation_operator="direct_grouped"))

    def select(self, problem, oracle, budget, rng):
        final = None
        for final in self.iter_select(problem, oracle, budget, rng):
            pass
        if final is None:
            raise RuntimeError("PGA-DPS produced no reconstruction boundary")
        return final


Baseline = PGADPS
