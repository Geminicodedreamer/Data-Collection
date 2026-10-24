# ASTS selection with JAR reconstruction: controlled synergy study

This is a separately registered development experiment. Original ASTS is credited
as the source of its residual layout and inhibitory geometry. We test whether
JAR feedback, batch complementarity, and mask adaptation improve the combination;
we do not require any intervention to beat Random. Preserve all failures and
negative outcomes. No paper edits or test evaluation are part of this run.

## Frozen inputs and evaluation panel

Use `results/configuration/jar_configs.json` and `frozen_protocols.json`, the
original prepared data, the original training-seed-0 JAR, and the original
training-seed-0 rate-0.4 ASTS checkpoints. Verify checkpoint bytes, sidecars,
normalization, full data hashes, and actual/configured training IDs. Path maps
are explicit build/registration arguments. Never replace a failed sample.

Use two jointly held-out development records per dataset and selection seeds
0/1, val/train_nested only. The first build stopped before any trajectories:
Seoul Bike's `seoul_bike_0004704` was in the configured ASTS training population
(not its six actual fitting records). The user explicitly authorized a new
common panel excluding the union of actual/configured JAR and ASTS training IDs.
Use the same deterministic metadata ordering as v3 on that eligible population;
retain both original and new IDs in the manifest. The other six datasets keep
their original two records. Preserve the failed `aa44c95` build and use a new
artifact directory; do not modify identity files to resume it.
The budget is 40% because the frozen ASTS was fitted
at that rate. Unit costs, zero initial purchases, quality groups, thresholds,
fresh-conditioned-worlds sampling, and batch cap remain fixed. Floor the payable
budget: compare actual bought units, payload entries, and actual fees, not a
rounded nominal percentage. These are selection repeats of one pretrained model.

## Interventions registered before outcomes

| Selector | Intervention |
| --- | --- |
| random | Original v3 Random |
| jar_full | Original v3 Full-JAR |
| jar_full_complementary | Conditional covariance discount in Full-JAR batch construction |
| asts_jar | Original fitted ASTS layout, JAR decoder |
| asts_jar_planned | Original ASTS order proposes batches; original JAR scores/plans |
| asts_jar_feedback | ASTS-style layout fitted with frozen JAR training residuals |
| asts_jar_feedback_planned | New layout proposes batches; original JAR scores/plans |
| asts_jar_feedback_complementary | Same new layout proposals plus covariance discount; original JAR scores/plans |

Direct ASTS arms reproduce the native adapter's final mask and tile quotas.
For intermediate metrics, concatenate tile ranks in native tile scan order and
split at the common JAR batch cap. This intermediate wrapping is not an original
ASTS online strategy. In matched-state probes, direct ASTS completes the native
quotas from the given paid state; it does not pretend to replay its original root.
Planned arms retain JAR's depth, width, risk objective, sampled continuations and
exploration slot. The covariance discount is an explicit heuristic; it does not
claim that high residual or high conditional variance equals true batch benefit.

1. **Feedback layout:** use exactly the original ASTS's actual fitting record
   IDs. Retain its first `initial_sensors` locations, selected spacing/boundary,
   and residual prefix length. No parameter/restart search. At each prefix,
   reconstruct full native training records with the frozen JAR, respecting
   tile budget quotas. Accumulate missing absolute normalized error divided by
   record entry count, with equal record weights; choose the highest-scoring
   geometrically allowed local position (index tie-break). Truth is used only
   for offline training residuals. Save every prediction, paid mask, score,
   prefix, and parent identity. No new INLA calls or JAR updates in this step.
   This is an ASTS-style JAR-feedback control, not an exact refit of ASTS's
   original INLA residual objective or its hyperparameter search.
2. **Complementarity:** compare each complementary arm with its otherwise
   identical ranked-batch arm. Save full proposals and JAR batch evaluations;
   all decisions at a matched state are sealed before revealing hidden values.
