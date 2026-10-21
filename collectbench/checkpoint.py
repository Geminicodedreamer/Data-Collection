from pathlib import Path
import json
import os
import numpy as np
from .utils import plain

def save_checkpoint(path, state):
    arrays = {}
    def encode(v):
        if isinstance(v, np.ndarray):
            key = f"array_{len(arrays)}"
            arrays[key] = v
            return {"__array__": key}
        if isinstance(v, dict):
            return {str(k): encode(x) for k, x in v.items()}
        if isinstance(v, (list, tuple)):
            return [encode(x) for x in v]
        return plain(v)
    metadata = encode(state)
    arrays["__metadata__"] = np.array(json.dumps(metadata, allow_nan=False))
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name+".tmp")
    with temporary.open("wb") as f:
        np.savez_compressed(f, **arrays)
        f.flush(); os.fsync(f.fileno())
    os.replace(temporary, path)

def load_checkpoint(path):
    with np.load(path, allow_pickle=False) as archive:
        def decode(v):
            if isinstance(v, dict) and set(v) == {"__array__"}:
                return archive[v["__array__"]].copy()
            if isinstance(v, dict):
                return {k: decode(x) for k, x in v.items()}
            if isinstance(v, list):
                return [decode(x) for x in v]
            return v
        return decode(json.loads(str(archive["__metadata__"])))
