# SGP numerical repair r5 (2026-10-21)

The repair concerns the actual registered seed-0 training cells only. It adds no experiments, smoke jobs or test-data feedback.

## Reproduced causes

1. The reference Attentive covariance amplitude was an unconstrained variable. On the original HAR 20% first field it became -0.34574362355366806, making the covariance invalid. r4 replaced only this parameter with a softplus-positive GPflow Parameter, retaining initial amplitude 1.0.
2. The actual r4 HAR 40% fit still failed on field 4, feature 0. All inputs and optimizer parameters were finite, but all softplus attention components for some points underflowed to zero. The reference direct L2 normalization divided zero by zero. The optimizer reported NaN and nonfinite gradients; amplitude raw value was -1185.1865627524587 and also rounded to zero. Captured state and arrays are in queue/diagnostics/sgp/r4-har-0.4/.

## r5 repair

The adapter computes the same normalized softplus attention via log-softplus followed by a common per-row rescaling and L2 normalization. For logits below log(float64 epsilon), log(softplus(x)) is represented as x to machine precision. Both branches have finite derivatives. There is no arbitrary attention epsilon, alternative kernel, clipping of learned weights, optimizer switch, extra jitter, iteration increase or hyperparameter search. The upstream files remain unchanged.

The new checkpoint format (3) additionally saves the exact unconstrained amplitude so a value rounded to zero never undergoes inverse-softplus(0) on reload. The existing one-ULP exclusive noise-boundary conversion also applies to online likelihood construction, using the same rule as prior fitting.

## Verification from actual failing field

At the exact captured failed parameters, stable attention norms were 0.9999999999999998 to 1.0; loss changed from NaN to 276.9497576526409 and all parameter gradients were finite. Restarting that same field from its captured pre-fit parameters with the original 200-step limit produced reported/actual loss -337.65858953627924, noise 0.0001562208839883731, amplitude 3.670217540173756. This is diagnosis of a real failure, not an added benchmark or evaluation.

Evidence: queue/diagnostics/sgp/r5-candidate/repaired_actual_field.json.

## Formal recovery and provenance

Active source: /home/ltfeng/Agent-Level-Parallelism-single-20261021-r5.
SGP output: /data4/ltfeng/collection-single-20261021-r1/artifacts/models/native/s0/sgp_aipp-r5.
All six registered SGP cells are retrained once with the repaired parameterization, original panels, seeds, budgets and step limits. Prior r2/r4 successes and failures are retained separately. A superseded in-flight r4 fit is recorded as an interruption for source repair, never an algorithm success. Other baseline fitting/inference sources are unchanged; running ASTS is not interrupted. Job 6 waits for existing jobs 4 and 5. The schedule remains 19 items and 2649 registered trajectories. A new actual numerical failure holds freeze rather than being retried unchanged. Completion is claimed only after all six new checkpoints and training histories are verified.


## Formal training verification completed

All six r5 registered fits completed successfully: HAR20/40 and BSDS20/40 each have 144 finite field/feature final losses; Beijing20/40 each have 48, total 672. All six checkpoint hashes, source hashes, stable-normalization records and raw amplitude serialization are verified. Original weights remain in sgp_aipp-r5 with source hash 881473e615f81b6d7cf12dfeb92072c053918e5a077320eb335bbbf747f7ac8a. r6 fixes later evaluation stopper dispatch only; no SGP or other baseline training code changes and no completed models are retrained. Formal evaluation continues separately; completed training does not imply every online acquisition or evaluation has succeeded.
