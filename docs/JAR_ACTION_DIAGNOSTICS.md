# JAR 动作价值诊断：先确定算法改哪里

这轮先跑小规模开发诊断，目的是决定应优先改进**购买价值预测、候选批次生成，还是多步搜索评分**。现有固定预算实验中，JAR 选点经常不如随机；本轮要解释这一现象，不训练新模型、不重跑测试集，也不把诊断当成改进后的性能。

论文的最终目标仍然是：在稀疏移动群智感知中，根据已购数据选择下一批观测，以更低的采集费用达到所需重建精度。下面三个问题为算法设计提供证据；正式的费用—精度比较要在新方法确定后另行运行。

## 三个问题和对应证据

| 问题 | 这轮输出 | 如何指导下一步 |
|---|---|---|
| **H1：预测风险和购买收益是否对应真实重建改善？** | 逐组预测风险与实际误差；单单位预测收益与实际收益的符号、排序和误差 | 若预测与实际改善失配，优先改动作价值建模和风险校准 |
| **H2：损失来自候选筛选，还是候选内的评分？** | 原候选命中已探查最佳批次的比例；筛选遗憾、评分遗憾及总遗憾 | 若筛选损失大，改批次构造；若评分损失大，改搜索价值估计 |
| **H3：多步评分选择的第一批数据，是否优于单步评分选择？** | 同一状态、同一候选集上的两种根动作，在**相同真实延续时域和总购买成本**下的风险与 NMAE 差值 | 判断多步评分是否值得保留，以及是否需要修正预测误差的累积 |

H2 的参照是**已探查动作池中的最佳动作**，不是全局最优。`screening_regret + scoring_regret = total_regret` 在匹配时域的真实组风险上分解。扩展池包括原搜索候选、ASTS 排序批次、方差批次及随机批次。它能定位筛选损失，但不能单独证明损失来自批内冗余；后者需要额外干预实验。

H3 只改变根动作的评分方式，后续使用同一冻结策略、读取各分支实际购买的返回值，并逐步缩短剩余规划时域。`full_minus_myopic_horizon_rho` 和 `full_minus_myopic_horizon_nmae` 为负表示完整评分所选根动作更好。两种评分选中同一动作时也要保留该对照。**这不是整条完整策略与单步策略的在线收益比较**，不能据此声称在线适应已经带来费用节省。

H3 还核验实际执行步数 `comparison_horizon_steps`。接近 40% 预算上限时，例如已购约 30% 的状态，可能只剩一批可买；这类状态的 `multi_step_comparison_eligible` 为假，仍用于 H1/H2，但不作为多步与单步差异的证据。不能仅凭配置中的搜索深度认定实际进行了多步比较。

同时保留 `rho` 和 NMAE，避免把极小阈值引起的风险变化当成全面重建改善。先按原冻结阈值运行，不根据当前结果修改阈值。报告出现 H1/H2/H3 的提示，只说明需要继续验证哪个机制，不自动宣告某项研究假设成立。

## 本轮范围：冒烟检查后只跑 pilot

| Profile | 样本与种子 | 目标已购比例 | 诊断规模 |
|---|---|---|---|
| `smoke` | Movement，1 个开发样本，选择种子 0 | 0、0.2 | 1 个任务，最多 6 个状态检查点 |
| **`pilot`（默认）** | 7 个数据集，各 2 个开发样本，选择种子 0/1 | 0、0.2、0.3 | **28 个任务，最多 252 个状态检查点** |
| `expanded` | 7 个数据集，每个最多 8 个开发样本，选择种子 0/1/2 | 0、0.1、0.2、0.3 | 原冻结数据面板为 159 个任务；本轮不运行 |

每个状态比例均由随机、ASTS、完整 JAR 三种采集轨迹生成。Pilot 每个状态最多探查 16 个单单位，另加入 4 个随机批次。不要自行增加种子、样本、搜索深度或候选数量。此次授权只包括 `smoke` 和 `pilot`，跑完即停止，先分析再决定是否扩大。

样本按元数据和样本 ID 的固定哈希顺序选取，**不根据误差、模型胜负或真值挑样本**。先排除 JAR 和 ASTS 实际或声明训练记录中的样本，再选择开发面板：

- Room、Movement、Metro、Tetouan、HAR 使用冻结协议的 `val`。
- Occupancy、Seoul 使用冻结的 `train_nested`；预检重新执行 `partition_training` 验证真实开发划分，并排除两个模型的训练记录。
- 每个数据集仍使用原训练种子 0 的冻结模型。两个选择种子不是两个独立训练种子；同一物理对象的多个窗口也不一定相互独立。

