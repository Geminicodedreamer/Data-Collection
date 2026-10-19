"""Explicit full train/reload/test runner for this standalone method only."""
from pathlib import Path
import argparse
import hashlib
import importlib
import json
import runpy
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent


def main():
    project = json.loads((ROOT/"project.json").read_text(encoding="utf-8"))
    runpy.run_path(str(ROOT/"run.py"), run_name="_standalone_bootstrap")
    data = importlib.import_module(project["method"]+".runtime.data")
    names = list(data.ALL_DATASETS)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--datasets", nargs="+", choices=names, default=names)
    parser.add_argument("--data-root", type=Path, default=data.DEFAULT_ROOT)
    parser.add_argument("--rates", nargs="+", type=float, default=[.2])
    parser.add_argument("--seeds", nargs="+", type=int, default=[0])
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--output", type=Path, default=ROOT/"runs")
    parser.add_argument("--config", type=Path)
    args = parser.parse_args()
    if any(not 0 < rate < 1 for rate in args.rates):
        parser.error("All rates must be in (0,1)")
    data_root = args.data_root.expanduser().resolve()
    evaluation = importlib.import_module(project["method"]+".runtime.evaluation")
    signature = hashlib.sha256()
    for path in sorted(ROOT.glob("*.py"))+sorted((ROOT/"runtime").glob("*.py"))+sorted((ROOT/"vendor").glob("*.py")):
        signature.update(path.read_bytes())
    signature.update((ROOT/"config.json").read_bytes())
    if args.config:
        signature.update(args.config.read_bytes())
    source_hash = signature.hexdigest()
    for dataset in args.datasets:
        for rate in args.rates:
            for seed in args.seeds:
                directory = args.output/dataset/f"rate_{rate:g}"/f"seed_{seed}"
                directory.mkdir(parents=True, exist_ok=True)
                extension = ".pt" if project["method"] in ("pga_dps","physense","dspo") else ".json"
                checkpoint = directory/("checkpoint"+extension)
                fit = [sys.executable, "-B", str(ROOT/"run.py"), "fit", "--dataset", dataset,
                    "--rate", str(rate), "--seed", str(seed), "--device", args.device,
                    "--checkpoint", str(checkpoint), "--data-root", str(data_root)]
                if args.config:
                    fit += ["--config", str(args.config.resolve())]
                start = time.perf_counter()
                with (directory/"training.log").open("w", encoding="utf-8") as log:
                    subprocess.run(fit, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
                training_seconds = time.perf_counter()-start
                # A fresh process reloads the checkpoint for each record.
                benchmark = data.Benchmark(dataset, "test", data_root)
                records = []
                for index in range(len(benchmark.source)):
                    output = directory/"predictions"/f"{index:06d}.npz"
                    select = [sys.executable, "-B", str(ROOT/"run.py"), "select", "--dataset", dataset,
                        "--checkpoint", str(checkpoint), "--device", args.device, "--index", str(index),
                        "--seed", str(seed), "--output", str(output), "--data-root", str(data_root)]
                    with (directory/"selection.log").open("a", encoding="utf-8") as log:
                        subprocess.run(select, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
                    records.append(evaluation.evaluate_record(benchmark, index, output))
                evaluation.write_report(directory/"metrics.json", records,
                    dict(method=project["method"], implementation="reference_core_direct_observation",
                        dataset=dataset, rate=rate, seed=seed, source_sha256=source_hash,
                        data_root=str(data_root), data_storage="shared_external",
                        upstream_commit=project["upstream_commit"], training_seconds=training_seconds,
                        total_seconds=time.perf_counter()-start, checkpoint_reloaded=True))
                print(dataset, rate, seed, evaluation.summarize(records), flush=True)


if __name__ == "__main__":
    main()
