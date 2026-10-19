"""Reference PhySense flow matching followed by projected placement optimization."""
import numpy as np
import torch
from .model import PhySenseModel
from .runtime.data import Selection, grid_coordinates, budget_count
from .runtime.torch_support import (TorchBaseline, tile_tensors, masked_mse,
    sample_training_field, project_box_, unique_projection, separation_loss)


class PhySense(TorchBaseline):
    name = "physense"

    def build_model(self):
        coordinates = torch.as_tensor(grid_coordinates(self.layout.grid_shape))
        return PhySenseModel(self.layout, coordinates, self.config)

    def flow_loss(self, tile, optimized):
        coordinates, target, valid, eligible = tile_tensors(tile, self.device)
        k = budget_count(int(eligible.sum()), self.config["rate"])
        if optimized:
            positions = self.model.positions[:k]
            readings = sample_training_field(target, valid, positions, tile.problem.grid_shape)
        else:
            ids = torch.nonzero(eligible).flatten()
            ids = ids[torch.randperm(len(ids), device=self.device)[:k]]
            positions, readings = coordinates[ids], target[ids]
        noise = torch.randn_like(target)
        time = torch.sigmoid(torch.randn((), device=self.device))
        state = (1-time)*noise+time*target
        predicted = self.model.flow(state, time, positions, readings, valid)
        loss = masked_mse(predicted, target-noise, valid)
        if optimized and self.config.get("repulsion", 0):
            loss = loss+self.config["repulsion"]*separation_loss(positions)
        return loss

    def fit(self, training_factory, outer_factory=None):
        history = []
        optimizer = torch.optim.Adam(self.model.flow.parameters(), lr=self.config["learning_rate"])
        scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, self.config["pretrain_epochs"])
        for epoch in range(self.config["pretrain_epochs"]):
            self.model.flow.train()
            losses = []
            for tile in training_factory():
                optimizer.zero_grad(set_to_none=True)
                loss = self.flow_loss(tile, False)
                if not torch.isfinite(loss):
                    raise FloatingPointError("Non-finite PhySense reconstruction loss")
                loss.backward()
                optimizer.step()
                losses.append(float(loss.detach().cpu()))
            if not losses:
                raise ValueError("No training fields")
            scheduler.step()
            history.append(dict(stage="reference_flow_matching", epoch=epoch, loss=float(np.mean(losses))))
        self.model.flow.eval()
        for parameter in self.model.flow.parameters():
            parameter.requires_grad_(False)
        optimizer = torch.optim.Adam([self.model.positions], lr=self.config["placement_lr"])
        scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, self.config["placement_epochs"])
        for epoch in range(self.config["placement_epochs"]):
            losses = []
            for tile in training_factory():
                optimizer.zero_grad(set_to_none=True)
                loss = self.flow_loss(tile, True)
                if not torch.isfinite(loss):
                    raise FloatingPointError("Non-finite PhySense placement loss")
                loss.backward()
                optimizer.step()
                project_box_(self.model.positions, self.layout.grid_shape)
                losses.append(float(loss.detach().cpu()))
            if not losses:
                raise ValueError("No placement training fields")
            scheduler.step()
            history.append(dict(stage="projected_flow_matching_placement", epoch=epoch, loss=float(np.mean(losses))))
        self.model.eval()
        return history

    @torch.no_grad()
    def select(self, problem, oracle, budget, rng):
        self.model.eval()
        ids = unique_projection(self.model.positions.cpu().numpy(), problem, budget)
        readings = oracle.acquire(ids)
        positions = torch.as_tensor(problem.coordinates[ids], device=self.device)
        observed = torch.as_tensor(readings, device=self.device)
        generator = torch.Generator(device=self.device).manual_seed(int(rng.integers(2**31)))
        noise = torch.randn((problem.size, problem.features), generator=generator, device=self.device)
        # Eligibility, rather than hidden values, supplies the geometry/land mask.
        valid = torch.as_tensor(problem.eligible, device=self.device)[:, None].expand(-1, problem.features)
        prediction = self.model.flow.integrate(positions, observed, noise, valid, self.config["flow_steps"])
        return Selection(ids, prediction.cpu().numpy(), dict(acquisition="projected_reference_physense",
            transformer_depth=self.config["depth"], geometry="normalized_index_lattice"))


Baseline = PhySense
