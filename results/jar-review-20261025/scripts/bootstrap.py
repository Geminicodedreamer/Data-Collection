"""Logged environment preparation and immutable archived-input audit."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time

out = Path(__file__).resolve().parents[1]
code = Path.cwd()
study = Path('/data4/ybwang/asts-jar-synergy-restored-20261024')
source_commit = '241cdbb1eb019e088c23f6a1ba1e3e7dbabeb8fa'
prefix = 'results/asts-jar-synergy-20261024/'
logs = out / 'bootstrap'
logs.mkdir(parents=True, exist_ok=True)
commands = []

def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + '\n')

def run(label, argv):
    started = datetime.datetime.now(datetime.timezone.utc).isoformat()
    tick = time.monotonic()
    with (logs / (label + '.stdout.log')).open('wb') as stdout, (logs / (label + '.stderr.log')).open('wb') as stderr:
        r = subprocess.run(argv, stdout=stdout, stderr=stderr)
    row = dict(label=label, argv=argv, shell_command=shlex.join(argv), cwd=str(code),
        started_utc=started, finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        elapsed_seconds=time.monotonic()-tick, exit_code=r.returncode)
    commands.append(row)
    save(logs / 'commands.json', commands)
    print(label, r.returncode, flush=True)
    if r.returncode:
        raise SystemExit(r.returncode)

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1024*1024), b''):
            h.update(b)
    return h.hexdigest()

run('code-commit', ['git', 'rev-parse', 'HEAD'])
run('nvidia-smi', ['nvidia-smi'])
run('gpu-identity', ['nvidia-smi', '--query-gpu=index,name,uuid,memory.total,memory.used,driver_version,utilization.gpu', '--format=csv'])
run('python-before', [sys.executable, '-c', 'import sys,torch; print(sys.version); print(torch.__version__,torch.version.cuda,torch.cuda.is_available()); print(torch.cuda.get_device_name(0)); print(torch.ones(1,device="cuda:0"))'])
run('pip-before', [sys.executable, '-m', 'pip', 'freeze'])
run('archive-manifest', ['git', 'show', source_commit+':'+prefix+'publication/archive_manifest.json'])
manifest = json.loads((logs / 'archive-manifest.stdout.log').read_text())
checks = []
for name, expected in manifest['member_sha256'].items():
    actual = sha(study / name)
    if actual != expected:
        raise ValueError('Restored evidence differs from fixed result commit: '+name)
    checks.append(dict(path=name, sha256=actual))
save(logs / 'input-verification.json', dict(status='passed', source_result_commit=source_commit,
    archive_sha256=manifest['sha256'], verified_members=len(checks), members=checks))
save(logs / 'input-tree-before.json', {str(p.relative_to(study)):sha(p) for p in sorted(study.rglob('*'))
    if p.is_file() and '__pycache__' not in p.parts})
print('input SHA-256 audit passed',len(checks),flush=True)
runtime = out / 'runtime'
runtime.mkdir(exist_ok=True)
constraints = runtime / 'constraints.txt'
constraints.write_text('numpy==1.26.4\nscipy==1.17.1\nPyYAML==6.0.3\npsutil==7.2.2\npytest==9.1.1\niniconfig==2.3.0\npackaging==26.2\npluggy==1.6.0\nPygments==2.20.0\n')
run('install-review', [sys.executable, '-m', 'pip', 'install', '-r', 'requirements-review.txt',
    '--target', str(runtime/'python-deps'), '-c', str(constraints)])
run('pip-after', [sys.executable, '-m', 'pip', 'freeze'])
run('python-after', [sys.executable, '-c', 'import sys,torch,numpy,sklearn; print(sys.version); print(torch.__version__,torch.version.cuda,torch.cuda.is_available()); print(numpy.__version__,sklearn.__version__); print(torch.cuda.get_device_name(0)); assert torch.__version__=="2.6.0+cu124" and torch.cuda.is_available()'])
save(logs / 'environment.json', dict(environment={k:os.environ.get(k) for k in
    ['CUDA_VISIBLE_DEVICES','OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS','PYTHONHASHSEED','PYTHONNOUSERSITE','PYTHONUNBUFFERED','PYTHONPATH']},
    interpreter=sys.executable, source_result_commit=source_commit, study_root=str(study), output=str(out)))
save(logs / 'status.json', dict(status='completed', commands=commands))
