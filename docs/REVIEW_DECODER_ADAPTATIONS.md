# Same-mask reconstruction controls

## Question and experimental unit

Does JAR reconstruct the **same purchased observations** more accurately than
established imputation families? This suite replays the final 40% masks from
`pilot-random_control-s0`, `s1`, and `s2` of the restored synergy study. Its
primary selector is the original fixed layout (`asts_jar` in immutable code
and results). Random is the secondary selection factor. No selection is rerun,
and no additional observation is bought by a reconstructor.

The JAR prediction already archived with each mask is the paired reference.
The three adaptation seeds are repeats of one pretrained checkpoint, not three
independently initialized models. Source records, not seed rows, are the
independent units. This remains a development-panel comparison; it does not
replace the independent test evaluation required for final claims.

## Implementations and names

These are local, explicit task adaptations. **None is presented as original
author code or as a complete reproduction of a paper's experimental protocol.**

| CLI name | Paper/report label | Implementation |
|---|---|---|
| `mean` | Training channel mean | Per-channel mean of retained original JAR training rows. |
| `knn` | Lagged KNN (uniform) | scikit-learn `KNNImputer`, `n_neighbors=5`, uniform weights, nan-Euclidean distances. |
| `weighted_knn` | Lagged KNN (distance) | Same donor matrix and distance, inverse-distance weights. |
| `mice` | Lagged posterior chained regression (MICE-style) | BayesianRidge IterativeImputer with posterior sampling; average five completed imputations. Fixed post-fit RNG state is reset per case. Not the R mice implementation. |
| `iterative_imputer` | Lagged IterativeImputer | scikit-learn BayesianRidge chained regression, 10 iterations, up to 16 nearest features, deterministic posterior mean. **Not stochastic multiple imputation; do not label it a complete MICE reproduction.** |
| `softimpute` | Lagged SoftImpute adaptation | Iterative singular-value soft thresholding on the training-donor and paid-query matrix, shrinkage 0.05 times the initial largest singular value, 100 iterations, relative tolerance 1e-5. NumPy CPU or PyTorch float64 CUDA SVD. |

The KNN family follows missing-value nearest-neighbor imputation (Troyanskaya
et al., *Bioinformatics*, 2001, DOI: 10.1093/bioinformatics/17.6.520).
The chained-regression family relates to van Buuren and Groothuis-Oudshoorn,
*JSS*, 2011, DOI: 10.18637/jss.v045.i03; the actual algorithm is the documented
scikit-learn `IterativeImputer` estimator, **not** R `mice`.
SoftImpute follows Mazumder, Hastie, and Tibshirani, *JMLR* 11 (2010),
"Spectral Regularization Algorithms for Learning Large Incomplete Matrices."

GAIN and BRITS core-objective adaptations are implemented separately in
`review_deep_decoders.py`; see `REVIEW_DEEP_ADAPTATIONS.md`. The main queue runs
them after a distinct smoke gate. The classical CLI default remains the five P0
methods; deterministic IterativeImputer is an optional additional control.

## Temporal mapping and missing information

Each native table is time-by-channel (grouped reports retain all returned
channels). KNN, IterativeImputer, and SoftImpute use a fixed radius-two temporal
window: `[x[t-2], x[t-1], x[t], x[t+1], x[t+2]]`. Windows are constructed
**inside each source record**, padded with NaN at its edges; they never wrap or
cross train/evaluation boundaries. The center prediction is delivered. This
gives single-channel datasets a usable temporal context instead of forcing
KNN or chained regression to degenerate into a channel mean.

At deployment, every feature in a lag window is either an already paid value
or NaN. Future positions within the purchased retrospective table are allowed
by the original reconstruction task; this is not a causal forecasting task.
Only the declared valid/acquirable targets are evaluated. Paid entries are
copied exactly back to every output. The decoder API cannot receive evaluator
truth or alter the purchase mask.

SoftImpute appends the masked query windows to historical donor windows and
solves the matrix-completion problem using known entries only. This is a
transductive numerical completion at inference, not neural retraining, and its
runtime includes that solve. KNN and IterativeImputer fit historical donor
matrices and only call `transform` on the masked target.

## Fitting and fixed hyperparameters

The fitting population is the union of `record_ids` and `neural_record_ids`
in the frozen JAR checkpoint, verified against the original manifest. All
records must belong to the physical training split and must be disjoint from
the **entire** registered development population. Prepared-data hashes and
training normalization identities must match the archived study. No test
record is read for fitting.

To bound donor memory and sklearn runtime, use at most 4,096 donor rows after
embedding. Selection is without replacement with seed 0, sorted back to source
order, and independently of values or evaluation performance. The selected
indices, training record hashes, normalized matrix, settings, and fit identity
are saved. All methods receive the same retained center-row schedule. Mean
uses the corresponding unembedded rows. Entirely absent training features
fall back to zero in training-normalized space.

Hyperparameters are fixed before evaluation, as listed above; the current
development panel is **never** used to select them. This is a reproducible
first comparison, not a claim that every baseline is optimally tuned. Any
follow-up search must use a separately registered training-only validation
split, retain its search results, and leave this development panel untouched.

## Running on the server

Install `scikit-learn>=1.5,<2` in addition to the existing NumPy, PyTorch and
collection requirements. Preserve the restored study; write into a new output
directory. Replace the example absolute paths below with the server paths.

```bash
python -m server.review_external_decoders \
  --study-root /srv/experiments/restored-synergy \
  --data-root /srv/experiments/restored-synergy/inputs/datasets \
  --output /srv/experiments/review-external-smoke \
  --device cuda:0 --profile smoke

python -m server.review_external_decoders \
  --study-root /srv/experiments/restored-synergy \
  --data-root /srv/experiments/restored-synergy/inputs/datasets \
  --output /srv/experiments/review-external-full \
  --device cuda:0 --profile full

python -m server.review_external_decoders \
  --study-root /srv/experiments/restored-synergy \
  --output /srv/experiments/review-external-full --verify-only
```

Run full only after smoke completes and verifies. For the current seven-dataset
panel, default smoke expects 70 rows and full expects 840. `--methods` can split
the job into independently named outputs. `--resume` requires identical code,
runtime, arguments, and registration; changed settings require a new output.
CUDA is used for SoftImpute; sklearn methods run on CPU, as the report records.
Use `OMP_NUM_THREADS` / `MKL_NUM_THREADS` / `OPENBLAS_NUM_THREADS` to bound CPU
threading before the process starts. GPU requests fail rather than silently
fall back if CUDA is unavailable.

## Evidence and interpretation

`registration.json` freezes settings, source identity, archived manifests and
runtime. Each fitted model gets its normalized training matrix and fit metadata.
Each case writes prediction, reference (for audit **after** inference), exact
mask, unit mapping, prices, groups, original payment ledger, hashes and metrics.
`records.csv`, `results.json`, `REPORT.md`, and `verification.json` retain every
expected case, including failures. `--verify-only` recomputes NMAE, rho, MSE,
cost and paid-entry preservation from saved artifacts.

Compare primary layout+decoder cells at identical masks. Then inspect the
Random factor using the same decoder to distinguish reconstruction advantage
from selection effects. Report NMAE and worst-group rho together. Differences
between methods must use matching completed cases; failed methods cannot gain
an advantage by dropping difficult records. Seed repetitions must be averaged
within source before confidence intervals or significance tests. Report a
negative result if JAR does not improve over the classical controls.
