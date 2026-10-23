# JAR acquisition diagnostics

This stage answers two questions: whether the current gap comes from selection or reconstruction, and whether adapting subsequent purchases to actual observations helps. It reuses the published training checkpoints and frozen thresholds. It does not train new models or change the manuscript.

## Experiments

| Diagnostic | Selectors | Decoders | Controlled factors |
|---|---|---|---|
| Selection × reconstruction | Random, fitted ASTS ranking, full JAR | JAR, ASTS's fitted INLA | Identical paid payload for both decoders; identical collection cap across selectors |
| Online decisions | Full JAR, depth-one JAR, frozen-order JAR | Same JAR checkpoint | Same cap, batch size, group thresholds, candidates and model weights |

The frozen-order control computes the entire affordable batch sequence before subsequent real purchases, using the decoder's mean predictions as hypothetical returned values. It retains full JAR's lookahead and candidate screening. Actual responses enter its final reconstruction but cannot change the saved order. Myopic JAR changes lookahead depth to one; it still adapts to actual paid values.

The decoder crossover is an attribution diagnostic. The JAR effect head remains trained for the JAR decoder. JAR-selected positions decoded by INLA are not a retrained JAR+INLA algorithm. A future formal decoder replacement requires regenerated effect supervision and matched training.

ASTS's trained ranking and tile allocation are retained. The diagnostic converts the monetary cap to an affordable integer count with `floor(cap / unit_price)`; it does not round upward as the native rate-based selector can. This keeps every selector within the same actual collection budget, including short edge tiles.

There are eight unique outputs per task: six crossover combinations plus two additional online controls. Full-JAR/JAR belongs to both groups and is computed once. The default panel has the same 46 published records on seven datasets and three selection seeds (0, 1, 2): 138 paired tasks and 1,104 unique metric rows if all succeed. These are repetitions of decisions with the same seed-0 trained checkpoint, **not three training seeds or 138 independent source records**.

## Prerequisites and provenance

Use Python >=3.10, the existing NumPy/SciPy/PyTorch environment, and the existing R-INLA installation. Run commands from the repository root. The repository contains data/results but does not contain every fitted server checkpoint: original locations are read from `results/configuration/frozen_protocols.json`. Preserve the `.npz.json` JAR sidecar and ASTS `.collection.json` sidecar beside each checkpoint.

The main branch contained results without JAR source. This change restores JAR from result-source commit `9e1afebc60e2ee3c5deee31e5a1953d729cc834f`, then adds device support and the frozen-order control. Existing server and baseline fixes are retained. Diagnostics record the new source identity and the original checkpoints/protocols separately.

```bash
python -m pytest tests/collection -q
python server/acquisition_diagnostics.py build \
  --manifest artifacts/jar_diagnostics/manifest.json --seeds 0 1 2
python server/acquisition_diagnostics.py check \
  --manifest artifacts/jar_diagnostics/manifest.json --device cuda \
  --report artifacts/jar_diagnostics/preflight.json
```

The builder preserves original data/checkpoint paths by default. For relocated files, add `--data-root /actual/datasets` and/or repeat `--path-map /old/prefix=/new/prefix`. Remapping preserves expected hashes. Do not bypass hash checks or retrain a replacement silently. Missing artifacts must be located from the existing experiment directories first.

Preflight checks dataset contents, checkpoint hashes, CUDA and R-INLA. Set `PATH` and `R_LIBS_USER` to the existing R environment if needed. The INLA bridge now honors `R_LIBS_USER`. The builder also writes `manifest.suites/<dataset>.json` for development-only threshold audits.

## Smoke, then complete panel

Use separate smoke/formal output directories. The smoke panel is the first sample ID on each dataset, selected without consulting errors.

```bash
python server/acquisition_diagnostics.py build \
  --manifest artifacts/jar_diagnostics/smoke_manifest.json \
  --seeds 0 --limit-per-dataset 1
python -m collectbench.acquisition_diagnostics \
  --manifest artifacts/jar_diagnostics/smoke_manifest.json \
  --output artifacts/jar_diagnostics/smoke --device cuda --resume

python -m collectbench.acquisition_diagnostics \
  --manifest artifacts/jar_diagnostics/manifest.json \
  --output artifacts/jar_diagnostics/full --device cuda --resume
```

Apply the same path mappings to both builds. Use a terminal session manager such as `tmux` for the complete run. Do not launch the formal panel if smoke has failed records. Do not launch duplicate writers to the same output directory. To distribute across GPUs, build disjoint dataset manifests with `--datasets ...`, assign an idle device with `CUDA_VISIBLE_DEVICES`, and use a separate output directory for each manifest.

JAR's network and effect head run on CUDA, with its existing chunked effect evaluation. The NumPy prior and Python search remain on CPU. INLA remains on CPU. Tiny neural workloads may be faster on CPU; CUDA is supported, not a promised wall-time speedup. Keep the same device across all JAR controls in a run. A hardware switch requires a new output directory. Do not change search depth, candidate counts, precision or the objective to obtain speed.

