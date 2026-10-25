#!/bin/bash
set -euo pipefail
cd /data4/ybwang/Data-Collection-jar-review-20261025
export CUDA_VISIBLE_DEVICES=0
export OMP_NUM_THREADS=4
export MKL_NUM_THREADS=4
export OPENBLAS_NUM_THREADS=4
export NUMEXPR_NUM_THREADS=4
export PYTHONHASHSEED=0
export PYTHONNOUSERSITE=1
export PYTHONUNBUFFERED=1
export PYTHONPATH=/data4/ybwang/Data-Collection-jar-review-20261025/artifacts/jar-review-20261025/runtime/python-deps
STUDY=/data4/ybwang/asts-jar-synergy-restored-20261024
OUT=/data4/ybwang/Data-Collection-jar-review-20261025/artifacts/jar-review-20261025
PYTHON=/data4/ltfeng/qmix/venv/bin/python
"$PYTHON" "$OUT/scripts/bootstrap.py" > "$OUT/bootstrap.stdout.log" 2> "$OUT/bootstrap.stderr.log"
"$PYTHON" -m server.run_review_experiments --study-root "$STUDY" --data-root "$STUDY/inputs/datasets" --output "$OUT" --device cuda:0 > "$OUT/driver.stdout.log" 2> "$OUT/driver.stderr.log"