购买单位和批次不可拆分，实际已购比例可能不同于目标比例。跨状态来源不能仅凭目标比例认定成本相同；反事实动作的直接比较必须在同一已购状态内匹配成本。无可执行动作的状态记为 `terminal_no_action`；重复已购状态通过 `duplicate_of_fraction` 标记，汇总时去重。失败、终止和重复都要报告，不能补换成更容易成功的样本。

未购真值只能进入购买模拟和独立评价，不能用于候选生成、预测评分或后续决策。各反事实分支分别记账，不合并它们购买的数据。动作计划先于真实收益评价保存。每个动作使用确定性的独立随机数，因此这是可重复的受控诊断，不是生产策略共享随机数流的逐位重演。状态轨迹保留原候选一致性检查；同一状态的动作评分使用模型原始样本，并记录这一差异。

## 1. 检出代码并记录环境

使用原实验 Python 环境。先在服务器仓库查看状态：

```bash
git status --short
git fetch origin refs/heads/fix/jar-acquisition-diagnostics-v2:refs/remotes/origin/fix/jar-acquisition-diagnostics-v2
```

最稳妥的方式是从刚 fetch 的远端提交建立独立 worktree，保留原实验目录和所有未提交改动：

```bash
git worktree add --detach ../Data-Collection-jar-pilot-v2 origin/fix/jar-acquisition-diagnostics-v2
cd ../Data-Collection-jar-pilot-v2
mkdir -p artifacts/jar-action-pilot-v2/provenance
git rev-parse HEAD > artifacts/jar-action-pilot-v2/provenance/code_commit.txt
git status --porcelain > artifacts/jar-action-pilot-v2/provenance/worktree_status.txt
python --version > artifacts/jar-action-pilot-v2/provenance/python.txt 2>&1
python -m pip freeze > artifacts/jar-action-pilot-v2/provenance/packages.txt
nvidia-smi > artifacts/jar-action-pilot-v2/provenance/nvidia-smi.txt
```

若上述 worktree 路径已存在，不覆盖它；核验后复用同一提交，或使用新的目录。不要用 `reset --hard`、`clean` 或强制切分支丢弃服务器工作。运行过程中不更新代码。

原数据和检查点仍在冻结记录中的路径时无需映射。路径迁移时，在**每个 build 命令**后添加 `--path-map /旧前缀=/新前缀`，必要时添加 `--data-root /新数据根目录`。只改变路径，数据、归一化和模型哈希必须匹配。`--results results` 指代码仓库内保存冻结协议和训练记录的结果目录。

## 2. CUDA 冒烟检查

下列为 Bash 命令。启用 `pipefail`，避免 `tee` 掩盖错误退出状态；每条命令完成后检查结果再继续。

```bash
set -o pipefail
python server/action_value_diagnostics.py build \
  --profile smoke --results results \
  --manifest artifacts/jar-action-pilot-v2/smoke.json \
  2>&1 | tee artifacts/jar-action-pilot-v2/smoke-build.log

python server/action_value_diagnostics.py check \
  --manifest artifacts/jar-action-pilot-v2/smoke.json \
  --device cuda \
  --report artifacts/jar-action-pilot-v2/smoke-preflight.json \
  2>&1 | tee artifacts/jar-action-pilot-v2/smoke-preflight.log

python -m collectbench.action_value_diagnostics \
  --manifest artifacts/jar-action-pilot-v2/smoke.json \
  --output artifacts/jar-action-pilot-v2/smoke \
  --device cuda --resume \
  2>&1 | tee artifacts/jar-action-pilot-v2/smoke-run.log
```

预检必须确认 CUDA、冻结检查点、数据内容、归一化、实际开发划分和训练记录不相交。CUDA 不可用时停止，不静默改用 CPU。JAR 推理使用 GPU；ASTS 只加载现有排序，**不调用 INLA，不需要 R**。部分搜索和数据处理仍在 CPU，不能只凭 GPU 利用率判断运行是否正常。

检查 `smoke/REPORT.md`、`smoke/summary.json` 和失败日志。数据/模型哈希不匹配、泄漏、CUDA 或程序基础设施错误应先解决并记录，不能跳过预检。冻结模型的候选一致性失败须保留原始记录，不放宽容差。基础设施运行正常但模型仍拒绝部分状态时，应如实保留并在 pilot 中继续使用同一配置。

