"""Compatibility import; common logic lives in collectbench.legacy_runtime."""
from pathlib import Path
import sys
_repo = str(Path(__file__).resolve().parents[3])
if _repo not in sys.path:
    sys.path.insert(0, _repo)
from collectbench.legacy_runtime.torch_support import *
