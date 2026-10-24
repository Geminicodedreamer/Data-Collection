# Evidence restoration and independent recomputation

Run from this results directory. All shards are ordered and below 80 MiB.

```bash
sha256sum -c PART_SHA256SUMS
cat raw-evidence.tar.gz.part-* > raw-evidence.tar.gz
sha256sum -c ARCHIVE_SHA256SUMS
mkdir restored
tar -xzf raw-evidence.tar.gz -C restored
```

`publication/archive_manifest.json` records every part and every uncompressed
member SHA-256. All original prepared data for these seven datasets, all parent
JAR/ASTS weights/sidecars, all 42 adapted weights, training masks/predictions,
complete acquisition plans, purchases, trajectory predictions, matched-state
sealed plans/predictions, environment and failures are inside the archive.
Only installed dependency binaries and disposable caches are excluded.

Use the exact code commit in `study-identity.json` for verification. Install
`requirements-collection-dev.txt`, the recorded CUDA Torch build and packages in
the environment logs. Original absolute paths in JSON are immutable provenance;
analysis scripts resolve evidence relative to the restored root. Training/input
audit uses the archived input mapping and never opens the original server paths.

For each of baseline-smoke, smoke-* and pilot-*:

```bash
python -m collectbench.selection_value_diagnostics --verify-only --output restored/PROFILE
python -m collectbench.selection_value_report --results restored/PROFILE/results.json --manifest restored/PROFILE/manifest.json --output restored/PROFILE/recomputed-report
```

Then run, from the fixed code checkout with it on PYTHONPATH:

```bash
python restored/scripts/audit_training.py --root restored
python restored/scripts/cache_audit.py --root restored
python restored/scripts/analyze.py --root restored
python restored/scripts/audit.py --root restored
python restored/scripts/write_report.py --root restored
```

This exact restore check was completed before publication for every profile;
`publication/restore_verification.json` and stdout/stderr show the commands,
exit statuses and byte-identical recomputed outputs. No GPU inference or
retraining is required to re-evaluate saved predictions. To rerun inference,
build fresh manifests using explicit path maps to restored/inputs/models,
restored/inputs/datasets and restored/training. Do not edit identity files or
resume the old run under a different environment/code/path identity.
