# JAR acquisition diagnosis: research plan

## Purpose and decision

The acquisition objective is to buy fewer observations for a required reconstruction quality in sparse mobile crowdsensing. The previous fixed-budget crossover found that JAR selection often lost to random selection under the same decoder. The immediate question is why its purchase decisions fail, before investing in new training or a larger experiment.

This run should locate the main loss in the decision pipeline: estimating purchase value, retaining useful batches, or ranking the retained batches. It evaluates the frozen algorithm. It does not claim that JAR is improved, that a new architecture is necessary, or that a publishable novelty has been established.

## Three registered questions

| Question | Paired evidence | Algorithm decision if the pattern persists |
|---|---|---|
| H1. Do predicted risk and purchase gains match realized reconstruction improvement? | Predicted versus actual group risk; signed bias and absolute error; predicted gain ranking and false optimism; effect-head sign agreement. Report each valid denominator. | Investigate decoder-specific realized-utility targets or value calibration. Distinguish a poor effect head from an inaccurate uncertainty-derived search value. |
| H2. Are useful batches screened out, or are retained batches mis-ranked? | Compare the best evaluated pool action, best shortlisted action, and chosen action under the same realized continuation. Decompose total regret into screening and scoring components. | If screening dominates, change batch construction or screening. If scoring dominates, change action value or conditional continuation estimates. |
| H3. Does full search pick a better root batch than one-step scoring? | Compare their root choices from the same paid state under the **same real shrinking-horizon continuation and total purchase cost**. Report rho and NMAE differences, choice differences, wins, ties and losses. | If full search repeatedly loses, investigate its value/model error or restrict planning until its predictions are reliable. Do not increase search depth merely because search exists. |

The H2 optimum is only the best action in a finite declared pool. It is not the globally best purchase combination. H2 does not establish that within-batch redundancy caused the loss; that explanation requires a separate intervention.

H3 is a local root-decision comparison. Both choices receive the same continuation protocol; this isolates root ranking. It is not a comparison of two independent policies deployed through the entire budget and cannot establish the overall value of online planning. H1 calibration and action-value errors are also diagnostic associations, not causal proofs.

Save the affordable comparison horizon for every paid state. States with only one remaining horizon step do not test multi-step search and are excluded from multi-step conclusions; their local measurements remain available separately. At a requested 30% paid state and a 40% total cap, this distinction is especially important.

## Staged scope

The manifest freezes the questions, actual panel, checkpoints, thresholds, budget, diagnostic settings and interpretation limits. A study hash is included in task configurations and provenance and is covered by the full manifest hash.

| Profile | Source panel | Selection seeds | Paid-state fractions | Other settings | Tasks |
|---|---|---|---|---|---:|
| `smoke` | One Movement source | 0 | 0%, 20% | Three state selectors; 4 random batches; up to 16 single-unit probes | 1 |
| `pilot` (default) | Two eligible sources from each of all seven datasets | 0, 1 | 0%, 20%, 30% | Three state selectors; 4 random batches; up to 16 single-unit probes | 28 |
| `expanded` (explicit later choice) | Up to eight eligible sources per dataset | 0, 1, 2 | 0%, 10%, 20%, 30% | Three state selectors; 4 random batches; up to 32 single-unit probes | 159 in the published source panel |

The state selectors are Random, ASTS and full JAR. They generate the paid states at which decisions are replayed. They are not additional decoder comparisons. State fractions are targets; batch rounding can change the achieved fraction, which is saved. The collection cap remains the original 40%. Search width, depth, outcome sampling, model weights, quality groups and thresholds remain the frozen settings in the published configuration.

The pilot has at most 252 requested state rows, not 252 independent observations. Empty initial states coincide across selectors; other states may also coincide. Reports deduplicate repeated checkpoints within each task and state selector, then average selection repetitions within a source before dataset summaries. State selectors remain separate strata: identical states across selectors are retained in those strata and must not be pooled as independent evidence. Two sources per dataset support triage, not a broad significance claim. Some sources share an independent object.

Eligible source IDs are deterministically ordered by the existing metadata hash, with no access to outcome quality. A source must be in the frozen development partition and absent from both JAR and ASTS checkpoint training records. These are development records, not final test records; some may previously have been used to freeze thresholds. All selection seeds use the same training-seed-0 checkpoint.

Explicit CLI overrides are labeled `custom`, even when their values happen to match a profile. A path remap or data-root relocation changes execution paths but not the intended research panel. The default command never expands to 159 tasks. If the named smoke or pilot panel cannot be populated safely, registration fails instead of quietly using a different panel.

## Execution and integrity

1. Build and check a `smoke` manifest. Use CUDA for JAR inference and the frozen model. No INLA execution or retraining is needed.
2. Run smoke and inspect integrity and failure artifacts. If smoke fails, retain the evidence and fix or report the execution problem before starting the pilot. Do not change a tolerance to force success.
3. Build and check the default `pilot` manifest in a separate output directory. Confirm 28 tasks, two source IDs per dataset and seeds 0 and 1.
4. Run the pilot with resumable evidence output. Preserve failed states and report their coverage. Resume only with matching manifest, code and runtime identities.
5. Upload the manifests, preflight reports, evidence and generated report to a distinct result branch. Stop for review. Do not automatically launch `expanded`, retrain, revise thresholds or run final test data.

The command sequence and copyable server prompt are in [JAR_ACTION_DIAGNOSTICS.md](JAR_ACTION_DIAGNOSTICS.md).

Treat test/training overlap, changed data or checkpoint identity, unequal costs in a claimed paired comparison, a plan changed after evaluator truth access, missing/changed evidence, and hidden failures as integrity failures. Missing actions, insufficient comparable pairs or constant predictions can make a question unanswerable. Keep that outcome as **insufficient evidence**, with its reason and denominator; do not convert missing measurements to zero.

There is no arbitrary percentage that automatically declares a hypothesis established, and no metric triggers an automatic model change. Inspect directions, magnitudes, source consistency, coverage and exceptions. Preserve contradictory datasets. The Room and Metro tiny-threshold groups should be visible in the analysis, but thresholds remain unchanged in this run.

## Expected review artifact

For each question, the report should state the available evidence, sources contributing it, directional counts and magnitude, missing or failed coverage, and the limit of the interpretation. The review should conclude one of:

- primarily value misalignment;
- primarily screening loss;
- primarily scoring loss;
- mixed failures requiring separate changes;
- insufficient evidence to choose a change.

These are review categories, not labels assigned to force a preferred story. Keep the existing implementation as the control. Change the smallest implicated mechanism and repeat the same development diagnosis before broadening experiments.

## How this leads to the paper

The intended evidence chain is: an existing purchase decision fails for a reproducible reason; a new mechanism addresses that reason; a controlled intervention improves acquisition; a final untouched evaluation shows the practical benefit. The pilot supplies only the first part and a basis for choosing the intervention.

For example, consistent poor value ranking with a good shortlist would motivate a reconstruction-utility estimator. Poor shortlist coverage would instead motivate jointly valued batch construction. Neither finding by itself proves that the corresponding proposed method is novel; compare related work after the mechanism is defined.

Formal evaluation must eventually measure reconstruction quality at equal acquisition expense, expense to reach equal quality, and ablations of the new mechanism. It must include untouched test objects/blocks and independent training seeds. Do not use computation time to excuse worse reconstruction or invent a time/error/cost weighted metric after seeing results. Add DR-Cell and other relevant baselines when the acquisition change is ready for comparison.
