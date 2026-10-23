"""Inspect the documented -m entry point without running any experiment.

Intercept argument parsing, before run_manifest can be called. The only
temporary monkeypatch is local to this audit process; source files are untouched.
"""
import argparse
import importlib
import json
import os
from pathlib import Path
import runpy
import sys

sys.path.insert(0, os.environ['JAR_V3_REPO'])


class AuditComplete(Exception):
    pass


def inspect_modules(parser, *args, **kwargs):
    entry = sys.modules['__main__']
    canonical = importlib.import_module('collectbench.selection_value_diagnostics')
    record = {
        'audit_only': True,
        'experiment_executed': False,
        'entry_name': entry.__name__,
        'entry_spec_name': entry.__spec__.name,
        'canonical_name': canonical.__name__,
        'same_source_file': entry.__file__ == canonical.__file__,
        'same_module': entry is canonical,
        'same_sources_dictionary': entry._SOURCES is canonical._SOURCES,
        'trajectory_uses_entry_dictionary': entry.run_task.__globals__['_SOURCES'] is entry._SOURCES,
        'probes_import': 'from .selection_value_diagnostics import _SOURCES, _load_model, verify_trajectory',
        'source_location': 'collectbench/selection_value_probes.py:261',
        'failure_guard_location': 'collectbench/selection_value_probes.py:273',
        'conclusion': 'The documented -m entry point populates __main__._SOURCES; probes import a separate empty canonical module cache.',
        'source_modified': False,
    }
    assert record['same_source_file'] and not record['same_module']
    assert not record['same_sources_dictionary']
    root = Path(os.environ['JAR_V3_ROOT'])
    (root / 'provenance/cli_import_audit.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record, indent=2))
    raise AuditComplete


original = argparse.ArgumentParser.parse_args
argparse.ArgumentParser.parse_args = inspect_modules
try:
    runpy.run_module('collectbench.selection_value_diagnostics', run_name='__main__', alter_sys=True)
except AuditComplete:
    pass
finally:
    argparse.ArgumentParser.parse_args = original
