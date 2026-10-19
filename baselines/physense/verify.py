"""Static syntax, integrity, dataset contracts and isolated metadata CLI checks.

Never imports an ML engine, loads a numeric dataset array, trains or infers.
"""
from pathlib import Path
from collections import Counter
import argparse
import ast
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import warnings
import importlib
import runpy

ROOT = Path(__file__).resolve().parent
EXPECTED = ("electricity","har","bsds500","beijing_air","household_power",
    "appliances_energy","mhealth","metro_traffic","daily_sports","occupancy_detection",
    "room_occupancy","seoul_bike","tetouan_power","movement_rss")


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(4*1024*1024), b""):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hash-data", action="store_true", help="Read bytes to verify every shared input data SHA-256")
    parser.add_argument("--data-root", type=Path, help="Root containing datasets/processed")
    args = parser.parse_args()
    errors, python_warnings, names = [], [], []
    project = json.loads((ROOT/"project.json").read_text(encoding="utf-8"))
    config_valid = False
    try:
        runpy.run_path(str(ROOT/"run.py"), run_name="_verify_config_bootstrap")
        cli = importlib.import_module(project["method"]+".runtime.cli")
        cli.validate_config(json.loads((ROOT/"config.json").read_text(encoding="utf-8")))
        config_valid = True
    except (ValueError, TypeError, KeyError) as error:
        errors.append("Invalid default configuration: "+str(error))
    data_root = (args.data_root if args.data_root is not None else cli.DEFAULT_ROOT).expanduser().resolve()
    if not (data_root/"datasets/processed").is_dir():
        raise SystemExit("Missing input datasets; supply --data-root with the shared data root")
    files = [p for p in ROOT.rglob("*.py") if not any(x in p.relative_to(ROOT).parts
        for x in ("tools","datasets","__pycache__",".verification"))]
    try:
        from pyflakes.checker import Checker
        from pyflakes import messages
    except ImportError:
        Checker = None
    for path in files:
        relative = path.relative_to(ROOT)
        try:
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(relative))
                compile(tree, str(relative), "exec")
            python_warnings += [dict(path=str(relative), message=str(w.message)) for w in caught]
            if relative.parts[0] not in ("upstream","native","vendor"):
                if Checker:
                    findings = Checker(tree, filename=str(relative)).messages
                    names += [str(m) for m in findings if not isinstance(m, messages.UnusedImport)]
                for node in ast.walk(tree):
                    if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("sparse_reconstruction"):
                        errors.append(f"External workspace dependency in {relative}")
        except (SyntaxError, UnicodeError) as error:
            errors.append(f"{relative}: {error}")
    if names:
        errors += names
    lock = json.loads((ROOT/"upstream.lock.json").read_text(encoding="utf-8"))
    upstream_count = 0
    for entry in lock["files"]:
        path = ROOT/"upstream"/entry["path"]
        if not path.is_file() or digest(path) != entry["sha256"]:
            errors.append("Vendored original hash mismatch: "+entry["path"])
        upstream_count += 1
    patches_verified = 0
    for manifest_name in ("native_patches.json", "vendor_patches.json"):
        manifest_path = ROOT/manifest_name
        if manifest_path.is_file():
            for entry in json.loads(manifest_path.read_text(encoding="utf-8")):
                path = ROOT/entry.get("target", entry.get("path"))
                if not path.is_file() or digest(path) != entry["modified_sha256"]:
                    errors.append("Compatibility patch hash mismatch: "+str(path.relative_to(ROOT)))
                patches_verified += 1
    recipes = json.loads((ROOT/"original_recipes.json").read_text(encoding="utf-8"))
    for recipe in recipes:
        planned = subprocess.run([sys.executable,"-I","-B",str(ROOT/"original.py"),
            "--recipe",recipe,"--dry-run"], cwd=ROOT, capture_output=True, text=True)
        if planned.returncode:
            errors.append("Native recipe dry-run failed: "+recipe)
    manifest = json.loads((ROOT/"dataset_manifest.json").read_text(encoding="utf-8"))
    for entry in manifest["files"]:
        path = data_root/"datasets/processed"/entry["path"]
        if not path.resolve().is_relative_to((data_root/"datasets/processed").resolve()) or path.is_symlink():
            errors.append("Dataset link escapes the shared root: "+entry["path"])
        elif not path.is_file() or path.stat().st_size != entry["bytes"]:
            errors.append("Missing/truncated shared dataset: "+entry["path"])
        elif args.hash_data and digest(path) != entry["sha256"]:
            errors.append("Shared dataset hash mismatch: "+entry["path"])
    contracts = []
    for name in EXPECTED:
        folder = data_root/"datasets/processed"/name
        metadata = json.loads((folder/"metadata.json").read_text(encoding="utf-8"))
        normalization = json.loads((folder/"normalization.json").read_text(encoding="utf-8"))
        records = [json.loads(line) for line in (folder/"index.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
        split_counts = dict(Counter(r["split"] for r in records))
        if split_counts != metadata["split_counts"]:
            errors.append(name+": split/index mismatch")
        if len({r["sample_id"] for r in records}) != len(records):
            errors.append(name+": duplicate sample IDs")
        if name != "bsds500" and (len(normalization["mean"]) != len(normalization["std"])
                or any(s <= 0 for s in normalization["std"])):
            errors.append(name+": invalid normalization")
        contracts.append(dict(dataset=name, splits=split_counts, metadata_checked=True))
    # Copy only code/configuration to an independent, arbitrary path.
    # Data is an explicit external input; no workspace code PYTHONPATH is supplied.
    verification = ROOT/".verification"
    verification.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="relocated_", dir=verification) as directory:
        relocated = Path(directory).resolve()
        if not relocated.is_relative_to(verification.resolve()):
            raise ValueError("Unexpected relocation path")
        for name in ("run.py","__init__.py","project.json","config.json"):
            shutil.copy2(ROOT/name, relocated/name)
        shutil.copytree(ROOT/"runtime", relocated/"runtime", ignore=shutil.ignore_patterns("__pycache__"))
        environment = os.environ.copy()
        environment.pop("PYTHONPATH", None)
        result = subprocess.run([sys.executable,"-I","-B",str(relocated/"run.py"),"describe","--data-root",str(data_root)],
            cwd=verification, env=environment, capture_output=True, text=True, encoding="utf-8")
        if result.returncode:
            errors.append("Relocated metadata CLI failed: "+result.stderr[-2000:])
        else:
            described = json.loads(result.stdout)
            if {r["dataset"] for r in described} != set(EXPECTED):
                errors.append("Relocated CLI did not describe all 14 datasets")
    r_files = [p for p in ROOT.rglob("*.R") if "tools" not in p.parts]
    r_status = "not_applicable"
    if r_files:
        r_tools = ROOT/"tools/r_parser"
        if r_tools.exists() and sys.platform == "win32" and sys.version_info[:2] == (3, 12):
            sys.path.insert(0, str(r_tools))
        try:
            from tree_sitter_language_pack import get_parser
            r_parser = get_parser("r")
            r_status = "passed"
            for path in r_files:
                tree = r_parser.parse(path.read_bytes())
                if tree.root_node.has_error:
                    errors.append("R syntax error: "+str(path.relative_to(ROOT)))
                    r_status = "failed"
        except ImportError:
            r_status = "unavailable"
            errors.append("Install requirements-check.txt to parse R")
    report = dict(passed=not errors, scope="static_and_metadata_only", errors=errors,
        python_files=len(files), python_syntax_warnings=python_warnings,
        pyflakes_available=Checker is not None, upstream_files_verified=upstream_count,
        config_valid=config_valid, compatibility_patches_verified=patches_verified,
        native_recipe_dry_runs=len(recipes),
        upstream_commit=lock["commit"], datasets=contracts, local_data_files=0, local_data_bytes=0,
        data_root=str(data_root), data_storage="shared_external",
        input_data_files=len(manifest["files"]), input_data_bytes=sum(e["bytes"] for e in manifest["files"]),
        data_sha256_verified=args.hash_data, relocated_metadata_cli=result.returncode == 0,
        r_files=len(r_files), r_syntax=r_status, model_imported=False,
        training_executed=False, inference_executed=False, numeric_arrays_loaded=False)
    (ROOT/"validation.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k not in ("datasets","python_syntax_warnings")}, ensure_ascii=False))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
