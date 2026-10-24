#!/usr/bin/env bash
set -uo pipefail
source /data4/ybwang/Data-Collection-selection-v3-cli-fix-20261024/artifacts/jar-selection-value-v3-cli-fix/scripts/environment.sh
"$JAR_V3_PYTHON" "$JAR_V3_ROOT/scripts/run_logged.py" pilot-run "$JAR_V3_PYTHON" -m collectbench.selection_value_diagnostics --manifest artifacts/jar-selection-value-v3-cli-fix/pilot.json --output artifacts/jar-selection-value-v3-cli-fix/pilot --device cuda:0 --resume
jar_run_code=$?
"$JAR_V3_PYTHON" "$JAR_V3_ROOT/scripts/run_logged.py" pilot-verify "$JAR_V3_PYTHON" -m collectbench.selection_value_diagnostics --verify-only --output artifacts/jar-selection-value-v3-cli-fix/pilot
jar_verify_code=$?
"$JAR_V3_PYTHON" "$JAR_V3_ROOT/scripts/run_logged.py" pilot-report "$JAR_V3_PYTHON" -m collectbench.selection_value_report --results artifacts/jar-selection-value-v3-cli-fix/pilot/results.json --manifest artifacts/jar-selection-value-v3-cli-fix/pilot/manifest.json --output artifacts/jar-selection-value-v3-cli-fix/pilot/report
jar_report_code=$?
"$JAR_V3_PYTHON" - "$jar_run_code" "$jar_verify_code" "$jar_report_code" <<'PY'
import datetime,json,os,sys
from pathlib import Path
record=dict(finished_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    run_exitcode=int(sys.argv[1]),verify_exitcode=int(sys.argv[2]),report_exitcode=int(sys.argv[3]))
Path(os.environ['JAR_V3_ROOT'],'provenance','pilot_driver_completion.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(record))
PY
if (( jar_run_code != 0 || jar_verify_code != 0 || jar_report_code != 0 )); then
    exit 1
fi
