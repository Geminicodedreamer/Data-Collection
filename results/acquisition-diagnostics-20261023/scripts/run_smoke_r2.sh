#!/usr/bin/env bash
set -u
source /data4/ybwang/jar-diagnostics-20261023/scripts/environment_r2.sh
exec 9>"$JAR_DIAGNOSTICS_ROOT/smoke_r2.lock"
flock -n 9 || exit 73
date -Is >> "$JAR_DIAGNOSTICS_ROOT/logs/smoke_r2_launches.log"
nvidia-smi --query-gpu=index,uuid,utilization.gpu,memory.used,memory.free --format=csv >> "$JAR_DIAGNOSTICS_ROOT/logs/smoke_r2_launches.log"
"$JAR_DIAGNOSTICS_PYTHON" -m collectbench.acquisition_diagnostics \
  --manifest "$JAR_DIAGNOSTICS_ROOT/smoke_manifest.json" \
  --output "$JAR_DIAGNOSTICS_ROOT/smoke_r2" --device cuda --resume \
  >> "$JAR_DIAGNOSTICS_ROOT/logs/smoke_r2.log" 2>&1
run_status=$?
printf '%s\n' "$run_status" > "$JAR_DIAGNOSTICS_ROOT/logs/smoke_r2.exitcode"
date -Is >> "$JAR_DIAGNOSTICS_ROOT/logs/smoke_r2_launches.log"
exit "$run_status"
