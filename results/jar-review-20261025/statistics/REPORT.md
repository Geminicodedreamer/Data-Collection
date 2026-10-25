# JAR reviewer statistical audit

Post-selection descriptive analysis of the development panel used to choose the method. P-values and percentile bootstrap intervals are not independent confirmatory evidence. Adaptation seeds continue one pretrained checkpoint; they are not independent original training runs.

## Repeated runs and source units

14 records x 2 selection repeats x 8 selectors x 7 decoder instances.
Natural source units: 10. Final matched spend, paid-unit count and payload-entry count are equal.

## Paired NMAE (treatment minus control)

| Aggregation | n | Wins | Mean delta | Median delta | Exact two-sided p | Rank-biserial improvement |
|---|---:|---:|---:|---:|---:|---:|
| Record (descriptive) | 14 | 12 | -0.00333301 | -0.00658530 | 0.02453613 | 0.676190 |
| Natural-unit means (sensitivity) | 10 | 8 | -0.00766698 | -0.00837920 | 0.10546875 | 0.600000 |

These p-values are descriptive diagnostics, not evidence of independent statistical significance.

## Bootstrap sensitivity

- dataset_macro_delta: -0.00333301; empirical 95% interval [-0.01798865, 0.02049291]; dataset/source-unit/record.
- dataset_macro_normalized_delta: -0.05989223; empirical 95% interval [-0.15326834, 0.05108842]; dataset/source-unit/record.
- fixed_dataset_normalized_delta: -0.05989223; empirical 95% interval [-0.11246414, -0.00729070]; fixed-dataset/source-unit/record.

Each dataset divided by its original frozen Random mean; same denominator for both arms. Equal dataset weighting.

## Adaptation seeds

{
  "n": 3,
  "interpretation": "Adaptation replicates only; original pretrained checkpoint shared.",
  "macro_treatment_score": {
    "mean": 0.9229820108039618,
    "sample_sd": 0.0029236670547951025
  },
  "macro_control_score": {
    "mean": 0.9828742430809281,
    "sample_sd": 0.004652572619353861
  },
  "macro_delta_nmae": {
    "mean": -0.0033330130878924114,
    "sample_sd": 0.0002014906038935659
  }
}

## Matched-state decomposition

{
  "status": "complete_exported_summary",
  "source_rows": 126,
  "record_state_means": 42,
  "max_decomposition_residual": 1.1102230246251565e-16,
  "strata": [
    {
      "state_origin": "common_initial",
      "requested_fraction": 0.0,
      "records": 14,
      "mean_delta_nmae": 0.13289131894264739,
      "wins": 2,
      "mean_delta_direct_removal": 0.0010864886781499163,
      "mean_delta_remaining_change": -0.13397780762079728
    },
    {
      "state_origin": "random",
      "requested_fraction": 0.2,
      "records": 14,
      "mean_delta_nmae": 0.01042948904062332,
      "wins": 3,
      "mean_delta_direct_removal": 0.0021386711530346943,
      "mean_delta_remaining_change": -0.012568160193658012
    },
    {
      "state_origin": "jar_full",
      "requested_fraction": 0.2,
      "records": 14,
      "mean_delta_nmae": 0.036300890032330294,
      "wins": 1,
      "mean_delta_direct_removal": -0.002386921762226134,
      "mean_delta_remaining_change": -0.033913968270104164
    }
  ],
  "interpretation": "Positive direct/remaining deltas mean greater improvement; their sum is minus final NMAE delta.",
  "equality_evidence": "Export contains treatment root_cost but no random root cost/count or state/mask hashes. Equal cost/count and identical paid state cannot be independently certified from this CSV; restore raw matched-state evidence to verify them. Four random probes are locally averaged."
}

## Limits

- Candidate selected on this same development panel across 24 combinations.
- Four datasets each contribute two records from one natural source unit.
- Only one pretrained parent per dataset; three continuations do not measure full training variability.
- Existing primary trajectories cover 40% budget only.