Checkpoints are loaded once per dataset. Full-JAR acquisition/decoding is shared between both diagnostics. Identical INLA inputs across repeated seeds reuse a hash-checked cache. Cached outputs have `reused_from` and no fabricated decode time. These runs are not runtime benchmarks. INLA defaults to two CPU threads and a 600-second timeout per fit; set `--inla-threads`/`--inla-timeout` when building, before starting. Existing JAR per-selector execution limits remain in the frozen config. Failures are retained and make the process exit nonzero.

Completed paid masks and decoder outputs are reused under `--resume`; an interrupted, incomplete selection is retried in a new attempt directory. Resume requires unchanged manifest, code, checkpoint contents and device. Preserve failed attempts. Fixing code or changing resource settings means creating a new output directory, not rewriting old evidence.

## Threshold audit

First inspect all frozen protocols without changing them:

```bash
python -m collectbench.threshold_audit \
  --protocol results/configuration/frozen_protocols.json \
  --output artifacts/jar_diagnostics/threshold_audit.json
```

Then recompute development-only residuals for the affected room and metro datasets:

```bash
python -m collectbench.threshold_audit \
  --protocol results/configuration/frozen_protocols.json \
  --protocol-key jar_room_occupancy --recompute \
  --suite artifacts/jar_diagnostics/manifest.suites/room_occupancy.json \
  --output artifacts/jar_diagnostics/room_threshold_development.json
python -m collectbench.threshold_audit \
  --protocol results/configuration/frozen_protocols.json \
  --protocol-key jar_metro_traffic --recompute \
  --suite artifacts/jar_diagnostics/manifest.suites/metro_traffic.json \
  --output artifacts/jar_diagnostics/metro_threshold_development.json
```

The original `tuning_log.json` can also be passed with `--tuning-log`. Reports show floor hits, inverse-epsilon sensitivity, development residual distributions and whether the supplied development median explains the frozen epsilon. A floor hit is a review point, not proof of an invalid threshold. This diagnostic does not propose or install a new floor from test performance. Any future contract revision needs application justification or development-only selection, a new frozen protocol, and the same rule for every method.

## Outputs and interpretation

`full/results.json` contains task statuses, nested metrics and paired contrasts; `full/records.csv` is the flat table. Each task retains its configuration, source identity, checkpoint hashes, purchase units, original target positions, batches, payments, paid values, mask hashes and predictions. Missing/failed comparisons must remain visible in summaries.

Compare selectors under **each common decoder**; compare decoders under **each common mask**. Report fixed-denominator NMAE, remaining-entry NMAE, group losses/max group loss, rho and actual collection cost. Check floor-sensitive rho alongside raw group losses. For online controls also inspect saved purchase sequences to verify that orders change after observations. Error improvements, not runtime, determine acquisition value.

Aggregate repetitions within a source record first, and use the recorded `independent_unit` for dependence-aware uncertainty if estimating confidence intervals. Do not treat reused ASTS outputs as additional independent evidence, claim a three-seed retraining result, pool differently scaled datasets into one raw-error mean, or use offline truth to invent a deployable stopping rule.

## Paste into the server chat

```text
请在服务器上执行 Data-Collection 仓库的 JAR 诊断实验。先更新到包含 server/ACQUISITION_DIAGNOSTICS.md 的最新 main，并完整阅读该文档。保留服务器现有未提交修改、旧结果、数据和训练模型；如当前 checkout 很脏，用独立 checkout，不要 reset --hard。

本轮只跑两个问题：① Random/ASTS/JAR 购买位置 × JAR/INLA 重建的 3×2 交叉；②同一个 JAR checkpoint 的完整规划、单步规划、冻结购买顺序。不要重训全部基线，不要改论文，也不要调参追求测试集胜率。

先核对当前 Python/PyTorch CUDA、Rscript、R-INLA、数据及原有 checkpoint 位置。用 server/acquisition_diagnostics.py build 生成计划，默认复用 GitHub 已上传的 46 个任务和 selection seeds 0/1/2，保留原 40% 预算和阈值；需要改路径时用 --data-root / --path-map，不要修改期望哈希。模型和 sidecar 缺失时先定位原实验目录，不要静默换模型。生成 manifest.suites 后复算 room/metro 的训练/验证残差审计，不使用测试真值调阈值。

运行 tests/collection 和 preflight。选择空闲 GPU，设 CUDA_VISIBLE_DEVICES，在 runner 传 --device cuda；所有 JAR 对照用相同设备。INLA 保持 CPU，使用现有 R 库。先在独立 smoke 目录跑七个数据集各一个任务、seed 0，确认无失败、预算配对相等、交叉重建的 paid mask 完全一致、已购买值回写正确，再在 tmux 中启动正式 138 个配对任务。正常全部成功应有 1104 个唯一指标行，其中 full-JAR/JAR 同时属于两组实验。按照文档用 --resume，避免重复进程写同一目录；失败不能丢弃。若修复代码或修改配置，用新的输出目录并记录原因。

不要把这三次选择随机种子写成三次独立训练，不要把 decoder crossover 写成公平的最终新算法，不要因缓存而报告虚假的计算加速。运行后提供 results.json、records.csv、阈值审计、预检报告、日志、精确 commit 和配置路径，并给出按数据集/源任务配对的选点差异、重建差异、full-vs-myopic/full-vs-frozen 差异以及所有失败情况。先给证据，不夸大结论。
```
