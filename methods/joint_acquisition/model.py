from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
import time

import numpy as np
import torch
from scipy.special import erfc

from collectbench.contracts import ObservedState, QualityContract, QualityGroup
from collectbench.quality import deliver
from collectbench.utils import atomic_json, file_hash, read_json
from methods.quality_acquisition.candidates import HistoricalModel
from .network import JointNetwork, FEATURES


@dataclass
class FieldState:
    prediction: np.ndarray
    std: np.ndarray  # normalized units
    group_risks: np.ndarray  # fixed-denominator expected loss, not a certificate
    hidden: torch.Tensor
    features: np.ndarray
    mean: np.ndarray
    factors: np.ndarray
    covariance: np.ndarray
    prior_std: np.ndarray
    impact_context: tuple | None = None


def reveal(task, state, unit, values):
    """Pure state transition used for training/planning; never calls the oracle."""
    if state.purchased[unit]:
        raise ValueError("Cannot plan to buy an already purchased unit")
    ids = task.entries_for(unit)
    result = state.values.copy()
    result[ids] = values
    purchased = state.purchased.copy()
    purchased[unit] = True
    return ObservedState(result, purchased, state.cost_total + task.unit_costs[unit],
                         state.version + 1)


def reveal_batch(task, state, units, table):
    """One hypothetical transaction; copy the full field once per batch."""
    units = np.asarray(units, int)
    if len(np.unique(units)) != len(units) or np.any(state.purchased[units]):
        raise ValueError("Hypothetical batch repeats an already purchased unit")
    entries = np.concatenate([task.entries_for(int(unit)) for unit in units])
    values = state.values.copy()
    values[entries] = table[entries]
    purchased = state.purchased.copy()
    purchased[units] = True
    return ObservedState(values, purchased, state.cost_total + float(task.unit_costs[units].sum()),
                         state.version + 1)


def group_losses(task, prediction, truth):
    loss = np.abs(prediction - truth) / task.scales
    if task.quality_contract.loss == "exceedance":
        loss = (loss > task.quality_contract.tolerance).astype(float)
    return np.array([loss[g.entries].mean() for g in task.quality_contract.groups])


def subset_units(task, truth, maximum, rng):
    """Bound training memory by keeping whole payloads, never altering their values."""
    if task.n_units <= maximum:
        return task, truth
    units = np.sort(rng.choice(task.n_units, maximum, replace=False))
    entries = np.flatnonzero(np.isin(task.unit_of_entry, units))
    inverse = np.full(task.n_entries, -1, int)
    inverse[entries] = np.arange(len(entries))
    groups = []
    for group in task.quality_contract.groups:
        ids = inverse[group.entries]
        ids = ids[ids >= 0]
        if len(ids):
            groups.append(QualityGroup(group.name, ids, group.epsilon))
    selected = replace(task, target_ids=task.target_ids[entries],
                       unit_of_entry=np.searchsorted(units, task.unit_of_entry[entries]),
                       unit_costs=task.unit_costs[units], columns=task.columns[entries],
                       means=task.means[entries], scales=task.scales[entries],
                       coordinates=task.coordinates[units], initial_units=(),
                       budget_cap=float(task.unit_costs[units].sum()),
                       quality_contract=replace(task.quality_contract, groups=tuple(groups)))
    return selected, truth[entries]


