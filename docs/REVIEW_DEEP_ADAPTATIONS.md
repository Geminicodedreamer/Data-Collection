# GAIN and BRITS reconstruction controls

These are local reimplementations of core mechanisms, adapted to the same
paid-report interface as the classical controls. They are not original-author
code, tuned leaderboard reproductions, or evidence of SOTA until measured.

- GAIN: Yoon, Jordon, and van der Schaar, ICML 2018,
  https://proceedings.mlr.press/v80/yoon18a.html
- BRITS: Cao et al., NeurIPS 2018, https://arxiv.org/abs/1805.10572

GAIN uses a generator, a mask discriminator, partial mask hints, an adversarial
loss on unobserved entries, and observed-entry reconstruction MSE. Generator and
discriminator have two width-64 ReLU layers. Training-channel min/max transforms
normalized values to [0,1]; generator outputs are sigmoid. Values outside that
training range are clipped for inputs, with exact paid values restored on output.
Five-row lag windows supply temporal context. Training report masks are drawn
before window embedding, so a report's channels and repeated window appearances
have consistent visibility. Inference uses reproducible low-amplitude noise.

BRITS has separate forward/backward recurrent imputers. Each uses learned
hidden-state temporal decay, diagonal input decay, historical regression,
off-diagonal feature regression, a learned combination gate, and an LSTMCell.
Training sums observed-entry reconstruction MAE for the three estimates and a
0.1-weight forward/backward consistency term. The output averages the two
directions. The task is retrospective table reconstruction, so using paid values
on either side of a missing time is permitted. Sequence steps represent the
native row index; this implementation does not claim irregular-time handling.

Both models fit only the original JAR training-record population, with synthetic
40% report masks. No evaluation record is used to fit, validate, or stop training.
Grouped report payloads are always masked together. The experiment freezes
256 Adam updates, learning rate 0.001, gradient clipping 5, seed 0/1/2 in separate
runs. BRITS uses length-64 sequences and batch size 8. GAIN uses up to128 lag
windows from one sampled training record per update, hint rate0.9 and MSE weight100.
These fixed settings establish a reproducible initial comparison; they are not
claimed to optimize each baseline. Report convergence histories and any failure.

BRITS resets recurrent states at64-row inference boundaries. Short training
records are padded with missing positions; padded positions do not contribute to
observed reconstruction loss. GAIN inputs exclude unknown evaluation values.
All predictions pass the common bounds and exact-paid-value writeback function.
The weights, preprocessing arrays, training identities, loss history, settings,
prediction arrays and evidence hashes are saved. CPU is supported for tests;
the server queue uses CUDA without fallback.

Smoke uses four training updates to validate integration, with a separate output
registration. Its scores must never enter paper tables. Full results use256
updates; three external fit seeds are run in separate directories. The three JAR
continuation seeds are paired reference repeats, not additional deep training
replicates. Average selection/JAR repeats within each record first, then summarize
external-fit variation and source-cluster variation separately.

No Tucker result is claimed: imposing a higher-order tensor on the seven native
time-by-channel records requires a separate, justified axis definition. SoftImpute
is the registered low-rank family in this run.
