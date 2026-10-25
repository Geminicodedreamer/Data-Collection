# Restore all input and output evidence

The ordered parts are each below 80 MiB (48 MiB maximum). This is self-contained:
`study/` contains the complete original restored synergy study, and `run/`
contains every new fit, training history, mask, purchase ledger, sealed plan,
prediction, result, registration, statistics and log. Only installed dependencies
and disposable Python/test caches are excluded. The pinned installation logs,
CUDA/Python versions and environment are retained in `run/bootstrap/`.

```bash
sha256sum -c PART_SHA256SUMS
cat raw-evidence.tar.gz.part-* > raw-evidence.tar.gz
sha256sum -c ARCHIVE_SHA256SUMS
mkdir restored
tar -xzf raw-evidence.tar.gz -C restored
```

Every uncompressed member SHA-256 is in `publication/archive_manifest.json`.
Use fixed code commit `2ebd28b8647bd7e7b78833db8375e9495e5b0070`, install the recorded
requirements-review.txt environment and retain its CUDA PyTorch build for inference.
Verification and statistical recomputation need no training or GPU inference.
From that code checkout, substitute the absolute restored paths:

```bash
python -m server.review_external_decoders --study-root /RESTORED/study --output /RESTORED/run/external-full --verify-only
python -m server.review_selection --study-root /RESTORED/study --output /RESTORED/run/selection-full --verify-only
python -m server.review_external_decoders --study-root /RESTORED/study --output /RESTORED/run/deep-full-s0 --verify-only
python -m server.review_external_decoders --study-root /RESTORED/study --output /RESTORED/run/deep-full-s1 --verify-only
python -m server.review_external_decoders --study-root /RESTORED/study --output /RESTORED/run/deep-full-s2 --verify-only
python -m server.review_statistics --study-root /RESTORED/study --output /RESTORED/recomputed-statistics
PYTHONPATH=. python /RESTORED/run/scripts/analyze.py --root /RESTORED/run
PYTHONPATH=. python /RESTORED/run/scripts/write_report.py --root /RESTORED/run
```

Also verify external-smoke, selection-smoke and deep-smoke with their respective
programs. All eight verification runs, source-cluster statistics, combined tables
and REPORT.md were independently recomputed before upload; see
`publication/restore_verification.json` and full restore command logs.
Only absolute input paths in statistics provenance change after moving directories;
all statistics and input hashes must match. Do not edit old manifest/identity JSON.
To perform new inference, use a fresh output registration with restored study/data
paths; do not resume a run under changed code, runtime or parameters.

`run/SHA256SUMS.json` is the original queue snapshot and includes the then-installed
runtime. Its excluded installation tree is not a missing evidence claim; use this
publication's member and part manifest for complete portable archive verification.
