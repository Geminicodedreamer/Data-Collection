#!/usr/bin/env bash
set -eu -o pipefail
source /data4/ybwang/Data-Collection-action-pilot-v2-20261023/artifacts/jar-action-pilot-v2/scripts/environment.sh
exec 9>"$JAR_ACTION_ROOT/pilot.lock"
flock -n 9
"$JAR_ACTION_PYTHON" - <<'PY'
import json,os,subprocess
from pathlib import Path
r=Path(os.environ['JAR_ACTION_ROOT'])
assert subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()=='0382a9fcbc3043b8918d9ad3697190254739aff5'
for n in ['smoke-build','smoke-preflight','smoke-run','pilot-build','pilot-preflight']:
    assert int((r/(n+'.exitcode')).read_text())==0,n
for n in ['smoke-preflight.json','pilot-preflight.json']:
    d=json.loads((r/n).read_text())
    assert d['device']=='cuda' and d['cuda_available'] and d['checkpoints_verified'] and d['data_hashes_verified'] and d['actual_development_partitions_verified']
    assert not d['inla_required'] and d['test_records_evaluated']==0 and not d['thresholds_changed']
m=json.loads((r/'pilot.json').read_text())
assert len(m['tasks'])==28 and m['selection_seeds']==[0,1]
assert m['study']['registered_profile']=='pilot'
assert len(m['validation_panel'])==7 and all(len(v['ids'])==2 for v in m['validation_panel'].values())
assert m['diagnostic']=={'state_fractions':[0.0,0.2,0.3],'state_selectors':['random','asts','jar_full'],'random_batches':4,'max_single_units':16}
PY
exec "$JAR_ACTION_PYTHON" "$JAR_ACTION_ROOT/scripts/run_logged.py" pilot-run "$JAR_ACTION_PYTHON" -m collectbench.action_value_diagnostics --manifest artifacts/jar-action-pilot-v2/pilot.json --output artifacts/jar-action-pilot-v2/pilot --device cuda --resume
