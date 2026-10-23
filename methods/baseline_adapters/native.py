from __future__ import annotations
from dataclasses import dataclass, asdict
from pathlib import Path
import importlib
import sys
from contextlib import nullcontext
import numpy as np
from collectbench.utils import ROOT, read_json, atomic_json, file_hash
from collectbench.data import resolve_dataset

@dataclass(frozen=True)
class Capabilities:
    supports_anytime: bool
    supports_external_observations: bool
    budget_dependent: bool
    requires_training: bool
    supports_heterogeneous_costs: bool
    native_rounds: bool
    implementation_label: str = "reference-core direct-observation port"

CAPABILITIES = {
    "pga_dps": Capabilities(False, False, True, True, False, True),
    "sgp_aipp": Capabilities(False, False, True, True, False, True),
    "physense": Capabilities(False, False, True, True, False, False),
    "dspo": Capabilities(False, False, True, True, False, False),
    "asts": Capabilities(False, False, True, True, False, False),
}

def execution_context(module,method,device):
    if method!="sgp_aipp": return nullcontext()
    if device=="cpu": target="/CPU:0"
    elif device=="cuda": target="/GPU:0"
    elif str(device).startswith("cuda:"): target="/GPU:"+str(device).split(":",1)[1]
    else: target=str(device)
    return module.engine.tf.device(target)

