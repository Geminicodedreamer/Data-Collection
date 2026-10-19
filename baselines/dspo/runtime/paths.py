"""Resolve external input data; all imported code stays inside this project."""
from pathlib import Path
import json
import os

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def default_data_root():
    configured = os.environ.get("SPARSE_DATA_ROOT")
    if configured:
        return Path(configured).expanduser().resolve()
    project = json.loads((PROJECT_ROOT/"project.json").read_text(encoding="utf-8"))
    return (PROJECT_ROOT/Path(project["data_root"]).expanduser()).resolve()
