import importlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

sys.path.insert(0, os.environ['JAR_V3_REPO'])
from collectbench.utils import file_hash, source_identity
import torch

root = Path(os.environ['JAR_V3_ROOT'])
modules = {}
for name in ('torch', 'numpy', 'scipy', 'yaml', 'psutil'):
    module = importlib.import_module(name)
    modules[name] = dict(version=str(module.__version__), path=module.__file__)
assert torch.cuda.is_available()
tensor = torch.arange(32, dtype=torch.float32, device='cuda:0').square()
torch.cuda.synchronize('cuda:0')
assert tensor.is_cuda and float(tensor.sum()) == sum(i*i for i in range(32))
for name, command in (
    ('nvidia-smi', ['nvidia-smi']),
    ('packages', [sys.executable, '-m', 'pip', 'list', '--format=freeze']),
):
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    (root / 'provenance' / (name + '.txt')).write_text(result.stdout)
    assert result.returncode == 0
    print(name + ': saved full stdout/stderr; exit 0')
environment = dict(source=source_identity(), python=sys.version, executable=sys.executable,
    platform=platform.platform(), modules=modules, physical_gpu=1,
    gpu_uuid='GPU-29217002-9548-52fc-06a1-7045f669b3a0',
    cuda_visible_devices=os.environ['CUDA_VISIBLE_DEVICES'], device='cuda:0',
    torch_cuda=torch.version.cuda, cuda_available=torch.cuda.is_available(),
    gpu=torch.cuda.get_device_name(0), cuda_actual_tensor_test_passed=True,
    environment={key: os.environ.get(key) for key in ('PYTHONNOUSERSITE','PYTHONPATH','PYTHONHASHSEED',
        'OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS')},
    dependencies_installed_locally=True, shared_environment_modified=False,
    docs={name: file_hash(name) for name in ('docs/JAR_SELECTION_VALUE_DIAGNOSIS.md',
        'docs/JAR_SELECTION_VALUE_SERVER_PROMPT.md')})
assert environment['source']['source_commit'] == '929cdaaf3230c66a784ff855b557474ed6ddd667'
(root / 'provenance/environment.json').write_text(json.dumps(environment, indent=2) + '\n')
print(json.dumps(environment, indent=2))