class JointModel:
    """A train-only prior and jointly trained masked decoder / acquisition head.

    Neither predict_and_sample nor infer accepts a hidden reference. Counterfactual
    targets exist only in fit(), on the training split. Gaussian uncertainty is a
    planning model; statistical acceptance remains the runner's verifier's job.
    """
    def __init__(self, prior, network, metadata, device="cpu"):
        self.device = torch.device(device)
        if self.device.type not in ("cpu", "cuda"):
            raise ValueError("JAR supports explicit cpu or cuda devices")
        if self.device.type == "cuda" and not torch.cuda.is_available():
            raise RuntimeError("CUDA requested for JAR but no CUDA device is available")
        self.prior, self.network, self.metadata = prior, network.to(self.device).eval(), dict(metadata)
        self.config = dict(metadata["training_config"])
        self._cache_key, self._cache = None, None
        self._layout_key, self._layout = None, None
        self._impact_layout_key, self._impact_layout = None, None

    def _geometry(self, task):
        if self._layout_key == task.hash:
            return self._layout
        grid = np.array(np.unravel_index(task.target_ids, task.shape)).T.astype(float)
        grid /= np.maximum(np.asarray(task.shape) - 1, 1)
        position = np.zeros((task.n_entries, 3))
        position[:, 0] = grid[:, 0]
        position[:, 1] = grid[:, 1] if len(task.shape) == 3 else 0.
        position[:, 2] = grid[:, -1]
        pools = []
        for bins in (16, 4, 1):
            keys = np.column_stack((task.columns,
                np.minimum((position[:, :2] * bins).astype(int), bins - 1)))
            _, index = np.unique(keys, axis=0, return_inverse=True)
            pools.append((index, np.bincount(index)))
        payload = np.bincount(task.unit_of_entry, minlength=task.n_units)
        self._layout_key, self._layout = task.hash, (position, pools, payload)
        return self._layout

    def _features(self, task, state):
        if self.metadata["dataset"] != task.dataset or self.metadata["normalization_hash"] != task.public_metadata["normalization_hash"]:
            raise ValueError("Joint checkpoint dataset or normalization differs from task")
        expected_mask = state.purchased[task.unit_of_entry]
        if not np.array_equal(state.mask, expected_mask):
            raise ValueError("Visible values must equal the purchased unit payloads")
        center, factors = self.prior.mapped(task)
        mask = state.mask
        noise = self.prior.residual_std
        design = factors[mask]
        paid = np.zeros(task.n_entries)
        paid[mask] = (state.values[mask] - task.means[mask]) / task.scales[mask]
        precision = np.eye(factors.shape[1]) + design.T @ design / noise**2
        covariance = np.linalg.inv(precision)
        latent = covariance @ (design.T @ (paid[mask] - center[mask]) / noise**2)
        mean = center + factors @ latent
        std = np.sqrt(np.maximum(noise**2 + np.einsum("ij,jk,ik->i", factors, covariance, factors), 1e-8))
        position, pools, payload = self._geometry(task)
        residual = np.where(mask, paid - mean, 0.)
        local = []
        # Fine/coarse spatial or temporal bins retain channel identity. The last
        # pool spans the record; purchase rounds are not physical time indices.
        for index, size in pools:
            known = np.bincount(index, weights=mask)
            total = np.bincount(index, weights=residual)
            local.append((total[index] / np.maximum(known[index], 1), known[index] / size[index]))
        if self.config.get("kind") == "joint_no_local":
            local = [(np.zeros(task.n_entries), np.zeros(task.n_entries)) for _ in local]
        features = np.column_stack((position, mask, paid, mean, std,
            *[x[0] for x in local], *[x[1] for x in local],
            task.unit_costs[task.unit_of_entry] / np.mean(task.unit_costs),
            np.full(task.n_entries, max(0., task.budget_cap - state.cost_total) / task.cost_full),
            payload[task.unit_of_entry] / task.n_entries))
        return features.astype(np.float32), mean, factors, covariance, std

    def _forward(self, task, state):
        features, mean, factors, covariance, prior_std = self._features(task, state)
        mask = torch.as_tensor(state.mask, device=self.device)
        hidden, prediction, std = self.network(torch.as_tensor(features, device=self.device), mask)
        # Match training predictions to delivery (domain clipping + paid writeback).
        lower, upper = task.bounds if task.bounds is not None else (-np.inf, np.inf)
        lower = torch.tensor((lower - task.means) / task.scales, dtype=torch.float32, device=self.device)
        upper = torch.tensor((upper - task.means) / task.scales, dtype=torch.float32, device=self.device)
        prediction = torch.maximum(lower, torch.minimum(upper, prediction))
        paid = torch.tensor(np.where(state.mask, state.values, task.means), dtype=torch.float32, device=self.device)
        paid = (paid - torch.tensor(task.means, dtype=torch.float32, device=self.device)) / torch.tensor(task.scales, dtype=torch.float32, device=self.device)
        prediction = torch.where(mask, paid, prediction)
        return hidden, prediction, std, (features, mean, factors, covariance, prior_std)

    @torch.no_grad()
    def infer(self, task, state):
        key = (task.hash, state.hash)
        if key == self._cache_key:
            return self._cache
        hidden, normalized, std, base = self._forward(task, state)
        prediction = deliver(task.means + task.scales * normalized.cpu().numpy(), state, task)
        sigma = std.cpu().numpy().astype(float)
        expected = sigma * np.sqrt(2. / np.pi)
        if task.quality_contract.loss == "exceedance":
            expected = erfc(task.quality_contract.tolerance / (np.sqrt(2.) * sigma))
        expected[state.mask] = 0.
        risks = np.array([expected[g.entries].mean() for g in task.quality_contract.groups])
        result = FieldState(prediction, sigma, risks, hidden, *base)
        self._cache_key, self._cache = key, result
        return result

    def _relations(self, task):
        if self._impact_layout_key != task.hash:
            self._impact_layout = (
                torch.tensor(task.unit_of_entry, device=self.device),
                [torch.tensor(g.entries, device=self.device) for g in task.quality_contract.groups],
                [np.bincount(task.unit_of_entry[g.entries], minlength=task.n_units)
                 for g in task.quality_contract.groups],
                np.bincount(task.unit_of_entry, minlength=task.n_units),
            )
            self._impact_layout_key = task.hash
        return self._impact_layout

    def _impact_tensor(self, task, state, hidden, units, risks, context=None):
        units = np.asarray(units, int)
        extras = np.empty((len(units), len(task.quality_contract.groups), 6), np.float32)
        unit_index, groups, overlaps, payload = self._relations(task)
        for j, group in enumerate(task.quality_contract.groups):
            overlap = overlaps[j]
            extras[:, j] = np.column_stack((overlap[units] / len(group.entries),
                overlap[units] / payload[units], np.full(len(units), state.mask[group.entries].mean()),
                np.full(len(units), risks[j]), np.full(len(units), np.log1p(group.epsilon)),
                task.unit_costs[units] / task.cost_full))
        return self.network.impacts(hidden, unit_index, groups, torch.tensor(units, device=self.device),
                                    torch.as_tensor(extras, device=self.device), task.n_units, context)

    @torch.no_grad()
    def impacts(self, task, state, field, units):
        if task.quality_contract.loss != self.config.get("loss", "nmae") or (
            task.quality_contract.loss == "exceedance" and task.quality_contract.tolerance != self.config.get("tolerance", 1.)
        ):
            raise ValueError("Impact head was trained for a different loss contract; retrain this suite")
        # Train on per-unit scaled deltas so small groups and large tables do not
        # silently erase the acquisition loss numerically.
        if field.impact_context is None:
            unit_index, groups, _, _ = self._relations(task)
            field.impact_context = self.network.pool(field.hidden, unit_index, groups, task.n_units)
        return self._impact_tensor(task, state, field.hidden, units, field.group_risks,
                                   field.impact_context).cpu().numpy() / task.n_units

    def sample(self, task, state, field, count, rng):
        if count < 1:
            raise ValueError("At least one hypothetical outcome is required")
        rank = field.factors.shape[1]
        latent = rng.multivariate_normal(np.zeros(rank), field.covariance, size=count) if rank else np.zeros((count, 0))
        residual = latent @ field.factors.T + rng.normal(0., self.prior.residual_std, (count, task.n_entries))
        residual *= field.std / field.prior_std
        samples = field.prediction[None] + task.scales * residual
        if task.bounds is not None:
            samples = np.clip(samples, *task.bounds)
        samples[:, state.mask] = state.values[state.mask]
        return samples

    def predict_and_sample(self, task, state, count, rng, kind=None):
        if kind is not None and kind != self.metadata["model_kind"]:
            raise ValueError("Joint model kind differs from the frozen checkpoint")
        field = self.infer(task, state)
        return field.prediction.copy(), self.sample(task, state, field, count, rng)

    @classmethod
    def fit(cls, source, config, rng):
        from collectbench.data import build_task
        if source.split != "train":
            raise ValueError("Joint model may fit training records only")
        config = dict(config)
        for key, default in (("epochs", 20), ("episodes_per_epoch", 32), ("max_train_units", 256),
                             ("actions_per_state", 4), ("hidden", 64), ("torch_threads", 1)):
            config[key] = int(config.get(key, default))
            if config[key] < 1:
                raise ValueError(f"{key} must be positive")
        if config["max_train_units"] < 2:
            raise ValueError("Training needs at least two purchase units")
        start = time.perf_counter()
        prior = HistoricalModel.fit(source, dict(config, kind="probabilistic"), rng)
        seed = int(rng.integers(0, 2**31 - 1))
        previous_threads = torch.get_num_threads()
        try:
            torch.set_num_threads(config["torch_threads"])
            with torch.random.fork_rng(devices=[]):
                torch.manual_seed(seed)
                network = JointNetwork(config["hidden"])
                model = cls(prior, network, dict(prior.metadata, model_kind=config.get("kind", "joint"),
                            training_config=config, network_seed=seed, format_version="jar-v1",
                            features=list(FEATURES)), device=config.get("device", "cpu"))
                optimizer = torch.optim.AdamW(network.parameters(), lr=float(config.get("learning_rate", 1e-3)))
                history, used_records = [], set()
                for epoch in range(config["epochs"]):
                    losses = []
                    for _ in range(config["episodes_per_epoch"]):
                        index = prior.metadata["record_ids"][int(rng.integers(len(prior.metadata["record_ids"])))]
                        # No validation/test thresholds enter supervised acquisition training.
                        threshold = float(rng.uniform(.08, .6))
                        task, truth, _ = build_task(source, index, threshold,
                            dict(budget_fraction=1., initial_fraction=0.,
                                 loss=config.get("loss", "nmae"), tolerance=config.get("tolerance", 1.),
                                 cost_model=config.get("training_cost_model", "unit"),
                                 cost_ratio=config.get("training_cost_ratio", 1.),
                                 groups=config.get("training_groups", {})), seed)
                        used_records.add(source.record(index)["sample_id"])
                        task, truth = subset_units(task, truth, config["max_train_units"], rng)
                        if task.n_units < 2:
                            raise ValueError("Joint acquisition training needs at least two units per record")
                        # Mix random masks with masks collected by the current learned policy.
                        observed_count = int(rng.uniform(0., .8) * task.n_units)
                        selected = rng.choice(task.n_units, observed_count, replace=False)
                        purchased = np.zeros(task.n_units, bool)
                        purchased[selected] = True
                        state = ObservedState(np.where(purchased[task.unit_of_entry], truth, np.nan),
                            purchased, float(task.unit_costs[selected].sum()), observed_count)
                        if epoch > 0 and rng.random() < .5:
                            for _step in range(int(config.get("on_policy_steps", 3))):
                                available = np.flatnonzero(~state.purchased)
                                if len(available) < 2:
                                    break
                                field = model.infer(task, state)
                                if config.get("kind") == "joint_reconstruction_only":
                                    variance = np.bincount(task.unit_of_entry, weights=field.std**2,
                                                           minlength=task.n_units)
                                    score = variance[available] / task.unit_costs[available]
                                else:
                                    impact = model.impacts(task, state, field, available)
                                    eps = np.array([g.epsilon for g in task.quality_contract.groups])
                                    after = np.maximum(0., field.group_risks - impact)
                                    score = (np.max(field.group_risks / eps) - np.max(after / eps, axis=1)) / task.unit_costs[available]
                                unit = int(available[np.argmax(score)])
                                state = reveal(task, state, unit, truth[task.entries_for(unit)])
                        available = np.flatnonzero(~state.purchased)
                        if not len(available):
                            continue
                        units = rng.choice(available, min(len(available), config["actions_per_state"]), replace=False)
                        hidden, pred, std, _ = model._forward(task, state)
                        truth_tensor = torch.tensor((truth - task.means) / task.scales, dtype=torch.float32, device=model.device)
                        unknown = torch.tensor(~state.mask, device=model.device)
                        def reconstruction(p, s, missing):
                            error = p[missing] - truth_tensor[missing]
                            if not len(error):
                                return p.sum() * 0.
                            # Proper Gaussian score plus MAE: uncertainty is trained,
                            # not substituted for the observed quality of a delivery.
                            return (error.abs() + .1 * (torch.log(s[missing]) + .5 * (error / s[missing])**2)).mean()
                        recon_loss = reconstruction(pred, std, unknown)
                        before = deliver(task.means + task.scales * pred.detach().cpu().numpy(), state, task)
                        risks = group_losses(task, before, truth)
                        # The impact head sees model risk features, never true risks.
                        model_risks = model.infer(task, state).group_risks
                        targets, future_losses = [], []
                        for unit in units:
                            future = reveal(task, state, int(unit), truth[task.entries_for(unit)])
                            _, next_pred, next_std, _ = model._forward(task, future)
                            next_raw = deliver(task.means + task.scales * next_pred.detach().cpu().numpy(), future, task)
                            targets.append((risks - group_losses(task, next_raw, truth)) * task.n_units)
                            future_losses.append(reconstruction(next_pred, next_std, torch.tensor(~future.mask, device=model.device)))
                        target = torch.tensor(np.asarray(targets), dtype=torch.float32, device=model.device)
                        predicted = model._impact_tensor(task, state, hidden, units, model_risks)
                        impact_loss = torch.nn.functional.smooth_l1_loss(predicted, target)
                        weight = 0. if config.get("kind") == "joint_reconstruction_only" else float(config.get("impact_weight", 1.))
                        loss = recon_loss + torch.stack(future_losses).mean() + weight * impact_loss
                        if not torch.isfinite(loss):
                            raise FloatingPointError("Nonfinite joint training loss")
                        optimizer.zero_grad()
                        loss.backward()
                        torch.nn.utils.clip_grad_norm_(network.parameters(), 5.)
                        optimizer.step()
                        model._cache_key, model._cache = None, None
                        losses.append([float(loss.detach()), float(recon_loss.detach()), float(impact_loss.detach())])
                    if not losses:
                        raise ValueError("No usable training states")
                    history.append(dict(epoch=epoch, loss=float(np.mean(losses, axis=0)[0]),
                                        reconstruction_loss=float(np.mean(losses, axis=0)[1]),
                                        impact_loss=float(np.mean(losses, axis=0)[2]), states=len(losses)))
                model.metadata.update(training_seconds=time.perf_counter() - start, training_history=history,
                    neural_record_ids=sorted(used_records), training_subsampling="whole units; native values",
                    uncertainty="learned Gaussian planning approximation; not a confidence bound",
                    acquisition_targets="actual train-only before/after group loss, current decoder",
                    deterministic_training=False, training_device=str(model.device))
                network.eval()
                return model
        finally:
            torch.set_num_threads(previous_threads)

    def save(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        arrays = dict(mean=self.prior.mean, basis=self.prior.basis, latent_std=self.prior.latent_std,
                      residual_std=np.array(self.prior.residual_std), shape=np.array(self.prior.shape))
        arrays.update({"net_" + key: value.detach().cpu().numpy() for key, value in self.network.state_dict().items()})
        with path.open("wb") as handle:
            np.savez_compressed(handle, **arrays)
        atomic_json(str(path) + ".json", dict(self.metadata, checkpoint_hash=file_hash(path)))

    @classmethod
    def load(cls, path, device="cpu"):
        metadata = read_json(str(path) + ".json")
        if metadata.get("format_version") != "jar-v1" or metadata["checkpoint_hash"] != file_hash(path):
            raise ValueError("Joint checkpoint format/hash mismatch")
        torch.set_num_threads(int(metadata["training_config"].get("torch_threads", 1)))
        with np.load(path, allow_pickle=False) as data:
            prior = HistoricalModel(data["mean"], data["basis"], data["latent_std"], data["residual_std"],
                                    data["shape"], dict(metadata, model_kind="probabilistic"))
            network = JointNetwork(metadata["training_config"]["hidden"])
            network.load_state_dict({key[4:]: torch.from_numpy(data[key].copy()) for key in data.files if key.startswith("net_")})
        return cls(prior, network, metadata, device=device)
