#!/usr/bin/env bash
set -u
source /data4/ybwang/jar-diagnostics-20261023/scripts/environment_r2.sh
exec 9>"$JAR_DIAGNOSTICS_ROOT/formal_controller.lock"
flock -n 9 || exit 73
date -Is >> "$JAR_DIAGNOSTICS_ROOT/logs/formal_launches.log"
nvidia-smi --query-gpu=index,uuid,name,utilization.gpu,memory.used,memory.free --format=csv >> "$JAR_DIAGNOSTICS_ROOT/logs/formal_launches.log"
"$JAR_DIAGNOSTICS_PYTHON" "$JAR_DIAGNOSTICS_ROOT/scripts/formal_controller.py" >> "$JAR_DIAGNOSTICS_ROOT/logs/formal_controller.log" 2>&1
run_status=$?
printf '%s\n' "$run_status" > "$JAR_DIAGNOSTICS_ROOT/logs/formal_controller.exitcode"
date -Is >> "$JAR_DIAGNOSTICS_ROOT/logs/formal_launches.log"
exit "$run_status"
