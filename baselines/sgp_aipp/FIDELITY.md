# SGP-AIPP implementation correspondence

| Component | Official source | Active benchmark source |
|---|---|---|
| SGP optimization | upstream/sgptools/methods.py | baseline.py 调用 ContinuousSGP |
| variational bound | upstream/sgptools/core/augmented_sgpr.py | engine.py 加载原包 |
| streaming posterior | upstream/sgptools/core/osgpr.py | baseline.py 调用 init_osgpr / update |
| nonstationary kernels | upstream/sgptools/kernels | engine.py / make_kernel |
| AIPP reference loop | upstream/benchmarks/AIPP.py | native/benchmarks/AIPP.py |

## Restored core

直接加载完整作者 sgptools 包，调用 GPflow/TensorFlow 的 ContinuousSGP、AugmentedSGPR、IPPTransform、OSGPR_VFE 与原优化器；默认使用 Attentive 非平稳核，支持 NeuralSpectral/RBF，并逐次以真实采集数据更新流式后验和重新规划。

## Necessary changes for the current fourteen datasets

多通道分别维护标量流式 GP，规划使用输出协方差之和。独立记录分别作为场，不假造跨记录的时序连续性；训练字段顺序用于更新共享先验核。部署只采集实际离散候选点，采用 point sensing；物理连续路径上的插值采样保留在原生实验分支中。流式更新显式固定诱导点数，避免新观测批次太小时改变矩阵维数。路径预算按局部归一化坐标定义，并在离散投影后再次硬检查。

所有方法保留训练/验证/测试边界、真实预算、自然缺失及分组观察单位。
标准块是内存边界，跨块的物理相关性不在当前协议中；原地理坐标和机器人
动力学也不能从这些索引数组中恢复。完整原任务代码另有入口，不将两种任务混称。

## Provenance and results

固定版本和所有原始文件哈希见 upstream.lock.json；共享输入数据哈希见
dataset_manifest.json。vendor/ 或 native/ 中的必要兼容补丁与原始快照分开。
旧实现保存在 legacy_adapted.zip，旧服务器成绩不代表当前版本。
本次验证限于代码、语法、数据合同和隔离元信息入口；没有重新训练、推理，
也没有声称复现作者发表的数值结果。


## Single-seed r2: GPflow noise-boundary round trip

An actual Beijing 40% training run failed when reconstructing a Gaussian likelihood between independent training fields: a fitted scalar noise rounded to GPflow's exclusive positive lower bound, whose inverse transform is infinite. The adapter now advances only an exactly-equal boundary value by one float64 ULP before creating the next field model. Other values, kernels, objectives, steps, seeds, records and budgets are unchanged. Each field records raw/effective initial noise and whether this representational adjustment occurred. A nonfinite final training loss fails explicitly. Original r1 successes/failures are retained; r2 fits use a separate output catalog and retain their new source identity. There is no jitter/learning-rate search, fallback kernel, or repeated numerical retry.


## r4: covariance amplitude domain repair

The actual first HAR 20% registered training field (har_00225, feature 0, seed 333009286) has finite coordinates and targets. An instrumented replay caught L-BFGS evaluating the reference Attentive covariance at amplitude -0.34574362355366806, starting from 1.0. The unconstrained amplitude tf.Variable permits an invalid negative covariance and Cholesky NaNs. The adapter now subclasses the unchanged reference kernel and replaces that amplitude by a softplus-positive gpflow.Parameter initialized to the same 1.0. The covariance formula, attention network, lengthscale grid, noise rule, optimizer, iteration limits, seeds, train panels and budgets stay unchanged. Original upstream files and r1/r2/r3 outcomes remain intact. All six SGP cells are refit in a new catalog because the optimizer parameterization changed. Training history records amplitude before/after for every field. Nonfinite final losses still fail rather than being relabeled as successes.


## r5: underflow-free equivalent attention normalization

The actual HAR 40% r4 fit yielded zero attention norms and NaN despite finite inputs and parameters. The adapter evaluates normalized softplus in log space with common per-row rescaling; below log(machine epsilon), log(softplus(x)) equals x to float64 precision. The same failed parameters now have finite loss and gradients, and the same failing field completed its original 200 steps. No network, covariance formula, lengthscales, optimizer, steps, panels, seeds or budgets change. Checkpoints preserve the raw positive-amplitude parameter (format 3), avoiding inverse-softplus(0). The existing noise-boundary round-trip rule also applies when creating online likelihoods. Full evidence and source separation are documented in server/SGP_NUMERICAL_REPAIR.md.