## 3. 运行 28 个 pilot 任务，然后停止

```bash
python server/action_value_diagnostics.py build \
  --profile pilot --results results \
  --manifest artifacts/jar-action-pilot-v2/pilot.json \
  2>&1 | tee artifacts/jar-action-pilot-v2/pilot-build.log

python server/action_value_diagnostics.py check \
  --manifest artifacts/jar-action-pilot-v2/pilot.json \
  --device cuda \
  --report artifacts/jar-action-pilot-v2/pilot-preflight.json \
  2>&1 | tee artifacts/jar-action-pilot-v2/pilot-preflight.log

python -m collectbench.action_value_diagnostics \
  --manifest artifacts/jar-action-pilot-v2/pilot.json \
  --output artifacts/jar-action-pilot-v2/pilot \
  --device cuda --resume \
  2>&1 | tee artifacts/jar-action-pilot-v2/pilot-run.log
```

生成后核对 manifest：7 个数据集各 2 个开发样本、选择种子 0/1，共 28 个任务。若不符，应保留构建错误并说明，不能悄悄更换样本或扩大范围。

单张 GPU 先串行运行，不启动多个完整进程争用显存。仅在**代码、环境、manifest 和输出目录都相同**时使用 `--resume`。任一身份改变，写入新目录并解释原因。基础设施修复可在记录差异后执行；涉及算法、阈值、模型或协议的改动不在本轮范围内。

运行器自动输出 `REPORT.md`、`summary.json`、`records.csv`、`results.json`。若仅需重新生成报告，可运行下列命令；它不重新推理，也不修改原始动作证据：

```bash
python -m collectbench.action_value_report \
  --results artifacts/jar-action-pilot-v2/pilot/results.json \
  --manifest artifacts/jar-action-pilot-v2/pilot/manifest.json \
  --output artifacts/jar-action-pilot-v2/pilot
```

## 4. 保存证据并上传独立结果分支

本轮到此停止。**不运行 expanded，不重训、不更改阈值、不重跑测试集、不修改论文。** 旧测试结果和旧诊断目录保留原样。

创建独立结果分支，例如 `results/jar-action-pilot-v2-20261023`；同名已存在时使用新的唯一后缀。只提交本轮结果，不把服务器的其他未提交文件带入。推荐提交到 `results/jar-action-pilot-v2-20261023/`，包含：

- 冒烟和 pilot 的 `REPORT.md`、`summary.json`、`records.csv`、`results.json`。
- 两份构建 manifest、运行器保存的 `manifest.json` 和 `manifest_identity.json`、预检 JSON 和完整命令日志。
- 代码提交、环境、开始/结束时间、耗时和任何基础设施修复说明。
- 完整逐任务证据：已购状态/购买账本、`plan.json`、`evaluation.json`、`predictions.npz`、失败和终止记录。
- README：写清代码提交、运行命令、完成/失败/终止/重复数量、原始证据解包方式，以及 H1/H2/H3 的主要观察。

逐任务原始证据可打包压缩；若归档过大，拆成每块**小于 80 MiB**的有序分片，例如 `raw_evidence.tar.gz.part00`，保留所有分片并说明拼接顺序。为上传文件生成 SHA-256 校验清单，验证全部分片的哈希以及拼接后的原始归档哈希。不能为减小上传体积而删除失败任务、购买账本或预测数组。推送独立结果分支，不合并到代码分支或 main。

## 5. 结果如何解读

先核对完整性，再按数据集、状态来源、实际已购比例报告 H1/H2/H3。先在同一源样本内平均选择种子，再汇总数据集；保留 `independent_unit`，不能把多个窗口、反事实分支和重复种子当作独立样本。

Pilot 每个数据集只有两个源样本，用于找出值得进一步验证的机制，不支撑普遍优势或统计显著性的结论。报告应明确哪些问题仍无结论，尤其是失败是否集中在某种状态、效果是否由一个样本或极小阈值组主导。

最后提出一个可执行的算法决策：优先改价值估计、优先改候选批次，或先简化多步规划；附上支持和反例。诊断不能证明任意新结构会有效。新算法还需组件消融、预算曲线、同质量采集费用，以及未参与设计的新测试对象或时间块。

可直接粘贴给服务器 chat 的完整提示词见 [JAR_PILOT_SERVER_PROMPT.md](JAR_PILOT_SERVER_PROMPT.md)。
