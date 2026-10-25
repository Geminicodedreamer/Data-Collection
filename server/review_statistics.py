"""Run the reviewer-requested descriptive statistics without new training."""
from __future__ import annotations

import argparse
import json

from collectbench.review_statistics import analyze_study


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study-root", required=True, help="Restored study root, or exported analysis/ with sibling registration.json")
    parser.add_argument("--output", required=True)
    parser.add_argument("--bootstrap-draws", type=int, default=20000)
    parser.add_argument("--seed", type=int, default=20261025)
    args = parser.parse_args(argv)
    report = analyze_study(args.study_root, args.output, draws=args.bootstrap_draws, seed=args.seed)
    print(json.dumps({"complete": report["completeness"], "record_level": report["record_level"],
                      "source_cluster_sensitivity": report["source_cluster_sensitivity"],
                      "interpretation": report["interpretation"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
