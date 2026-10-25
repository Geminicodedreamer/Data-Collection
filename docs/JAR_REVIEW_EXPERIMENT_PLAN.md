# Reviewer revision experiments

Use the frozen candidate: historical layout plus random-continuation JAR, on the
14-record development panel at40% budget. Code starts from remote d67de31;
evidence starts from results commit241cdbb. The current run tests explanations
and external reconstruction quality. It does not turn development selection into
an independent-test claim, change thresholds, or refit JAR/its historical layout.

| Question | Intervention | Controlled quantities | Evidence |
|---|---|---|---|
| Is reconstruction competitive on the acquired data? | Mean, lagged KNN/WKNN, posterior chained-regression MICE-style, SoftImpute; GAIN/BRITS adaptations | Exact archived final masks, complete payloads, training population, scales, budget; JAR/Random masks crossed with each decoder | Full/remaining NMAE, rho, paired JAR delta, predictions, cost and mask hashes, training/inference time |
| Does ranking contribute beyond regional allocation? | Uniform random positions within the same tile quotas | Frozen JAR, exact quota vector, report count, expense, batch size, native tile order | Final NMAE, initial selected-entry difficulty, cumulative direct and remaining terms |
| Is the next batch useful under a precisely matched state? | Historical layout batch versus16 uniform and16 tile-count-matched random batches | Identical starting paid state, exact report count, next count/cost, same decoder | Sealed plans, state hashes, full-table denominator decomposition, NMAE and group losses |
| How uncertain is the existing result? | Aggregate repeats, record and natural-source analyses | All1568 original trajectories and original score denominator | Exact signed rank, rank-biserial effect, clustered bootstrap, continuation seed SD |

The quota control changes within-tile residual ordering and geometric inhibition
together. It isolates the historical selection procedure from quotas, not residual
scores from spacing. Equal final masks determine the final reconstruction; the
cumulative direct/remaining allocation also depends on acquisition order. Initial
selected-entry error uses one common empty-state prediction and removes that
order dependence from the difficulty diagnostic.

Replay uses an empty state and exact floor(0.2*M)-report prefixes from Layout and
Random's sealed final orders, with unit prices unchanged. These are new controlled
states, not a relabeling of old approximate20% batch boundaries. Both intermediate
source orders have the same expense/count; each action uses exactly the same state
within its comparison. Compare action-specific remaining subsets using the fixed
full-table denominator. None of this establishes anytime-policy superiority.

## Queue and evidence

Run `python -m server.run_review_experiments --study-root RESTORED --output NEW_DIR
--device cuda:0` from the code checkout. Defaults execute statistical analysis,
tests, all smoke gates, and then full classical, selection and three deep-fit runs.
Use `--resume` only with unchanged code/runtime/arguments. `--stage smoke` uses a
separate output if used manually. `--skip-deep` explicitly records a P0/P1-only run.

Expected default full workloads: classical840 paired decoder rows (5 methods),
selection84 record/selection/adaptation jobs, deep336 rows per external fit seed
(two methods), three fit seeds. Smoke checks seven datasets at one record and one
seed; deep smoke scores are not empirical results. Each failure is retained;
incomplete methods cannot be ranked on a more favorable subset.

The server prompt gives exact restoration, checkout, logging and publication
instructions. CPU-only sklearn methods use bounded CPU threads. CUDA handles JAR,
SoftImpute SVD, GAIN and BRITS; no runtime speedup claim is inferred from this use.

## Manuscript insertion

Existing statistical results may be inserted now, with post-selection/source
dependence stated. Fill the pending external, same-quota and exact-count replay
paragraphs only from verified new outputs. Do not change the method after looking
at these errors and keep calling the comparison independent. A later confirmatory
study needs a frozen method and a separately registered held-out source panel.
