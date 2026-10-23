#!/usr/bin/env bash
set -u
source /data4/ybwang/jar-diagnostics-20261023/scripts/environment.sh
exec 9>"$JAR_DIAGNOSTICS_ROOT/smoke.lock"
flock -n 9 || exit 73
date -Is >> "$JAR_DIAGNOSTICS_ROOT/logs/smoke_launches.log"
nvidia-smi --query-gpu=index,uuid,utilization.gpu,memory.used,memory.free --format=csv >> "$JAR_DIAGNOSTICS_ROOT/logs/smoke_launches.log"
"$JAR_DIAGNOSTICS_PYTHON" -m collectbench.acquisition_diagnostics \
  --manifest "$JAR_DIAGNOSTICS_ROOT/smoke_manifest.json" \
  --output "$JAR_DIAGNOSTICS_ROOT/smoke" --device cuda --resume \
  >> "$JAR_DIAGNOSTICS_ROOT/logs/smoke.log" 2>&1
run_status=$?
printf '%s\n' "$run_status" > "$JAR_DIAGNOSTICS_ROOT/logs/smoke.exitcode"
date -Is >> "$JAR_DIAGNOSTICS_ROOT/logs/smoke_launches.log"
exit "$run_status"
