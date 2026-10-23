# JAR 动作价值诊断：服务器运行说明

这轮回答两个问题：好动作是否被候选筛选排除；进入候选后，搜索是否依据错误的收益预测选错动作。它复用原来的 JAR 和 ASTS 检查点，不训练模型，也不将诊断结果当作改进后的测试成绩。

## 数据与比较范围

- 默认七个数据集，每个最多 8 个开发样本。先排除 JAR 和 ASTS 的实际或配置中声明的训练样本，再按样本 ID 的固定哈希顺序选取，不读取误差或真值来筛样本。
- Room、Movement、Metro、Tetouan、HAR 使用原冻结协议中的 `val`。Occupancy、Seoul 使用原冻结的 `train_nested`，运行前必须重新验证 `partition_training` 划分，且样本不能出现在任一检查点的训练记录中。
- 原 ASTS 声明训练记录与 Occupancy 的嵌套开发集重叠 5 条，与 Seoul 重叠 3 条，均排除。默认最终是 **53 个源样本 × 3 个选择种子 = 159 个任务**，其中 Seoul 只有 5 个安全样本。
- 选择种子为 `0 1 2`；每个数据集始终使用同一份训练种子 0 的模型。这不是三个独立训练种子。
- 原有 `results/acquisition-diagnostics-20261023` 测试结果保持独立。不要把开发诊断与原测试面板混合汇总。

每个任务在已付费比例 `0 / 0.1 / 0.2 / 0.3` 附近生成随机、ASTS、完整 JAR 三种来源的状态。由于购买单位及批次不可拆分，不同状态来源的实际比例可能不同；跨来源比较不能仅凭目标比例认定成本相同。同一状态内的候选比较使用相同成本，分析同时保留实际成本和目标比例。ASTS 使用原来为 40% 预算拟合的固定排序，不为每个状态重新训练。

批次取整后若没有剩余可执行动作，状态记为 `terminal_no_action`，不能冒充完成了一次动作价值评价。多个目标比例落在同一已购状态时，输出以 `duplicate_of_fraction` 标记重复状态，汇总时不要重复计数。

在相同已购状态上，用原模型构造候选、预测收益，再由独立评价步骤揭示该动作实际返回的数据并重建。未购真值只能进入购买模拟与评价，不得用于候选生成、预测评分或选择后续动作。反事实分支分别记账，不能把不同分支购买的数据汇入同一个状态。

诊断保存单单位效果预测与真实效果、候选批次的一步收益、与搜索深度及成本对应的后续收益。扩展候选池包含原搜索候选、ASTS 排序批次、方差批次和 4 个随机批次，最多评价 32 个单单位。它只给出已探查动作中的参照，不是全局最优解。延续评价逐步减少剩余搜索深度，与根节点声明的有限时域对应；它不等于在线每轮重新启动完整深度的整条采集轨迹。

为使扩展动作池中的比较可重复，重放对每个动作使用独立的确定性随机数；因此这是一项受控诊断，不是生产策略共享随机数流的逐位重演。状态轨迹保留原 JAR 的候选一致性检查；同一状态的动作评分使用模型原始样本，并记录该区别，避免筛选拒绝掩盖评分问题。

## CUDA 冒烟检查

在仓库根目录、原实验 Python 环境中运行。原检查点及数据仍在旧路径时，不需要 `--path-map`；若路径迁移，给每个 `build` 命令添加 `--path-map /旧前缀=/新前缀` 和必要的 `--data-root /新数据根目录`。哈希必须与冻结结果一致。

先运行 `git status --short`。工作区干净且本地尚无该分支时：

```bash
git fetch origin
git switch --track origin/fix/jar-acquisition-diagnostics-v2
git rev-parse HEAD
```

本地已有该分支时用 `git switch fix/jar-acquisition-diagnostics-v2`，再 `git pull --ff-only`。如果服务器工作区有未提交实验或其他改动，创建独立 checkout/worktree 检出该远端分支，并映射现有数据和检查点路径；不要用 reset/clean 覆盖服务器工作。以下目录均相对于本次代码 checkout。

```bash
python server/action_value_diagnostics.py build \
  --results results \
  --manifest artifacts/jar-action-value-v1/smoke.json \
  --datasets movement_rss --limit-per-dataset 1 --seeds 0 \
  --state-fractions 0 0.1

python server/action_value_diagnostics.py check \
  --manifest artifacts/jar-action-value-v1/smoke.json \
  --device cuda \
  --report artifacts/jar-action-value-v1/smoke-preflight.json

python -m collectbench.action_value_diagnostics \
  --manifest artifacts/jar-action-value-v1/smoke.json \
  --output artifacts/jar-action-value-v1/smoke \
  --device cuda --resume
```

预检会核验检查点、训练记录、数据内容、归一化和实际开发划分。CUDA 不可用时会明确失败；不要静默回退 CPU。JAR 推理使用 GPU；ASTS 这里只加载已经训练好的 JSON 排序，**不调用 INLA，不需要 R**。CPU 仍承担数据读取、记账和部分搜索逻辑，GPU 利用率不代表运行是否正确。

