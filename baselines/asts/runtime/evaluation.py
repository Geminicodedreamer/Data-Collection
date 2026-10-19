"""Held-out evaluation, separated from acquisition to keep references hidden."""
from pathlib import Path
import json
import numpy as np


def evaluate_record(benchmark, index, archive):
    normalized, valid, record = benchmark.normalized(index)
    raw, _, _ = benchmark.source.original(index)
    with np.load(archive, allow_pickle=False) as output:
        prediction = output["prediction"]
        normalized_prediction = output["normalized_prediction"]
        observed, target = output["observed_mask"], output["target_mask"]
        if prediction.shape != raw.shape or not np.array_equal(target, valid & ~observed):
            raise ValueError("Prediction layout or held-out target mask is inconsistent")
        if not np.isfinite(prediction[valid]).all():
            raise FloatingPointError("Non-finite held-out predictions")
        delta = prediction[target]-raw[target]
        normalized_delta = normalized_prediction[target]-normalized[target]
        return dict(sample_id=record["sample_id"], targets=int(target.sum()),
            squared_error=float(np.square(delta).sum()), absolute_error=float(np.abs(delta).sum()),
            normalized_squared_error=float(np.square(normalized_delta).sum()),
            normalized_absolute_error=float(np.abs(normalized_delta).sum()))


def summarize(records):
    count = sum(r["targets"] for r in records)
    if count == 0:
        raise ValueError("No held-out targets")
    return dict(records=len(records), targets=count,
        rmse=float(np.sqrt(sum(r["squared_error"] for r in records)/count)),
        mae=sum(r["absolute_error"] for r in records)/count,
        normalized_rmse=float(np.sqrt(sum(r["normalized_squared_error"] for r in records)/count)),
        normalized_mae=sum(r["normalized_absolute_error"] for r in records)/count)


def write_report(path, records, metadata):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(dict(metadata=metadata, metrics=summarize(records),
        records=records), indent=2, ensure_ascii=False), encoding="utf-8")