3. **Mask adaptation:** collect full native training trajectories from Random,
   original ASTS, JAR-feedback layout, and original Full-JAR, on the original
   JAR prior/network fit population only. Freeze this bank. Continue the same
   pretrained JAR with either all random masks or a four-family mixture.
   Each pair shares record/prefix/count schedule, initialization, loss, learning
   rate, optimizer, and update count. Family zero in both uses the same fresh
   random mask; other mixture families use saved training prefixes. Never use
   development trajectories to train. Keep prior and impact-head weights frozen;
   update encoder/context/decoder. Their changed hidden representation can still
   change acquisition-head outputs, so fixed-layout comparisons isolate decoder
   adaptation most directly.

Each adaptation uses 256 updates, AdamW lr=1e-4, weight_decay=.01, clipping=5,
and original unknown-entry MAE plus 0.1 Gaussian score. Seeds 0/1/2 give matched
adaptation repeats of one checkpoint, not independent training from scratch.
Both conditions train on full native unit-cost, budget-.4 contexts. This differs
from original training subsampling and costs; the matched random continuation
is essential to distinguish mask diversity from this shared adaptation effect.
The layout and bank remain those generated with the original frozen JAR.

Evaluate all eight selectors with the frozen decoder and each of six adapted
decoders: 28 tasks × 8 arms × 7 decoder variants = **1568 pilot trajectories**.
Keep per-step NMAE, rho, raw group errors, all predictions and purchase ledgers.
Matched probes use empty and target-20%-paid states from Random/Full trajectories,
deduplicate identical states, and compare seven selectors with four local random
batches. Four random batches are a local reference, not four source samples.
Use direct error removal plus signed reconstruction change on unpurchased entries.

## Execution and gates

Run `tests/collection` first. Use one idle GPU through `CUDA_VISIBLE_DEVICES`,
explicit `--device cuda:0`, one process, no silent CPU fallback. Record Python,
Torch/CUDA, nvidia-smi, pip freeze, exact argv, exit codes, stdout/stderr and time.
Commit implementation before registration; do not change code during execution.

`python server/run_asts_jar_synergy.py --output artifacts/asts-jar-synergy-20261024`
executes the registered order under the current Python/environment:

1. Seven-dataset four-arm baseline smoke, 28 trajectories, preflight, nonempty
   verified matched-state probes, native ASTS masks and automatic reports.
2. `server/asts_jar_synergy.py register`; training-only `prepare` stages
   `layouts`, `bank`, `adapt`, saving all status/identity/evidence.
3. Eight-arm seven-dataset smoke for frozen, random-control seed 0 and mixture
   seed 0 (56 trajectories each), all preflight/verification/report gates.
4. Seven eight-arm pilot variants, each CUDA preflight, `--resume`, verify-only,
   and full automatic reports. A smoke failure stops long runs. Pilot failures
   retain evidence and report missing rows rather than changing algorithms.

Resume only in the same new directory with identical code, runtime and manifest.
The runner may be launched in tmux; all subprocesses run sequentially. Existing
data, weights, results and uncommitted files in other worktrees stay intact.

## Selection and interpretation

Select **one global selector/decoder-condition combination**, not per-dataset
winners: minimize macro dataset mean NMAE divided by the original frozen Random
NMAE; average both source records, both selection repeats, and (where applicable)
three adaptation repeats first. Break numerical ties by macro rho then name.
Report rho separately; threshold floors remain visible and unmodified.
Any incomplete combination is ineligible for selection; all its rows remain.

Report each dataset's baseline, feedback-layout, planning, complementarity and
matched adaptation contrasts. Include matched-state direct/propagated gains,
purchase-mask overlap and fixed-mask decoder contrasts. Compare original Random
and Full controls with historical v3 on matching records/seeds/budget by arrays.
Do not mix the different original Table 4 sampling protocol into this run.

Archive all raw evidence, model weights/sidecars, training masks/predictions,
manifests, environment, logs, automatic reports and audit scripts. Split archives
below 80 MiB, save part/combined SHA-256 and restoration instructions, then restore
independently and recompute verification and analysis before pushing a new code
and results branch. Development selection identifies a candidate for later
independently registered test confirmation; it cannot establish final superiority
over SOTA. Do not write a paper around a selectively reported winning dataset.
