from pathlib import Path
import json
import numpy as np
import pytest
from collectbench.data import DATASETS,SparseDataset,resolve_dataset,build_task
from collectbench.utils import file_hash

def make_fixture(root):
    d=root/"movement_rss"; (d/"masks").mkdir(parents=True)
    records=[dict(sample_id="train",split="train",start=0,stop=2,channel_start=0,channel_stop=4),
             dict(sample_id="tail",split="test",start=2,stop=3,channel_start=0,channel_stop=4)]
    (d/"index.jsonl").write_text("".join(json.dumps(r)+"\n" for r in records),encoding="utf-8")
    (d/"metadata.json").write_text(json.dumps(dict(grouped_channels=True,split_counts={"train":1,"test":1},channels=list("abcd"),completion_release="fixture")),encoding="utf-8")
    (d/"normalization.json").write_text(json.dumps(dict(fit_split="train",mean=[0]*4,std=[1]*4)),encoding="utf-8")
    np.save(d/"values.npy",np.arange(12.).reshape(3,4))
    np.save(d/"valid_mask.npy",np.ones((3,4),bool))
    np.save(d/"masks/unit_counts.npy",np.array([2,1]))
    np.save(d/"masks/observed_masks.npy",np.array([[[1]],[[0]]],np.uint8))
    (d/"masks/metadata.json").write_text(json.dumps(dict(bitorder="little",index_sha256=file_hash(d/"index.jsonl"))),encoding="utf-8")
    (d/"masks/conditions.json").write_text(json.dumps(dict(conditions=[dict(index=0,retention_rate=.2,pattern="random",seed=0)])),encoding="utf-8")
    return d

def test_original_index_row_and_native_tail(tmp_path):
    make_fixture(tmp_path)
    source=SparseDataset("movement_rss","test",tmp_path)
    values,valid,record=source.original()
    assert len(DATASETS)==14 and values.shape==(1,4) and record["_index_row"]==1
    mask=source.stored_mask()
    assert mask.shape==(1,4) and not mask.any()
    task,reference,_=build_task(source,0,.2,dict(budget_fraction=1.,initial_fraction=0.,groups={}),0)
    assert task.n_units==1 and task.n_entries==4
    assert np.array_equal(reference,[8.,9.,10.,11.])

def test_group_with_invalid_channel_is_not_target(tmp_path):
    d=make_fixture(tmp_path)
    valid=np.ones((3,4),bool);valid[0,1]=False;np.save(d/"valid_mask.npy",valid)
    source=SparseDataset("movement_rss","train",tmp_path)
    task,reference,_=build_task(source,0,.2,dict(budget_fraction=1.,initial_fraction=0.),0)
    assert task.n_units==1 and task.n_entries==4
    assert np.array_equal(task.target_ids,np.arange(4,8))

def test_explicit_legacy_path(tmp_path):
    (tmp_path/"datasets/processed").mkdir(parents=True)
    make_fixture(tmp_path/"datasets/processed")
    assert resolve_dataset(tmp_path,"movement_rss","legacy").is_dir()
    with pytest.raises(FileNotFoundError): resolve_dataset(tmp_path,"movement_rss","current")


def test_all_available_source_metadata_and_physical_mask_contracts():
    data_root=Path(__file__).resolve().parents[2]/"data/sparse_data"
    if not data_root.exists(): pytest.skip("External source data are not installed")
    from collections import Counter
    for name in DATASETS:
        directory=data_root/name
        metadata=json.loads((directory/"metadata.json").read_text(encoding="utf-8"))
        index=[json.loads(line) for line in (directory/"index.jsonl").read_text(encoding="utf-8").splitlines()]
        assert dict(Counter(r["split"] for r in index))==metadata["split_counts"]
        assert all(r.get("mask_array_index",i)==i for i,r in enumerate(index))
        packed=json.loads((directory/"masks/metadata.json").read_text(encoding="utf-8"))
        assert packed["bitorder"]=="little" and packed["index_sha256"]==file_hash(directory/"index.jsonl")

def test_lfs_pointer_is_not_a_numeric_array(tmp_path):
    from collectbench.data import checked_npy
    path=tmp_path/"values.npy"
    path.write_text("version https://git-lfs.github.com/spec/v1\noid sha256:fixture\nsize 4096\n",encoding="ascii")
    with pytest.raises(ValueError,match="LFS pointer"): checked_npy(path)
