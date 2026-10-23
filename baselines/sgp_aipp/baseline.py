"""Full GPflow SGP acquisition and online sparse-posterior updates.

Uses the author's ContinuousSGP, IPPTransform and OSGPR_VFE, including
nonstationary kernels. Direct discrete units replace the physical robot model.
"""
from copy import deepcopy
from pathlib import Path
import json
import numpy as np
from . import engine
from .runtime.data import Layout, Selection


class SGPAIPP:
    name = "sgp_aipp"
    requires_outer = False

    def __init__(self, layout, config, device="cpu"):
        self.layout, self.config = layout, dict(config)
        engine.tf.random.set_seed(config["seed"])
        np.random.seed(config["seed"])
        engine.gpflow.config.set_default_float(np.float64)
        self.kernels = [engine.make_kernel(config) for _ in range(layout.features)]
        self.noises = [float(config["noise"]) for _ in range(layout.features)]

    def fit(self, training_factory, outer_factory=None):
        history = []
        # Independent benchmark records are separate fields, rather than
        # fictitious successive measurements of one common physical field.
        for field, tile in enumerate(training_factory()):
            if self.config["fit_max_fields"] is not None and field >= self.config["fit_max_fields"]:
                break
            for feature in range(self.layout.features):
                valid = tile.entry_valid[:, feature]
                x = tile.problem.coordinates[valid].astype(np.float64)
                y = tile.reference[valid, feature:feature+1].astype(np.float64)
                if len(x) < 2:
                    continue
                amplitude_before = float(self.kernels[feature]._free_amplitude.numpy()) if self.config["kernel"]=="attentive" else None
                previous_noise = self.noises[feature]
                initial_noise = engine.noise_for_new_likelihood(previous_noise)
                losses, noise, kernel = engine.get_model_params(x, y,
                    kernel=self.kernels[feature], noise_variance=initial_noise,
                    max_steps=self.config["gp_fit_steps"],
                    num_inducing_pts=min(self.config["inducing_points"], len(x)),
                    verbose=False)
                loss = float(np.ravel(losses)[-1])
                if not np.isfinite(loss):
                    raise FloatingPointError("Non-finite SGP prior training loss")
                self.kernels[feature], self.noises[feature] = kernel, float(noise)
                history.append(dict(field=field, feature=feature, samples=len(x),
                    stage="reference_gpflow_prior_fit", loss=loss,
                    previous_noise=float(previous_noise), initial_noise=initial_noise,
                    noise_boundary_roundtrip=bool(initial_noise != previous_noise),
                    amplitude_before=amplitude_before,
                    amplitude_after=float(kernel._free_amplitude.numpy()) if self.config["kernel"]=="attentive" else None,
                    attention_normalization="log_softplus_scaled_l2" if self.config["kernel"]=="attentive" else "reference",
                    amplitude_parameterization="softplus_positive" if self.config["kernel"]=="attentive" else "reference"))
        if not history:
            raise ValueError("No valid training fields")
        return history

    def iter_select(self, problem, oracle, budget, rng):
        candidates = np.flatnonzero(problem.eligible)
        if budget == 0:
            yield Selection(np.empty(0, dtype=np.int64),
                np.zeros((problem.size, problem.features), dtype=np.float32),
                dict(acquisition="reference_sgp_aipp", streaming_updates=0))
            return
        coordinates = problem.coordinates.astype(np.float64)
        num_inducing = min(self.config["inducing_points"], len(candidates))
        online = [engine.init_osgpr(coordinates[candidates], num_inducing=num_inducing,
            kernel=deepcopy(kernel), noise_variance=engine.noise_for_new_likelihood(noise), ndim=1)
            for kernel, noise in zip(self.kernels, self.noises)]
        selected, traces = [], []
        distance = 0.
        last = np.asarray(self.config["start"], dtype=np.float64)
        path = [last.copy()]
        while len(selected) < budget:
            remaining = np.setdiff1d(candidates, np.asarray(selected, dtype=np.int64))
            horizon = min(self.config["horizon"], budget-len(selected))
            # Sum of independent output covariances extends the scalar objective
            # to a jointly acquired multi-channel observation.
            kernels = [deepcopy(model.kernel) for model in online]
            kernel = kernels[0]
            for other in kernels[1:]:
                kernel = kernel+other
            noise = sum(float(model.likelihood.variance.numpy()) for model in online)
            transform = engine.IPPTransform(sampling_rate=2,
                distance_budget=self.config["path_budget"], Xu_fixed=np.asarray(path)[None])
            initial = coordinates[rng.choice(remaining, size=horizon, replace=False)]
            initial = np.vstack((np.asarray(path), initial))
            planner = engine.ContinuousSGP(len(initial), coordinates[candidates],
                kernel, noise, transform=transform, X_init=initial)
            proposed = planner.optimize(max_steps=self.config["design_steps"])[0, len(path):]
            if len(proposed) != horizon:
                raise RuntimeError("Unexpected fixed-prefix path shape from SGP-Tools")
            chosen = []
            available = remaining.tolist()
            for point in proposed:
                order = np.argsort(np.linalg.norm(coordinates[available]-point, axis=1))
                feasible = []
                for rank in order:
                    index = available[int(rank)]
                    increment = float(np.linalg.norm(coordinates[index]-last))
                    if self.config["path_budget"] is None or distance+increment <= self.config["path_budget"]+1e-10:
                        feasible.append((index, increment))
                if not feasible:
                    raise ValueError("Discrete path budget cannot satisfy exact acquisition count")
                index, increment = feasible[0]
                chosen.append(index)
                available.remove(index)
                distance += increment
                last = coordinates[index]
                path.append(last.copy())
            ids = np.asarray(chosen, dtype=np.int64)
            readings = oracle.acquire(ids)
            selected.extend(chosen)
            for feature, model in enumerate(online):
                # Keep the number of inducing points stable when a new batch
                # is smaller than the number of inducing locations.
                model.update((coordinates[ids], readings[:, feature:feature+1].astype(np.float64)),
                    update_inducing=False)
                engine.optimize_model(model, max_steps=self.config["stream_steps"], verbose=False)
            traces.append(dict(acquired=len(selected), path_length=distance))
            prediction = np.column_stack([model.predict_f(coordinates)[0].numpy()[:, 0] for model in online])
            yield Selection(np.asarray(selected),prediction.astype(np.float32),
                dict(acquisition="reference_continuous_sgp_osgpr",kernel=self.config["kernel"],
                     streaming_updates=len(traces),path_length=distance,updates=list(traces)))

    def select(self, problem, oracle, budget, rng):
        final = None
        for final in self.iter_select(problem, oracle, budget, rng):
            pass
        if final is None:
            raise RuntimeError("SGP-AIPP produced no reconstruction boundary")
        return final

    def save(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(dict(format_version=3, method=self.name,
            layout=self.layout.as_dict(), config=self.config,
            kernels=[engine.kernel_state(kernel) for kernel in self.kernels], noises=self.noises),
            indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path, device="cpu"):
        state = json.loads(Path(path).read_text(encoding="utf-8"))
        if state.get("method") != cls.name or state.get("format_version") not in (2, 3):
            raise ValueError("Checkpoint method/format mismatch; refit the full-core implementation")
        instance = cls(Layout.from_dict(state["layout"]), state["config"], device)
        instance.kernels = [engine.restore_kernel(instance.config, values) for values in state["kernels"]]
        instance.noises = state["noises"]
        return instance


Baseline = SGPAIPP
