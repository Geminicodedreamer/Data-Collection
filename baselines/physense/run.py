"""Standalone entry point; imports only this directory and installed packages."""
from pathlib import Path
import importlib.util
import sys
ROOT = Path(__file__).resolve().parent
NAME = 'physense'
spec = importlib.util.spec_from_file_location(NAME, ROOT / "__init__.py", submodule_search_locations=[str(ROOT)])
module = importlib.util.module_from_spec(spec)
sys.modules[NAME] = module
spec.loader.exec_module(module)
if __name__ == "__main__":
    from importlib import import_module
    import_module(NAME + ".runtime.cli").main(NAME)