class NativeAdapter:
    """Persistent native model, paid union of all staged plans.

    All native callbacks receive only public Problem and paid local Oracle.
    Static models deliver only after their complete planned batch. PGA/SGP
    purchase rounds are logged at their real callback boundaries; their final
    decoder is delivered at the supported native boundary. No fabricated
    intermediate predictions are exposed.
    """
    def __init__(self, method, checkpoints, device="cpu"):
        if method not in CAPABILITIES:
            raise ValueError("Unknown reference baseline")
        self.method, self.capabilities, self.device = method, CAPABILITIES[method], device
        sys.path.insert(0, str(ROOT / "baselines")) if str(ROOT/"baselines") not in sys.path else None
        self.module = importlib.import_module(f"{method}.baseline")
        self.models = {}
        for rate, path in checkpoints.items():
            with execution_context(self.module,method,device):
                model = self.module.Baseline.load(Path(path), device)
            if abs(model.config["rate"]-float(rate)) > 1e-10:
                raise ValueError("Native checkpoint rate does not match its declared stage")
            manifest = read_json(str(path)+".collection.json")
            if manifest["checkpoint_hash"] != file_hash(path) or manifest["method"] != method:
                raise ValueError("Native training manifest/checkpoint mismatch")
            self.models[float(rate)] = (model, manifest)
        self.last_prediction = None
    @classmethod
    def train(cls, method, dataset, data_root, config, path, limit=None, tile_shape=None, device="cpu",layout="current",max_fields=None):
        if str(ROOT/"baselines") not in sys.path:
            sys.path.insert(0, str(ROOT/"baselines"))
        module = importlib.import_module(f"{method}.baseline")
        common = importlib.import_module(f"{method}.runtime.data")
        config_base = read_json(ROOT/"baselines"/method/"config.json")
        config_base.update(config)
        importlib.import_module(f"{method}.runtime.cli").validate_config(config_base)
        benchmark = common.Benchmark(dataset, "train", Path(data_root), tile_shape,layout_kind=layout)
        instance = module.Baseline(benchmark.layout, config_base, device)
        from itertools import islice
        requested=config.get("training_record_ids",{}).get(dataset)
        if requested is not None:
            allowed=set(requested)
            benchmark.source.records=[r for r in benchmark.source.records if r["sample_id"] in allowed]
            if len(benchmark.source.records)!=len(allowed): raise ValueError("Registered training panel records missing")
            benchmark.source.records.sort(key=lambda r:r["sample_id"])
        prepared=None
        per_record=config.get("tiles_per_record")
        if per_record is not None:
            from collectbench.utils import seed_for
            prepared=[]
            for index,record in enumerate(benchmark.source.records[:limit]):
                rng=np.random.default_rng(seed_for(config_base["seed"],dataset,record["sample_id"],"training_tiles"))
                reservoir=[];seen=0
                for tile in benchmark.tiles(record["sample_id"]):
                    if int(tile.problem.eligible.sum())<2: continue
                    seen+=1
                    if len(reservoir)<int(per_record): reservoir.append(tile)
                    else:
                        j=int(rng.integers(seen))
                        if j<int(per_record): reservoir[j]=tile
                prepared.extend((index%2,tile) for tile in reservoir)
        provided_records=set();provided_fields=set();visits=[0]
        def fields(fold):
            source=(tile for tag,tile in prepared if fold is None or tag==fold) if prepared is not None else benchmark.iter_training(limit,fold=fold)
            for tile in islice(source,max_fields):
                provided_records.add(tile.sample_id)
                provided_fields.add((tile.sample_id,tuple((s.start,s.stop) for s in tile.slices)))
                visits[0]+=1
                yield tile
        factory=lambda:fields(0 if instance.requires_outer else None)
        outer=(lambda:fields(1)) if instance.requires_outer else None
        import time
        begin = time.perf_counter()
        with execution_context(module,method,device):
            history = instance.fit(factory, outer)
        instance.save(path)
        metadata = dict(method=method, dataset=dataset, split="train", config=config_base,
                        layout=instance.layout.as_dict(), history=history, training_records=len(provided_records),training_fields_provided=len(provided_fields),field_visits=visits[0],
                        training_population_records=len(benchmark.source.records),training_record_limit=limit,training_field_limit=max_fields,
                        training_record_ids=sorted(provided_records),
                        checkpoint_hash=file_hash(path), training_seconds=time.perf_counter()-begin,
                        normalization_hash=file_hash(resolve_dataset(data_root,dataset,layout)/"normalization.json"),
                        capabilities=asdict(CAPABILITIES[method]), fidelity=f"baselines/{method}/FIDELITY.md")
        atomic_json(str(path)+".collection.json", metadata)
        return metadata
    def execute_stage(self, task, oracle, rate, rng, on_round=None, on_reconstruction=None):
        if task.public_metadata.get("simulated_bundle_size",1)!=1:
            raise ValueError("Native baselines retain the original purchase unit; simulated bundles use shared-model selectors")
        if rate not in self.models and rate not in (0.,1.):
            raise ValueError("A distinct fitted checkpoint is required for every declared budget stage")
        model,manifest=self.models[rate] if rate in self.models else next(iter(self.models.values()))
        if manifest["dataset"] != task.dataset or manifest["normalization_hash"] != task.public_metadata["normalization_hash"]:
            raise ValueError("Native checkpoint data version differs from task")
        if not np.all(task.unit_costs == task.unit_costs[0]):
            raise ValueError("Native selector has no heterogeneous-cost contract")
        if self.method == "sgp_aipp" and model.config.get("path_budget") is not None:
            raise ValueError("Path-constrained SGP must use a separately declared common path-cost scenario")
        if rate==1.:
            oracle.acquire(np.arange(task.n_units,dtype=int),"acquisition")
            return oracle.state().values.copy(),dict(native_rate=1.,rounds=[dict(global_units=list(range(task.n_units)),
                          cumulative_cost=oracle.cost_total)],capabilities=asdict(self.capabilities),
                          checkpoint_hash=manifest["checkpoint_hash"],endpoint="fully_observed_direct_delivery")
        common = importlib.import_module(f"{self.method}.runtime.data")
        raw_units = np.asarray(task.public_metadata["raw_unit_ids"], int)
        grouped = bool(task.public_metadata["grouped_channels"])
        unit_shape = tuple(task.public_metadata["unit_shape"])
        h, w = unit_shape if len(unit_shape) == 2 else (unit_shape[0], 1)
        th, tw = model.layout.grid_shape
        if bool(model.layout.grouped) != grouped or model.layout.features != (task.shape[-1] if grouped else 1):
            raise ValueError("Native feature/observation grouping differs from task")
        tiles = []
        for row in range(0, h, th):
            for col in range(0, w, tw):
                yy, xx = np.meshgrid(np.arange(row, row+th), np.arange(col, col+tw), indexing="ij")
                valid_grid = (yy < h) & (xx < w)
                native = yy*w+xx
                local_to_global = np.full(th*tw, -1, int)
                for pos in np.flatnonzero(valid_grid):
                    raw = int(native.ravel()[pos])
                    idx = int(np.searchsorted(raw_units, raw))
                    if idx < len(raw_units) and raw_units[idx] == raw:
                        local_to_global[pos] = idx
                eligible = local_to_global >= 0
                problem = common.Problem(common.grid_coordinates((th, tw)), eligible, (th, tw), model.layout.features)
                tiles.append((problem, local_to_global))
        counts = [int(p.eligible.sum()) for p, _ in tiles]
        total = int(np.floor(rate*sum(counts)+.5))
        quotas = common.allocate_budget(counts, total)
        prediction = np.full(task.n_entries, np.nan)
        rounds = []
        for tile_id, ((problem, mapping), quota) in enumerate(zip(tiles, quotas)):
            class PaidBridge:
                def __init__(self):
                    self.indices = []
                def acquire(inner, ids):
                    ids = np.asarray(ids, int).reshape(-1)
                    if np.any(ids < 0) or np.any(ids >= len(mapping)) or np.any(mapping[ids] < 0):
                        raise ValueError("Native selector attempted invalid/padded units")
                    oracle.acquire(mapping[ids], "acquisition")
                    inner.indices.extend(ids.tolist())
                    returned = []
                    for local in ids:
                        entries = task.entries_for(int(mapping[local]))
                        returned.append((oracle.cached_values(entries)-task.means[entries])/task.scales[entries])
                    rounds.append(dict(tile=tile_id, local_units=ids.tolist(), global_units=mapping[ids].tolist(),
                                       cumulative_cost=oracle.cost_total,state_hash=oracle.visible_state_hash))
                    if on_round is not None:
                        on_round(rounds[-1])
                    return np.asarray(returned, np.float32).reshape(len(ids),problem.features)
                def observed(inner):
                    ids = np.asarray(sorted(set(inner.indices)), int)
                    values = []
                    for local in ids:
                        entries = task.entries_for(int(mapping[local]))
                        values.append((oracle.cached_values(entries)-task.means[entries])/task.scales[entries])
                    return ids, np.asarray(values, np.float32).reshape(len(ids),problem.features)
            bridge = PaidBridge()
            selections = model.iter_select(problem, bridge, int(quota), rng) if hasattr(model,"iter_select") else iter([model.select(problem,bridge,int(quota),rng)])
            selection = None
            with execution_context(self.module,self.method,self.device):
                for current in selections:
                    selection = current
                    if on_reconstruction is not None:
                        on_reconstruction(tile_id,current.prediction,dict(current.metadata,state_hash=oracle.visible_state_hash,
                                          cumulative_cost=oracle.cost_total))
            if selection is None:
                raise RuntimeError("Native selector produced no reconstruction")
            output = np.asarray(selection.prediction)
            if output.shape != (problem.size, problem.features) or not np.isfinite(output).all():
                raise FloatingPointError("Native decoder returned an invalid output")
            for local in np.flatnonzero(problem.eligible):
                entries = task.entries_for(int(mapping[local]))
                prediction[entries] = task.means[entries]+task.scales[entries]*output[local]
        if not np.isfinite(prediction).all():
            raise FloatingPointError("Native tiled output is incomplete")
        self.last_prediction = prediction
        return prediction, dict(native_rate=rate, rounds=rounds, capabilities=asdict(self.capabilities),
                                stage_union_cost=oracle.cost_total, checkpoint_hash=manifest["checkpoint_hash"])
