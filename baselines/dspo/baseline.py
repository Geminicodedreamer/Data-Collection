"""DSPO alternating network fitting and implicit RBF-FD placement gradients.

Restores the reference MLP branch's multi-epoch inner training and location
updates. Official train records are divided into disjoint inner/outer folds.
Official test values are never used to learn a location.
"""
from collections import Counter
from copy import deepcopy
import numpy as np
import torch
from .model import DSPOModel
from .rbf_fd import RBFFD
from .runtime.data import Selection, grid_coordinates, budget_count
from .runtime.torch_support import TorchBaseline, masked_mse, unique_projection, project_box_


class DSPO(TorchBaseline):
    name = "dspo"
    requires_outer = True

    def build_model(self):
        coordinates = torch.as_tensor(grid_coordinates(self.layout.grid_shape))
        return DSPOModel(self.layout, coordinates, self.config)

    def interpolated(self, tile):
        k = min(self.model.capacity, budget_count(int(tile.problem.eligible.sum()), self.config["rate"]))
        positions = self.model.positions[:k].detach().cpu().numpy()
        interpolator = RBFFD(self.config["rbf_neighbors"], self.config["rbf_order"],
                             self.config["rbf_regularization"])
        readings = np.zeros((self.model.capacity, self.layout.features), dtype=np.float32)
        derivative = np.zeros((*readings.shape, 2), dtype=np.float32)
        for feature in range(self.layout.features):
            valid = tile.entry_valid[:, feature]
            if k and valid.any():
                values, gradients = interpolator.evaluate(tile.problem.coordinates[valid],
                    tile.reference[valid, feature:feature+1], positions)
                readings[:k, feature] = values[:, 0]
                derivative[:k, feature] = gradients[:, 0]
        self.rbffd_order_counts.update(interpolator.effective_orders)
        return torch.as_tensor(readings, device=self.device), torch.as_tensor(derivative, device=self.device)

    def loss(self, tile, readings):
        prediction = self.model.reconstructor(readings.reshape(1, -1)).reshape(-1, self.layout.features)
        target = torch.as_tensor(tile.reference, device=self.device)
        valid = torch.as_tensor(tile.entry_valid, device=self.device)
        return masked_mse(prediction, target, valid)

    def fit(self, training_factory, outer_factory=None):
        if outer_factory is None:
            raise ValueError("DSPO requires disjoint training folds")
        self.rbffd_order_counts = Counter()
        history, best, best_state, worse = [], float("inf"), None, 0
        location_optimizer = torch.optim.Adam([self.model.positions], lr=self.config["placement_lr"])
        for outer in range(self.config["placement_iterations"]):
            # RBF values remain fixed throughout one complete inner optimization.
            train = [(tile, self.interpolated(tile)[0].detach()) for tile in training_factory()]
            heldout = list(outer_factory())
            if not train or not heldout:
                raise ValueError("DSPO needs nonempty disjoint training-record folds")
            if {t.sample_id for t, _ in train} & {t.sample_id for t in heldout}:
                raise ValueError("DSPO inner/outer records overlap")
            optimizer = torch.optim.Adam(self.model.reconstructor.parameters(), lr=self.config["learning_rate"])
            scheduler = torch.optim.lr_scheduler.ExponentialLR(optimizer, gamma=self.config["lr_gamma"])
            self.model.reconstructor.train()
            for epoch in range(self.config["inner_epochs"]):
                losses = []
                for tile, readings in train:
                    optimizer.zero_grad(set_to_none=True)
                    loss = self.loss(tile, readings)
                    if not torch.isfinite(loss):
                        raise FloatingPointError("Non-finite DSPO reconstruction loss")
                    loss.backward()
                    optimizer.step()
                    losses.append(float(loss.detach().cpu()))
                scheduler.step()
                history.append(dict(stage="full_inner_fit", placement=outer, epoch=epoch,
                                    loss=float(np.mean(losses))))
            self.model.reconstructor.eval()
            gradient = torch.zeros_like(self.model.positions)
            score = 0.
            for tile in heldout:
                readings, dydx = self.interpolated(tile)
                readings = readings.detach().requires_grad_(True)
                loss = self.loss(tile, readings)
                dy = torch.autograd.grad(loss, readings)[0]
                stabilization = self.config["gradient_stabilization"]
                if stabilization:
                    dydx = dydx+torch.where(dydx > 0, stabilization, -stabilization)
                k = min(self.model.capacity, budget_count(int(tile.problem.eligible.sum()), self.config["rate"]))
                active_readings = torch.arange(self.model.capacity, device=self.device)[:, None] < k
                active_features = torch.as_tensor(tile.entry_valid.any(axis=0), device=self.device)[None]
                dydx = dydx*(active_readings & active_features)[..., None]
                gradient += (dy[..., None]*dydx).sum(dim=1)/len(heldout)
                score += float(loss.detach().cpu())/len(heldout)
            if not np.isfinite(score) or not torch.isfinite(gradient).all():
                raise FloatingPointError("Non-finite DSPO location objective/gradient")
            if score < best:
                best, best_state, worse = score, deepcopy(self.model.state_dict()), 0
            else:
                worse += 1
            history.append(dict(stage="rbffd_chain_rule_location", placement=outer, loss=score))
            location_optimizer.zero_grad(set_to_none=True)
            self.model.positions.grad = gradient
            previous_positions = self.model.positions.detach().clone()
            location_optimizer.step()
            # The reference revised Adam reflects out-of-domain updates before
            # the final box projection (optim_x_adam_revise in the native code).
            with torch.no_grad():
                step = previous_positions-self.model.positions
                reflected = previous_positions+3*step
                outside = (self.model.positions < 0) | (self.model.positions > 1)
                self.model.positions.copy_(torch.where(outside, reflected, self.model.positions))
            project_box_(self.model.positions, self.layout.grid_shape)
            if worse >= self.config["rollback_patience"]:
                self.model.load_state_dict(best_state)
                worse = 0
        self.model.load_state_dict(best_state)
        self.model.eval()
        history.append(dict(stage="rbffd_stencil_geometry", configured_order=self.config["rbf_order"],
                            effective_order_counts=dict(self.rbffd_order_counts)))
        return history

    @torch.no_grad()
    def select(self, problem, oracle, budget, rng):
        if budget > self.model.capacity:
            raise ValueError("DSPO MLP has a fixed input budget; fit a checkpoint at this rate")
        self.model.eval()
        ids = unique_projection(self.model.positions.cpu().numpy(), problem, budget)
        values = oracle.acquire(ids)
        readings = torch.zeros((self.model.capacity, self.layout.features), device=self.device)
        readings[:budget] = torch.as_tensor(values, device=self.device)
        prediction = self.model.reconstructor(readings.reshape(1, -1)).reshape(problem.size, problem.features)
        return Selection(ids, prediction.cpu().numpy(), dict(acquisition="reference_alternating_rbffd_mlp",
            interpolation="phs3_polynomial_augmented_rbffd", inner_epochs=self.config["inner_epochs"]))


Baseline = DSPO
