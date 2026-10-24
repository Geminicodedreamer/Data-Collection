# Frozen-JAR complementary batch development control

This experiment follows the completed selection-value v3 CLI-fix pilot. It tests
one proposed mechanism: singleton effect sorting can put correlated reports in
one batch, leaving useful complementary reports outside the candidate shortlist.
It does not assume this explains Full-JAR's losses or that the intervention wins.

ASTS motivates examining batch reconstruction utility, but its implementation,
fitted ordering, training residuals, checkpoints and INLA reconstructor are not
used by this intervention. This is a JAR-native covariance heuristic, not a claim
of a new research contribution or a reproduction of ASTS.

## Single intervention

The original `batch_construction=ranked` remains the default. The optional
`conditional_covariance` constructor replaces only the sorted grouping of the
existing singleton scores into candidate batches. The explicit diagnostic arm is
`jar_full_complementary`; the original nine default v3 arms remain unchanged.

Let `s_u` be the original singleton effect improvement per cost. JAR already has
posterior latent covariance `C`, factors `f_i`, independent residual variance
`noise²`, and neural/prior marginal scale ratio `a_i = sigma_i / prior_std_i`.
For the locations `B` already included in a candidate batch, use

```
C_B = (C^-1 + sum_{i in payload(B)} f_i f_i^T / noise²)^-1
v_u(B) = sum_{i in payload(u)} a_i² (noise² + f_i^T C_B f_i)
r_u(B) = clip(v_u(B) / v_u(empty), 0, 1)
discounted_s_u(B) = s_u - abs(s_u) * (1 - r_u(B))
```

Each greedy addition maximizes `discounted_s`, then original `s`, then prefers the
lower unit ID. Positive singleton effects are multiplied by the remaining
variance fraction; redundant negative effects cannot become more attractive.
Zero total variance uses fraction one. Multi-entry reports condition on their
entire payload. Stable sequential rank-one updates avoid inverting a payload-size
matrix. Rank-zero priors reduce to the original sorting. No unknown report value
is used to construct a batch; the covariance and neural scales are reset for each
candidate, and neural marginal scales remain fixed within that candidate.

Candidate batches stay disjoint as in Full-JAR. Search width, the optional random
exploration candidate, planner depth, sampled outcomes, terminal risk objective,
effect head, decoder, quality thresholds and batch/cost limits remain frozen.
This changes which candidate batches the original planner scores. Conditional
variance is a redundancy proxy, not a prediction of actual decoder improvement.
There is no fitting, ASTS ranking transfer or additional parameter search.

## Fixed development comparison

Run only `random`, `jar_full`, and `jar_full_complementary` on the same metadata-
selected development records as the v3 pilot: seven datasets, two records each,
selection seeds 0/1, budgets 20%/40%, for 168 trajectories. These are selection
repeats of one frozen training model per dataset, not independent training runs.
The original val/train_nested splits, data/checkpoint hashes and floored
thresholds are preserved. Do not use test records or change failed samples.

Smoke uses the original Movement development record, selection seed 0, 40%
budget, and these three arms (three trajectories). It must also verify nonempty
matched-state replay and produce a nonempty matched-state report before pilot.
At pilot matched states from Random and original Full-JAR, compare the two JAR
selectors with four equal-count random batches. All plans are saved before any
real return is revealed to the offline evaluator. Average random batches within
state and selection seeds within record; candidate counts are not sample sizes.
Keep source-policy strata distinct when they produce different purchased masks.

Use the existing strict evidence verifier, retain failures and negative results,
and audit actual purchased units, payload entries, costs, checkpoints and initial
predictions across all three arms. Compare Random/Full control predictions and
masks against the earlier frozen v3 pilot to detect unintended behavior changes.
Full trajectories need equal cost and count; their final masks should differ if
the selector changes. Matched actions instead share exactly the same pre-action
mask, prediction and remaining budget.

Report paired NMAE, threshold ratio rho, raw maximum group loss, and gains split
into direct removal and change on still-unpurchased entries. Room/Metro rho may
be dominated by original threshold floors. Improvement is descriptive development
evidence; it cannot establish final test superiority or SOTA performance.

## Commands

Record the clean implementation commit and environment before running. Use a
fresh artifact directory, explicit CUDA visibility and `--device cuda:0` with no
CPU fallback. Only resume the same code, environment and manifest identity.
The server execution log must record expanded commands and exit statuses.

```bash
export CUDA_VISIBLE_DEVICES=1
ROOT=artifacts/jar-complementary-batches-20261024
python -m pytest -q tests/collection
python server/selection_value_diagnostics.py build --profile smoke --results results --arms random jar_full jar_full_complementary --manifest "$ROOT/smoke.json"
python server/selection_value_diagnostics.py check --manifest "$ROOT/smoke.json" --device cuda:0 --report "$ROOT/smoke-preflight.json"
python -m collectbench.selection_value_diagnostics --manifest "$ROOT/smoke.json" --output "$ROOT/smoke" --device cuda:0 --resume
python -m collectbench.selection_value_report --results "$ROOT/smoke/results.json" --manifest "$ROOT/smoke/manifest.json" --output "$ROOT/smoke/report"
# Continue only if trajectories and nonempty matched probes are verified.
python server/selection_value_diagnostics.py build --profile pilot --results results --arms random jar_full jar_full_complementary --manifest "$ROOT/pilot.json"
python server/selection_value_diagnostics.py check --manifest "$ROOT/pilot.json" --device cuda:0 --report "$ROOT/pilot-preflight.json"
python -m collectbench.selection_value_diagnostics --manifest "$ROOT/pilot.json" --output "$ROOT/pilot" --device cuda:0 --resume
python -m collectbench.selection_value_diagnostics --verify-only --output "$ROOT/pilot"
python -m collectbench.selection_value_report --results "$ROOT/pilot/results.json" --manifest "$ROOT/pilot/manifest.json" --output "$ROOT/pilot/report"
```

Use explicit `--data-root` / `--path-map OLD=NEW` if the original registered
paths are unavailable; hashes must still match. Preserve all old artifacts and
server edits. Archive new manifests, preflights, environment, timing, logs,
reports, trajectory predictions/ledgers and sealed matched-state plans. Validate
archive restoration and report recomputation before uploading an independent
results branch. Do not merge main, expand the panel, retrain or edit the paper.
