#!/usr/bin/env bash
source /data4/ybwang/jar-diagnostics-20261023/scripts/environment.sh
# Accessible dependency from the official package matching the installed INLA.
export LD_LIBRARY_PATH=/data4/ybwang/jar-diagnostics-20261023/runtime/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}