## 完整开发诊断

先检查冒烟任务的错误及输出完整性，再运行默认面板：

```bash
python server/action_value_diagnostics.py build \
  --results results \
  --manifest artifacts/jar-action-value-v1/full.json

python server/action_value_diagnostics.py check \
  --manifest artifacts/jar-action-value-v1/full.json \
  --device cuda \
  --report artifacts/jar-action-value-v1/full-preflight.json

python -m collectbench.action_value_diagnostics \
  --manifest artifacts/jar-action-value-v1/full.json \
  --output artifacts/jar-action-value-v1/full \
  --device cuda --resume
```

修改样本、阈值、状态比例或搜索配置时，使用新的 manifest 和输出目录。相同配置的中断任务才使用 `--resume`。单张 GPU 先串行运行；不要直接启动多个完整进程争用显存。需要分片时，用 `--datasets` 为每片生成单独 manifest 和输出目录，再汇总完整面板，不按结果选择性删片。

## 可选：独立阈值敏感性条件

默认沿用原阈值，先定位算法问题。工具不会自动挑选能让 JAR 更好的阈值。若根据应用要求或明确的开发敏感性方案声明了归一化误差下限，可使用 `collectbench.threshold_revision` 生成新的冻结协议；原协议及结果不能覆盖。

```bash
python -m collectbench.threshold_revision \
  --protocol results/configuration/frozen_protocols.json \
  --protocol-key jar_room_occupancy \
  --declaration artifacts/declared-room-thresholds.json \
  --output artifacts/room-threshold-sensitivity.json

python server/action_value_diagnostics.py build \
  --results results --datasets room_occupancy \
  --threshold-protocol artifacts/room-threshold-sensitivity.json \
  --manifest artifacts/jar-action-value-room-sensitivity/full.json
```

声明文件格式见 `python -m collectbench.threshold_revision --help`，需要显式指定数据集、质量等级、组和正数下限，没有默认数值。生成器核验父协议、分组、损失定义、数据标识和修改记录，并将新阈值统一用于所有状态来源。随后用上面的 `check` 与运行命令，写入独立输出目录；不能只修改旧结果的 `rho` 分母。

## 运行后应汇报什么

运行器自动生成 `REPORT.md`、`records.csv` 和 `results.json`。逐状态目录包含购买账本、在评价前保存的动作计划、单步与后续预测数组和真实收益评价。`REPORT.md` 按源样本平均种子后汇总，并单列失败、终止和重复检查点；原始逐组风险校准向量保存在 `evaluation.json`。

1. 完成/失败任务数、失败阶段、源样本数、训练重叠排除记录和实际检查点哈希。
2. 各数据集的组风险校准：预测风险与真实误差是否同向，有无持续低估真实误差。
3. 单单位收益预测的符号与排序，比较真实收益时保留正负改善，不将退化截成 0。
4. 原候选在扩展动作池中的覆盖程度，以及搜索所选动作相对已评价最佳动作的损失。一步与匹配搜索深度的结果分别报告。
5. 按状态来源和实际付费比例分层汇总，先在同一源样本内平均选择种子，再汇总数据集；不能把反事实分支或重复种子当作独立数据样本。

若候选覆盖差，下一步针对批次边际收益和冗余建模；若覆盖尚可但搜索选错，针对风险校准与终端价值。只有完成这些诊断后才能选择改进方向。新方法仍需重新运行原交叉诊断，并在未参与设计的新测试对象或时间块上验证。

## 可直接交给服务器 chat 的提示词

> 请在 Data-Collection 的 `origin/fix/jar-acquisition-diagnostics-v2` 分支运行 `docs/JAR_ACTION_DIAGNOSTICS.md` 中的开发集动作价值诊断。先 fetch、检查工作区并记录 Git commit；若工作区有未提交改动，创建独立 checkout/worktree，保留已有实验和检查点，不要 reset/clean。不要自行修改算法、阈值或冻结配置。按文档先生成 Movement 的单任务 CUDA 冒烟 manifest，执行 preflight 和诊断，检查输出和失败记录，再运行默认七数据集面板。使用原训练种子 0 的 JAR/ASTS 检查点、选择种子 0/1/2；默认应为 159 个任务，Seoul 为 5 个源样本，其余各 8 个。必须验证 val/train_nested 的真实划分以及与两个模型训练记录不相交。若路径改变，仅做显式路径映射，不允许替换哈希不符的模型或数据。这里不运行 INLA，不需要配置 R；JAR 使用 `--device cuda`，中断后以同一 manifest 和输出目录 `--resume`。先只跑原阈值，暂不启动阈值敏感性条件。汇总中区分实际付费比例，保留 terminal_no_action，按 duplicate_of_fraction 去除重复状态。完成后保留 manifest、preflight、逐任务原始输出、失败日志、汇总及运行环境/耗时，把结果提交到单独的 GitHub 结果分支，并报告完成数、失败原因和风险校准、候选覆盖、动作收益排序、选择遗憾的分数据集结果。不要根据这些开发结果宣称测试集改善或修改论文。
