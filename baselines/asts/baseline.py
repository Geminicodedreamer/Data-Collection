"""ASTS: inhibitory initialization, full parameter/restart search and INLA-SPDE."""
from itertools import product, islice
from pathlib import Path
from types import SimpleNamespace
import json
import numpy as np
from .inla_backend import INLABackend
from .runtime.data import Layout, Selection, grid_coordinates, budget_count


class ASTS:
    name = "asts"
    requires_outer = False

    def __init__(self, layout, config, device="cpu"):
        self.layout, self.config = layout, dict(config)
        self.prior = None
        self.ranking, self.selected_config = None, None

    def fields(self, factory):
        return islice(factory(), self.config["fit_max_fields"])

    def backend(self, params):
        return INLABackend(self.prior, dict(self.config, **params))

    def initialize(self, candidates, coordinates, number, separation, boundary, rng):
        active = np.ptp(coordinates, axis=0) > 1e-12
        c = coordinates[candidates][:, active]
        inside = np.all((c >= boundary) & (c <= 1-boundary), axis=1)
        pool = candidates[inside]
        for _ in range(self.config["initialization_attempts"]):
            selected = []
            for index in rng.permutation(pool):
                if not selected or np.min(np.linalg.norm(coordinates[selected]-coordinates[index], axis=1)) >= separation:
                    selected.append(int(index))
                    if len(selected) == number:
                        return selected
        raise ValueError("Inhibitory geometry is infeasible for this parameter combination")

    def fit(self, training_factory, outer_factory=None):
        rng = np.random.default_rng(self.config["seed"])
        sums = np.zeros(self.layout.features)
        squares = sums.copy()
        counts = sums.copy()
        eligible = np.zeros(self.layout.units, dtype=bool)
        for tile in self.fields(training_factory):
            sums += (tile.reference*tile.entry_valid).sum(axis=0)
            squares += (tile.reference**2*tile.entry_valid).sum(axis=0)
            counts += tile.entry_valid.sum(axis=0)
            eligible |= tile.problem.eligible
        if not eligible.any():
            raise ValueError("No eligible training fields")
        mean = np.divide(sums, counts, out=np.zeros_like(sums), where=counts > 0)
        variance = np.divide(squares, counts, out=np.ones_like(sums), where=counts > 0)-mean**2
        self.prior = SimpleNamespace(mean=mean, variance=float(np.maximum(variance, 1e-6).mean()),
                                     length_scale=np.array([self.config["range_grid"][0]]))
        coordinates = grid_coordinates(self.layout.grid_shape)
        candidates = np.flatnonzero(eligible)
        goal = min(len(candidates), budget_count(self.layout.units, self.config["rate"])+1)
        initial = min(goal, self.config["initial_sensors"])
        best, best_ranking, best_config, history = float("inf"), None, None, []
        combinations = product(self.config["alpha_grid"], self.config["range_grid"],
            self.config["minimum_distance_grid"], self.config["boundary_distance_grid"])
        for alpha, prior_range, separation, boundary in combinations:
            params = dict(alpha=alpha, prior_range=prior_range)
            backend = self.backend(params)
            for restart in range(self.config["restarts"]):
                try:
                    chosen = self.initialize(candidates, coordinates, initial, separation, boundary, rng)
                except ValueError:
                    history.append(dict(stage="infeasible_inhibitory_initialization",
                        alpha=alpha, prior_range=prior_range, separation=separation, boundary=boundary))
                    continue
                feasible = True
                while True:
                    score = np.zeros(self.layout.units)
                    square_error, target_count = 0., 0
                    for tile in self.fields(training_factory):
                        ids = np.asarray([i for i in chosen if tile.problem.eligible[i]], dtype=np.int64)
                        prediction, _ = backend.predict(coordinates, ids, tile.reference[ids])
                        target = tile.entry_valid.copy()
                        target[ids] = False
                        residual = np.abs(tile.reference-prediction)*target
                        score += residual.sum(axis=1)
                        square_error += float((residual**2).sum())
                        target_count += int(target.sum())
                    metric = float(np.sqrt(square_error/max(target_count, 1)))
                    history.append(dict(stage="cumulative_inla_residual", sensors=len(chosen),
                        rmse=metric, restart=restart, alpha=alpha, prior_range=prior_range,
                        separation=separation, boundary=boundary))
                    if len(chosen) == goal:
                        if metric < best:
                            best, best_ranking = metric, list(chosen)
                            best_config = dict(params, minimum_distance=separation,
                                               boundary_distance=boundary, restart=restart)
                        break
                    remaining = np.setdiff1d(candidates, chosen)
                    distances = np.min(np.linalg.norm(coordinates[remaining, None]-coordinates[chosen], axis=-1), axis=1)
                    active = np.ptp(coordinates, axis=0) > 1e-12
                    interior = coordinates[remaining][:, active]
                    allowed = (distances >= separation) & np.all((interior >= boundary) & (interior <= 1-boundary), axis=1)
                    if not allowed.any():
                        feasible = False
                        break
                    remaining = remaining[allowed]
                    chosen.append(int(remaining[np.argmax(score[remaining])]))
                if not feasible:
                    history.append(dict(stage="infeasible_residual_spacing", restart=restart,
                        alpha=alpha, prior_range=prior_range, separation=separation, boundary=boundary))
        if best_ranking is None:
            raise ValueError("All ASTS parameter/restart combinations are infeasible; adjust geometry constraints")
        self.residual_rank_length = len(best_ranking)
        # Eligibility can differ in incomplete edge tiles. Geometry-only
        # completion never examines a deployment target.
        suffix = [i for i in range(self.layout.units) if i not in set(best_ranking)]
        self.ranking = np.asarray(best_ranking+suffix, dtype=np.int64)
        self.selected_config = best_config
        self.prior.length_scale = np.array([best_config["prior_range"]])
        return history

    def select(self, problem, oracle, budget, rng):
        if self.ranking is None:
            raise ValueError("Fit or load the INLA residual design")
        ids = self.ranking[problem.eligible[self.ranking]][:budget]
        readings = oracle.acquire(ids)
        prediction, _ = self.backend(self.selected_config).predict(problem.coordinates, ids, readings)
        return Selection(ids, prediction.astype(np.float32), dict(
            acquisition="asts_inhibitory_grid_restart_inla_residual",
            backend="inla", selected_parameters=self.selected_config,
            geometry_completion=int(np.sum(~np.isin(ids, self.ranking[:self.residual_rank_length])))))

    def save(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(dict(format_version=2, method=self.name,
            layout=self.layout.as_dict(), config=self.config, ranking=self.ranking.tolist(),
            residual_rank_length=self.residual_rank_length, selected_config=self.selected_config,
            mean=self.prior.mean.tolist(), variance=self.prior.variance), indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path, device="cpu"):
        state = json.loads(Path(path).read_text(encoding="utf-8"))
        if state.get("method") != cls.name or state.get("format_version") != 2:
            raise ValueError("Checkpoint method/format mismatch; refit the full-core implementation")
        instance = cls(Layout.from_dict(state["layout"]), state["config"], device)
        instance.ranking = np.asarray(state["ranking"], dtype=np.int64)
        instance.residual_rank_length = state["residual_rank_length"]
        instance.selected_config = state["selected_config"]
        instance.prior = SimpleNamespace(mean=np.asarray(state["mean"]), variance=state["variance"],
            length_scale=np.array([state["selected_config"]["prior_range"]]))
        return instance


Baseline = ASTS
