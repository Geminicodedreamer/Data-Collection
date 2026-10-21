"""Shared CLI. Importing this module does not import torch, scipy or R."""
from __future__ import annotations
import argparse
import importlib
import json
from pathlib import Path
from .data import Benchmark, DEFAULT_ROOT, ALL_DATASETS, describe, export_selection

METHODS = ("pga_dps", "physense", "dspo", "sgp_aipp", "asts")

def validate_config(config):
    import math
    if not 0 < config["rate"] < 1:
        raise ValueError("rate must be in (0,1)")
    positive = ("epochs","width","depth","heads","head_dim","learning_rate","logit_learning_rate",
        "temperature","prior_fraction","group_fraction","pretrain_epochs","placement_epochs",
        "placement_lr","flow_steps","inner_epochs","placement_iterations","lr_gamma","rbf_neighbors",
        "rollback_patience","noise","length_scale","inducing_points","gp_fit_steps","stream_steps",
        "design_steps","horizon","initial_sensors","restarts","initialization_attempts",
        "mesh_resolution","inla_threads","inla_timeout","range_probability","sigma_prior","sigma_probability")
    integers = ("epochs","width","depth","heads","head_dim","pretrain_epochs","placement_epochs",
        "flow_steps","inner_epochs","placement_iterations","rbf_neighbors","rbf_order",
        "rollback_patience","inducing_points","gp_fit_steps","stream_steps","design_steps",
        "horizon","initial_sensors","restarts","initialization_attempts","mesh_resolution",
        "inla_threads","inla_timeout","seed")
    for key in positive:
        if key in config and (isinstance(config[key], bool) or not isinstance(config[key], (int,float))
                or not math.isfinite(config[key]) or config[key] <= 0):
            raise ValueError(f"{key} must be finite and positive")
    for key in integers:
        if key in config and (type(config[key]) is not int or config[key] < 0):
            raise ValueError(f"{key} must be a nonnegative integer")
    for key in ("prior_fraction","group_fraction","range_probability","sigma_probability"):
        if key in config and not 0 < config[key] <= 1:
            raise ValueError(f"{key} must be in (0,1]")
    for key in ("repulsion","gradient_stabilization","rbf_regularization","weight_mse",
                "weight_disc","weight_disc_features"):
        if key in config and (not math.isfinite(config[key]) or config[key] < 0):
            raise ValueError(f"{key} must be finite and nonnegative")
    for key in ("alpha_grid","range_grid","minimum_distance_grid","boundary_distance_grid"):
        if key in config:
            values = config[key]
            if not isinstance(values,list) or not values:
                raise ValueError(f"{key} must be a nonempty list")
            if any(type(x) not in (int,float) or not math.isfinite(x) or x < 0 for x in values):
                raise ValueError(f"{key} must contain finite nonnegative numbers")
            if key in ("alpha_grid","range_grid") and min(values) <= 0:
                raise ValueError(f"{key} must be positive")
            if key == "boundary_distance_grid" and max(values) >= .5:
                raise ValueError("Boundary distances must be less than .5")
    if config.get("fit_max_fields") is not None and (
            type(config["fit_max_fields"]) is not int or config["fit_max_fields"] < 1):
        raise ValueError("fit_max_fields must be null or a positive integer")
    if config.get("path_budget") is not None and (
            not math.isfinite(config["path_budget"]) or config["path_budget"] < 0):
        raise ValueError("path_budget must be null or finite and nonnegative")
    if "patch_size" in config and (len(config["patch_size"]) != 2 or
            any(type(x) is not int or x < 1 for x in config["patch_size"])):
        raise ValueError("patch_size requires two positive integers")


