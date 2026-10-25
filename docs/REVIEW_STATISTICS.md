# Reviewer statistical audit

Run this on the restored `asts-jar-synergy-20261024` study. It needs no GPU,
fitting, INLA, or new collection. It reads small CSVs and the registration.

```bash
python -m server.review_statistics \
  --study-root /path/to/asts-jar-synergy-20261024 \
  --output /path/to/reviewer-statistics
```

For an exported subset, preserve `registration.json`, `analysis/records.csv`,
and `analysis/matched_state_source_rows.csv` under one directory and use it as
`--study-root`. Passing its `analysis/` directory also works. The source result
commit is `241cdbb1eb019e088c23f6a1ba1e3e7dbabeb8fa` on
`results/asts-jar-synergy-20261024`. Export via `git show COMMIT:path` without
checking out the results branch. Preserve that commit and the export SHA-256s
with the audit; the program records every consumed file's SHA-256 itself.

## Unit of analysis

The selected method is `asts_jar` with the `random_control` continuation.
The comparison holds that continued decoder fixed and compares `random`
selection at the same final spend, unit count and payload-entry count.

The full existing grid contains **14 records × 2 selection repeats × 8 selectors
× 7 decoder instances = 1,568 final trajectories**. The seven decoder instances
are one frozen parent, three random-mask continuations, and three mixture-mask
continuations **per dataset**. Seven is not the number of evaluation checkpoints.

The audit rejects duplicate, missing, unregistered, nonfinite or mismatched-cost
cells. It averages the three adaptation seeds and two selection repeats within
each record first. This leaves 14 paired differences, not 84 independent samples.
The source metadata identifies only **10 dataset/source-unit clusters**: the two
Room, Occupancy, Movement and Tetouan records each share a source unit. A second
signed-rank summary averages records inside these clusters.

## Statistics and interpretation

- Signed difference: treatment NMAE minus control NMAE; negative is better.
- Exact two-sided signed-rank test uses all conditional sign assignments, average
  ranks for absolute ties, and omits zero differences. Rank-biserial correlation
  is oriented so positive favors JAR.
- Paired record bootstrap and natural-unit bootstrap are descriptive sensitivity
  summaries. Record bootstrap alone ignores source dependence.
- Dataset-macro intervals resample datasets, then source units, then records.
  A separate fixed-dataset interval resamples source units and records only.
  Seeds are already averaged. With only one or two clusters per dataset, these
  empirical intervals do not establish population coverage.
- Normalized scores use each dataset's **original frozen Random mean** as the
  common denominator, matching the original published ranking. They differ from
  averaging relative gains against Random under the continued decoder.
- Seed tables contain three continuation replicates and sample SD (`ddof=1`).
  These share the original pretrained checkpoint and do not quantify independent
  end-to-end training variance.

This method was selected using the same development panel from 24 combinations.
The resulting p-values and intervals are **post-selection descriptive statistics**,
not a fresh significance test. Independent test data and independently trained
parents must be registered and evaluated separately before making such a claim.

## Matched-state replay

The optional source-summary CSV is checked for complete record/state/seed pairs,
and its direct-removal plus remaining-reconstruction decomposition is recomputed.
The exported rows average four random probes locally and two selection repeats;
neither is treated as an independent record. The CSV contains treatment root
cost but not comparator root cost/count or exact state/mask hashes. Therefore the
audit explicitly cannot certify equal spending or identical paid states for
replay from that summary alone. Use restored raw replay evidence for those checks.

Outputs: `summary.json`, `REPORT.md`, `record_pairs.csv`, `dataset_pairs.csv`,
`adaptation_seeds.csv`, `dataset_adaptation_seeds.csv`, and
`dataset_seed_summary.csv`. The latter gives dataset-level mean and sample SD
over three adaptation seeds, after averaging the two records and two selection
repeats within each seed. No result input is modified.
