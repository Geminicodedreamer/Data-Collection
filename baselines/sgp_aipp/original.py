"""Run a local copy of an author's experiment; --list/--dry-run execute no model."""
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def main():
    recipes = json.loads((ROOT/"original_recipes.json").read_text(encoding="utf-8"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--recipe", choices=recipes)
    parser.add_argument("--dry-run", action="store_true")
    args, extra = parser.parse_known_args()
    if args.list:
        print(json.dumps(recipes, indent=2, ensure_ascii=False))
        return
    if not args.recipe:
        parser.error("--recipe is required unless --list is supplied")
    recipe = recipes[args.recipe]
    entry = (ROOT/recipe["script"]).resolve()
    if not entry.is_relative_to(ROOT):
        raise ValueError("Native entry point must be local")
    if extra[:1] == ["--"]:
        extra = extra[1:]
    if recipe.get("language") == "r":
        executable = shutil.which("Rscript")
        if executable is None and not args.dry_run:
            raise RuntimeError("Install R and R-INLA before running the native ASTS experiment")
        command = [executable or "Rscript", "--vanilla", str(entry)]
    else:
        command = [sys.executable, str(entry)]
    command += recipe.get("arguments", [])+extra
    cwd = (ROOT/recipe["cwd"]).resolve()
    environment = os.environ.copy()
    local_paths = [entry.parent, ROOT/"native", ROOT/"native/utils", ROOT/"native/utils/RBF-master"]
    environment["PYTHONPATH"] = os.pathsep.join(str(p) for p in local_paths if p.is_dir())
    environment["R_LIBS_USER"] = str(ROOT/".R/library")
    environment["BASELINE_PROJECT_ROOT"] = str(ROOT)
    environment["BASELINE_NATIVE_DATA"] = str(ROOT/"native_data")
    if args.dry_run:
        print(json.dumps(dict(command=command, cwd=str(cwd),
            pythonpath=environment["PYTHONPATH"], native_data=environment["BASELINE_NATIVE_DATA"]),
            indent=2, ensure_ascii=False))
        return
    cwd.mkdir(parents=True, exist_ok=True)
    subprocess.run(command, cwd=cwd, env=environment, check=True)


if __name__ == "__main__":
    main()