def main(method):
    if method not in METHODS:
        raise ValueError("Unknown baseline")
    parser = argparse.ArgumentParser(description=f"{method}: standalone full-core benchmark port")
    commands = parser.add_subparsers(dest="command", required=True)
    metadata = commands.add_parser("describe", help="Read dataset metadata only")
    metadata.add_argument("--data-root", type=Path, default=DEFAULT_ROOT)
    metadata.add_argument("--data-layout",choices=("current","legacy"),default="current")
    for name in ("fit", "select"):
        command = commands.add_parser(name)
        command.add_argument("--dataset", choices=ALL_DATASETS, required=True)
        command.add_argument("--data-root", type=Path, default=DEFAULT_ROOT)
        command.add_argument("--data-layout",choices=("current","legacy"),default="current")
        command.add_argument("--checkpoint", type=Path, required=True)
        command.add_argument("--device", default="cpu")
        if name == "fit":
            command.add_argument("--config", type=Path)
            command.add_argument("--rate", type=float)
            command.add_argument("--seed", type=int)
            command.add_argument("--limit", type=int, help="Maximum training records; no test records are used")
            command.add_argument("--tile-rows", type=int)
            command.add_argument("--tile-cols", type=int)
            command.add_argument("--set", action="append", default=[], metavar="KEY=JSON_VALUE")
        else:
            command.add_argument("--rate", type=float)
            command.add_argument("--seed", type=int, default=0)
            command.add_argument("--split", choices=("train", "val", "test"), default="test")
            command.add_argument("--index", type=int, default=0)
            command.add_argument("--output", type=Path, required=True)
            command.add_argument("--allow-budget-transfer", action="store_true")
    args = parser.parse_args()
    if args.command == "describe":
        print(json.dumps(describe(args.data_root,args.data_layout), indent=2, ensure_ascii=False))
        return
    # Heavy engines are loaded only when the user explicitly requests execution.
    cls = importlib.import_module(f"{method}.baseline").Baseline
    if args.command == "fit":
        default_path = Path(__file__).resolve().parents[2] / "baselines" / method / "config.json"
        config = json.loads(default_path.read_text(encoding="utf-8"))
        if args.config:
            custom = json.loads(args.config.read_text(encoding="utf-8"))
            unknown = set(custom)-set(config)
            if unknown:
                raise ValueError(f"Unknown configuration keys: {sorted(unknown)}")
            config.update(custom)
        for setting in args.set:
            key, separator, value = setting.partition("=")
            if not separator or key not in config:
                raise ValueError(f"Unknown or malformed --set: {setting}")
            try:
                config[key] = json.loads(value)
            except json.JSONDecodeError:
                config[key] = value
        for key in ("rate", "seed"):
            if getattr(args, key) is not None:
                config[key] = getattr(args, key)
        validate_config(config)
        if (args.tile_rows is None) != (args.tile_cols is None):
            raise ValueError("Supply both --tile-rows and --tile-cols")
        shape = None if args.tile_rows is None else (args.tile_rows, args.tile_cols)
        benchmark = Benchmark(args.dataset, "train", args.data_root, shape,layout_kind=args.data_layout)
        if args.limit is not None and args.limit <= 0:
            raise ValueError("--limit must be positive")
        instance = cls(benchmark.layout, config, args.device)
        if instance.requires_outer:
            inner = lambda: benchmark.iter_training(args.limit, fold=0)
            outer = lambda: benchmark.iter_training(args.limit, fold=1)
        else:
            inner, outer = lambda: benchmark.iter_training(args.limit), None
        history = instance.fit(inner, outer)
        instance.save(args.checkpoint)
        history_path = Path(str(args.checkpoint)+".history.json")
        history_path.write_text(json.dumps(history, indent=2), encoding="utf-8")
        print(f"Saved {args.checkpoint}")
    else:
        instance = cls.load(args.checkpoint, args.device)
        rate = instance.config["rate"] if args.rate is None else args.rate
        if abs(rate-instance.config["rate"]) > 1e-10 and not args.allow_budget_transfer:
            raise ValueError("Train a checkpoint at this rate, or explicitly --allow-budget-transfer")
        benchmark = Benchmark(args.dataset, args.split, args.data_root, instance.layout.grid_shape,layout_kind=args.data_layout)
        if benchmark.layout.as_dict() != instance.layout.as_dict():
            raise ValueError("Checkpoint dataset/layout/feature groups do not match this dataset")
        export_selection(benchmark, instance, args.index, rate, args.seed, args.output)
        print(f"Saved {args.output}")
