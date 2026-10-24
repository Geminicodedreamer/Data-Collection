# Evidence restoration and recomputation

Run from this result directory. Each archive part is smaller than 80 MiB. It is
a normal Git object, not a Git LFS pointer. Numeric suffix order is required.
The original server artifacts and older results have been preserved.

```bash
sha256sum -c PART_SHA256SUMS
cat raw-evidence.tar.gz.part-* > raw-evidence.tar.gz
sha256sum -c ARCHIVE_SHA256SUMS
mkdir restored-evidence
tar -xzf raw-evidence.tar.gz -C restored-evidence
(cd restored-evidence && sha256sum -c ../evidence_members.sha256)
```

`publication/archive_manifest.json` lists every member, byte count, SHA-256, and
part SHA-256. The archive includes all new manifests, identity files, results,
CSV, reports, preflights, logs, scripts, complete trajectory decisions/ledgers and
prediction/mask arrays, and all matched-state sealed plans, evaluations, and
prediction arrays. A verbatim 114-control subset of the earlier v3 CLI-fix run
and its original metadata is included in `historical_reference/`; that subset
supports the control comparison and is not a complete independently verifiable
copy of the older nine-arm study.

Only local caches, test temporary files, and Python bytecode are excluded. No
raw data release, checkpoint binaries or installed site-packages are bundled;
their identity hashes, registered source paths and environment are retained.
The full original prepared data and model are required to repeat inference.
The recorded predictions suffice to independently recompute these saved results.

Check out code commit `036291a698bafd403ab474731c7f23c9a16a59af` in a separate
worktree. Use Python and package versions recorded in `logs/environment.stdout.log`
and `logs/pip-freeze.stdout.log`. From that code checkout, set `RESTORED` to the
absolute path of the restored directory and run:

```bash
python -m collectbench.selection_value_diagnostics --verify-only --output "$RESTORED/smoke"
python -m collectbench.selection_value_diagnostics --verify-only --output "$RESTORED/pilot"
python -m collectbench.selection_value_report --results "$RESTORED/smoke/results.json" --manifest "$RESTORED/smoke/manifest.json" --output "$RESTORED/smoke/recomputed-report"
python -m collectbench.selection_value_report --results "$RESTORED/pilot/results.json" --manifest "$RESTORED/pilot/manifest.json" --output "$RESTORED/pilot/recomputed-report"
python "$RESTORED/scripts/analyze.py" --root "$RESTORED"
python "$RESTORED/scripts/audit_protocol.py" --root "$RESTORED"
```

The analysis script resolves evidence only within the supplied restored tree,
including the bundled old controls; original absolute JSON paths are preserved
as provenance and are not used to read server evidence. Both verify-only runs,
both eight-file automatic report sets, and every custom analysis output were
checked after a fresh restoration. Their contents match the archived versions
byte for byte; the verification log is in `publication/restore_verification.json`.
This recomputation is offline and does not invoke a model or allocate a GPU.

To rerun actual inference on another machine, use the archived registration and
the documented explicit data/checkpoint path mapping, then pass CUDA explicitly.
The saved `scripts/environment.sh` records the original server setup and must be
adapted for new machine paths. Never resume an old output after code, manifest,
or environment identity changes.
