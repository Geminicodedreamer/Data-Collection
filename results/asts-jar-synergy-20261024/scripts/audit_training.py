"""Independent byte/array and schedule audit of the registered training stages."""
import argparse
from pathlib import Path
import numpy as np
from collectbench.utils import array_hash, digest, seed_for
from collectbench.legacy_runtime.data import allocate_budget, grid_coordinates
from common import read, save, sha

p = argparse.ArgumentParser()
p.add_argument("--root", type=Path, required=True)
a = p.parse_args()
root = a.root
reg = read(root / "registration.json")
inputs = read(root / "inputs/frozen_inputs.json")["files"]
specs = {s["dataset"]: s for s in reg["base_panel"]["tasks"]}


def original(path):
    info = inputs[str(path)]
    result = root / info["path"]
    assert sha(result) == info["sha256"]
    return result


for info in inputs.values():
    assert sha(root / info["path"]) == info["sha256"], info["path"]
datasets, pairs, checkpoints, layouts = [], [], [], []
for d, spec in sorted(specs.items()):
    train = spec["provenance"]["checkpoint_training_records"]
    union = set(train["jar"]) | set(train["asts"])
    development = {s["sample_id"] for s in reg["base_panel"]["tasks"] if s["dataset"] == d}
    assert not union & development
    declared = spec["provenance"]["expected_data_identity"]["files"]
    assert digest({name: sha(root / "inputs/datasets" / d / name) for name in sorted(declared)}) == spec["provenance"]["expected_data_identity"]["data_hash"]
    for model, suffix in (("jar", ".json"), ("asts", ".collection.json")):
        assert sha(original(spec[f"{model}_checkpoint"])) == spec[f"{model}_checkpoint_hash"]
        meta = read(original(spec[f"{model}_checkpoint"] + suffix))
        if model == "jar": meta = {k:v for k,v in meta.items() if k != "checkpoint_hash"}
        assert digest(meta) == spec[f"{model}_metadata_hash"]
    parent = np.load(original(spec["jar_checkpoint"]), allow_pickle=False)
    prior_keys = [k for k in parent.files if not k.startswith("net_")]
    frozen_keys = prior_keys + [k for k in parent.files if k.startswith("net_impact.")]
    bank_dir = root / "training/mask_banks" / d
    bank = read(bank_dir / "bank.json")
    assert set(bank["identity"]["records"]) <= set(train["jar"])
    assert not set(bank["identity"]["records"]) & development
    for name, expected in bank["evidence_hashes"].items():
        assert sha(bank_dir / name) == expected
    records = {r["sample_id"]: r for r in bank["records"]}
    banks = {s: np.load(bank_dir / r["file"], allow_pickle=False) for s, r in records.items()}
    for record in banks.values():
        assert np.array_equal(record["purchased"].sum(axis=2), np.broadcast_to(record["counts"], record["purchased"].shape[:2]))
        assert np.all(np.diff(record["purchased"].astype(int), axis=1) >= 0)
    for seed in reg["adaptation"]["training_seeds"]:
        paired = {}
        for condition in ("random_control", "mask_mixture"):
            folder = root / "training/adaptation" / d / condition / f"s{seed}"
            report = read(folder / "adaptation.json")
            meta = read(folder / "model.npz.json")
            assert report["identity"]["protocol"] == reg["adaptation"]
            assert report["identity"]["parent_checkpoint_hash"] == spec["jar_checkpoint_hash"]
            assert report["identity"]["bank_hash"] == sha(bank_dir / "bank.json")
            assert report["schedule_hash"] == digest(report["schedule"])
            assert sha(folder / "model.npz") == report["checkpoint_hash"]
            model = np.load(folder / "model.npz", allow_pickle=False)
            assert model.files == parent.files
            for k in frozen_keys:
                assert np.array_equal(model[k], parent[k]), (d, condition, seed, k)
            updated = [k for k in model.files if k.startswith("net_") and not k.startswith("net_impact.") and not np.array_equal(model[k], parent[k])]
            assert updated
            assert set(meta["adaptation"]["training_record_ids"]) == set(records)
            assert not set(meta["adaptation"]["training_record_ids"]) & development
            assert len(report["schedule"]) == len(report["history"]) == 256
            for schedule, hist in zip(report["schedule"], report["history"]):
                step, sample, family, prefix, count = [schedule[k] for k in ("step", "sample_id", "family", "prefix", "count")]
                record = records[sample]
                assert family == step % 4
                mask = np.zeros(record["n_units"], bool)
                mask[np.random.default_rng(seed_for(seed, "matched_mask", step)).choice(len(mask), count, replace=False)] = True
                if condition == "mask_mixture" and family:
                    mask = banks[sample]["purchased"][family, prefix]
                assert array_hash(mask) == hist["mask_hash"]
                assert hist["purchase_count"] == int(mask.sum()) == count
                assert hist["cost_total"] == float(count)
                assert hist["sample_id"] == sample and hist["prefix"] == prefix and hist["step"] == step
                assert np.isfinite(hist["loss"])
            paired[condition] = report
            checkpoints.append(dict(dataset=d, condition=condition, adaptation_seed=seed,
                checkpoint_hash=report["checkpoint_hash"], frozen_arrays=frozen_keys,
                changed_encoder_context_decoder_arrays=updated, updates=256, masks_reconstructed=256))
            model.close()
        random, mixed = [paired[c] for c in ("random_control", "mask_mixture")]
        assert random["schedule"] == mixed["schedule"]
        shared_fields = ("step", "sample_id", "matched_family", "prefix", "purchase_count", "cost_total")
        different = 0
        for r, m in zip(random["history"], mixed["history"]):
            assert all(r[f] == m[f] for f in shared_fields)
            if r["matched_family"] == "random":
                assert r["mask_hash"] == m["mask_hash"]
            different += r["mask_hash"] != m["mask_hash"]
        pairs.append(dict(dataset=d, adaptation_seed=seed, matched_updates=256, same_random_family_updates=64,
                          differing_mask_updates=different, schedule_hash=random["schedule_hash"]))
    layout_dir = root / "training/layouts" / d
    fit = read(layout_dir / "fit.json")
    assert sha(layout_dir / "jar_feedback.checkpoint") == fit["checkpoint_hash"]
    original_asts = read(original(spec["asts_checkpoint"]))
    feedback = read(layout_dir / "jar_feedback.checkpoint")
    assert {k:v for k,v in feedback.items() if k != "ranking"} == {k:v for k,v in original_asts.items() if k != "ranking"}
    initial = int(original_asts["config"]["initial_sensors"])
    assert feedback["ranking"][:initial] == original_asts["ranking"][:initial]
    actual_meta = read(original(spec["asts_checkpoint"] + ".collection.json"))
    ids = actual_meta["training_record_ids"]
    if isinstance(ids, dict): ids = ids[d]
    assert set(fit["training_records"]) == set(ids)
    assert not set(ids) & development
    # Recompute the offline residual objective and each greedy decision from
    # saved training predictions, without rerunning or fitting any model.
    coords = grid_coordinates(tuple(feedback["layout"]["grid_shape"]))
    active = np.ptp(coords,axis=0) > 1e-12
    scores = np.load(layout_dir / "scores.npz",allow_pickle=False)["scores"]
    fields = [np.load(f,allow_pickle=False) for f in sorted(layout_dir.glob("training-*.npz"))]
    eligible = np.zeros(len(feedback["ranking"]),bool)
    for f in fields: eligible |= (f["mappings"]>=0).any(axis=0)
    assert len(fields) == len(ids) and len(scores) == len(fit["history"])
    for i, hist in enumerate(fit["history"]):
        chosen = hist["prefix"]
        recomputed = np.zeros(len(eligible))
        for f in fields:
            mapping = f["mappings"]
            total = int(np.floor(.4*len(f["unit_costs"])+1e-9))
            quotas = allocate_budget([(m>=0).sum() for m in mapping],total)
            paid = np.zeros(len(f["unit_costs"]),bool)
            for m, quota in zip(mapping,quotas):
                valid=m[chosen]
                paid[valid[valid>=0][:quota]]=True
            assert np.array_equal(paid,f["purchased"][i])
            mask = paid[f["unit_of_entry"]]
            assert np.array_equal(f["predictions"][i][mask],f["reference"][mask])
            err=np.abs(f["predictions"][i]-f["reference"])/f["scales"]
            uniterr=np.bincount(f["unit_of_entry"],weights=err/len(err),minlength=len(paid))
            for m in mapping:
                valid=m>=0
                recomputed[np.flatnonzero(valid)] += uniterr[m[valid]]
        recomputed /= len(fields)
        assert np.allclose(recomputed,scores[i],rtol=1e-12,atol=1e-12)
        if "next_unit" in hist:
            remaining=np.setdiff1d(np.flatnonzero(eligible),chosen)
            dist=np.min(np.linalg.norm(coords[remaining,None]-coords[chosen],axis=-1),axis=1)
            interior=coords[remaining][:,active]
            config=feedback["selected_config"]
            valid=(dist>=config["minimum_distance"]) & np.all((interior>=config["boundary_distance"]) & (interior<=1-config["boundary_distance"]),axis=1)
            remaining=remaining[valid]
            assert int(remaining[np.lexsort((remaining,-recomputed[remaining]))[0]]) == hist["next_unit"]
    for f in fields: f.close()
    layouts.append(dict(dataset=d, actual_fit_records=sorted(ids), unchanged_nonranking_configuration=True,
                        original_initial_sensors_preserved=True, fitted_prefixes=len(fit["history"]),
                        all_saved_residual_scores_and_greedy_choices_recomputed=True, checkpoint_hash=fit["checkpoint_hash"]))
    datasets.append(dict(dataset=d, joint_excluded_train_count=len(union), development=sorted(development),
                         train_development_overlap=[], data_hash=spec["provenance"]["expected_data_identity"]["data_hash"],
                         threshold_floors=[k for k,v in spec["thresholds"].items() if float(v) <= 1e-6],
                         thresholds=spec["thresholds"]))
    parent.close()
    for b in banks.values(): b.close()
save(root / "analysis/training_audit.json", dict(status="passed", datasets=datasets, layouts=layouts,
    matched_pairs=pairs, checkpoints=checkpoints, checkpoint_count=len(checkpoints), pair_count=len(pairs),
    reconstructed_masks=len(checkpoints)*256, original_inputs_verified=len(inputs),
    note="Array equality independently checked; saved mask hashes regenerated from registered seeds/bank. Acquisition head weights are fixed, but encoder changes can change its outputs."))
print(f"Training audit passed: {len(checkpoints)} checkpoints, {len(pairs)} matched pairs, {len(checkpoints)*256} masks")
