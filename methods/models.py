"""Checkpoint dispatch without importing torch for historical methods."""
from collectbench.utils import read_json
from .quality_acquisition.candidates import HistoricalModel
from .joint_acquisition import MODEL_KINDS


def fit_model(source, config, rng):
    if config.get("kind") in MODEL_KINDS:
        from .joint_acquisition.model import JointModel
        return JointModel.fit(source, config, rng)
    return HistoricalModel.fit(source, config, rng)


def load_model(path, device="cpu"):
    if read_json(str(path) + ".json").get("model_kind") in MODEL_KINDS:
        from .joint_acquisition.model import JointModel
        return JointModel.load(path, device=device)
    return HistoricalModel.load(path)
