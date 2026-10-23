from __future__ import annotations
from .data import SparseDataset


def checkpoint_training_ids(metadata, kind, dataset):
    """Actual and configured fit populations, conservatively combined for audits."""
    def ids(value, label):
        if (not isinstance(value, list) or not value
                or any(not isinstance(x, str) or not x for x in value)):
            raise ValueError(label + " must identify nonempty training record IDs")
        return set(value)
    if kind == "jar":
        return (ids(metadata.get("record_ids"), "JAR prior")
                | ids(metadata.get("neural_record_ids"), "JAR network"))
    if kind != "asts":
        raise ValueError("Unknown checkpoint kind")
    actual = metadata.get("training_record_ids")
    actual = actual.get(dataset) if isinstance(actual, dict) else actual
    result = ids(actual, "ASTS")
    configured = metadata.get("config", {}).get("training_record_ids", {})
    if configured:
        configured = configured.get(dataset) if isinstance(configured, dict) else configured
        result |= ids(configured, "ASTS configured population")
    return result

def partition_training(records,fraction=.2):
    """Hold out the last source block; remove every window crossing its boundary."""
    records=list(records)
    if len(records)<5: raise ValueError("Too few training records for a nested configuration split")
    subjects=sorted({r.get("subject_id") for r in records if "subject_id" in r})
    if len(subjects)>1:
        count=max(1,int(len(subjects)*fraction))
        heldout=set(subjects[-count:])
        return [r for r in records if r.get("subject_id") not in heldout],[r for r in records if r.get("subject_id") in heldout]
    records=sorted(records,key=lambda r:(r.get("start",r.get("array_index",0)),r["sample_id"]))
    cut=max(1,min(len(records)-1,int(len(records)*(1-fraction))))
    development=records[cut:]
    if "start" in development[0]:
        boundary=development[0]["start"]
        training=[r for r in records[:cut] if r["stop"]<=boundary]
    else:
        training=records[:cut]
    if not training or not development: raise ValueError("Nested source blocks cannot be separated without overlap")
    return training,development

def training_source(dataset,root,layout="current",minimum_validation=20):
    source=SparseDataset(dataset,"train",root,layout)
    if source.metadata["split_counts"].get("val",0)<minimum_validation:
        source.records,_=partition_training(source.records)
        source.by_id={r["sample_id"]:r for r in source.records}
    return source

def selection_source(dataset,root,layout="current",minimum_validation=20):
    official=SparseDataset(dataset,"val",root,layout)
    if len(official)>=minimum_validation: return official,"val"
    source=SparseDataset(dataset,"train",root,layout)
    _,source.records=partition_training(source.records)
    source.by_id={r["sample_id"]:r for r in source.records}
    return source,"train_nested"
