# JAR：联合数据选择与重建算法

本分支提供可训练、可运行的第一版 JAR（Joint Acquisition and Reconstruction，暂定名称）。任务是：在购买成本约束下恢复一个部分未知的数据表，并控制全局及指定子集的重建误差。传感器只是可能的数据来源。购买对象可以是标量、一个时刻的多列数据或已有协议定义的完整数据单元。

主算法没有 QMIX、agent 网络或 mixer。它使用一个共享的观测表示，同时学习重建结果和购买行为对重建误差的影响，再做条件前瞻。低秩历史模型保留为先验，不作为新贡献。当前实现是研究原型；没有真实数据的优越性结果，也不声称这些组件单独构成文献首创。

## 1. 算法输入、输出和目标

输入只有已付费的值、观测掩码、原始位置、购买单元及价格、质量组、剩余预算和训练集拟合的模型。未购买值在 `ObservedState` 中必须为 NaN；模型检查观测掩码是否严格等于已购买单元的全部返回项。测试集完整真值只在 oracle 与离线评测中出现。

输出是一批待购买的原始单元，或冻结当前重建结果并请求原有核验器检查。所有批次都由同一 oracle 按原始价格计费。模型模拟出的观测不写入真实状态或账本。

设组 g 的固定目标集合为 G_g，阈值为 ε_g。使用原协议的固定分母：

`R_g = sum(loss_i, i in G_g) / |G_g|`，`rho = max_g R_g / ε_g`。

已购买位置准确回填，损失为零；不能把分母改为剩余未购项数。固定预算比较最终 NMAE、rho 和质量通过率；固定质量比较真实成功率、总采购成本及失败成本。总成本包含初始购买、主动采集和独立核验。

## 2. 共享重建表示

`methods/joint_acquisition/network.py` 定义共享编码器、重建头和组影响预测头。

每个目标项的 16 个输入特征包括：归一化位置、观测掩码、已购值、历史条件均值及标准差、细粒度和粗粒度已观测残差、全记录残差、对应覆盖率、公开价格、剩余预算和单元载荷大小。多尺度池化保留列身份；二维数据按空间分箱，序列按原始时间位置分箱。采集轮数不充当物理时间。

编码器先处理每个目标项，再汇总已观测项作为上下文。重建头预测先验均值的修正和噪声尺度。潜在历史模式处理全局相关性，局部残差处理当前记录的局部偏离。已购项最终严格回填；有公开值域时裁剪到该值域。

该结构没有把独立小网络堆叠起来，也没有把网络吞吐作为贡献。当前实现使用 CPU PyTorch 和低秩条件计算，不含专用 GPU 实现。

## 3. 学习“这一笔购买会改变哪些质量组”

共享表示分别按购买单元和质量组池化。对候选单元 u、质量组 g，影响头读取单元表示、组表示、全局表示、单元与组的重叠比例、组覆盖率、当前预测风险、阈值和价格，输出有符号误差变化：

`Delta(u,g | S) ≈ R_g(reconstruct(S)) - R_g(reconstruct(S + paid(u)))`。

不强制 Delta 非负。新观测会改变整个重建结果，可能改善某一组却暂时损害另一组。输出也不只表示单元自身的误差；同一购买可以影响不含该单元的其他组。

训练时，从官方训练记录构造部分观测状态，真正揭示一个训练单元，使用同一版本解码器重建前后两次，以真实组损失之差作为监督信号。标签停止梯度，避免网络通过移动标签降低损失。重建损失由 MAE 与 Gaussian NLL 组成，影响损失使用 Huber loss；二者共同更新编码器。为避免大表中的单次购买信号数值过小，组误差变化乘以训练任务单元数训练，推断时除回任务单元数。

训练掩码混合随机购买状态和当前影响头引导的短采集轨迹。训练记录上限和历史比例同时约束先验与神经网络的记录池。默认保留最多 256 个完整购买单元作为一个神经训练任务；原值、原位置及原始完整单元载荷不改变，但组分母会针对这个训练子任务重建。完整记录上的泛化必须通过实验验证。训练不使用测试记录、测试阈值或测试结果。

## 4. 购买结果决定后续选择

影响头按最坏质量组的预测改善/成本排列候选，并保留一个可复现的随机探索候选。对每个候选购买，规划器从当前预测分布生成可能的返回值，更新假设观测状态，重新重建，并在该分支重新计算下一步候选及选择。每执行一个真实批次后，重新规划。

默认向前看两个购买批次。深度可以设为 1、2、3；候选数和采样结果数固定，运行前检查搜索展开上限。没有基于运行时长随机中断候选比较，因此断点恢复不依赖机器速度。超出任务资源预算仍由原 runner 记录为失败。

固定预算的叶节点目标为预测 rho。固定质量使用质量违规量 `max(rho-1, 0)`，加上展开路径的归一化购买成本；`cost_weight` 控制这项代价，默认 1。这个有限深度惩罚目标不是全局最优的最小采购成本求解器，也没有学习无限期价值函数。

对大记录，`batch_fraction` 指定每批最多包含全记录多少比例的原始单元。候选批次按单项影响排序组合，最终通过整批假设揭示后的重建计算价值。单项评分只是候选筛选近似，不假设最终整批收益可加；候选剪枝仍可能遗漏互补组合，应通过深度、候选宽度和批大小敏感性实验检查。批内没有真实中间反馈，反馈只在下一轮使用。

## 5. 模型评分与独立核验

所有 `jar_*` 选择器使用相同解码器和相同的全组样本触发条件。`jar_global` 只改变购买时的组优先级，停止时仍检查完整质量合同。

预测 Gaussian 分布、组风险和候选样本均为规划近似，不是置信界。触发停止后交由已有 `FrozenVerifier` 决定是否认证。无公开值域的 MAE 默认只能报告 `quality_estimated`；严格协议采用有界 exceedance loss，或在已知值域上验证 MAE。核验失败后的新购买和核验购买都通过同一个账本进入下一轮。影响头训练损失必须匹配部署损失；改变 loss/tolerance 后需要重新训练和冻结。

## 6. 对照和消融

| 方法或重建器 | 改变部分 | 回答的问题 |
|---|---|---|
| `joint_acquisition` + `joint` | 完整方法 | 联合选择和重建的整体效果 |
| `jar_random` | 同一解码器，随机选择 | 是否优于随机采集 |
| `jar_cost` | 同一解码器，优先便宜单元 | 是否只是价格带来的收益 |
| `jar_variance` | 同一解码器，单位成本方差 | 是否优于通用不确定性采集 |
| `jar_myopic` | 只看一步 | 条件前瞻是否值得计算成本 |
| `jar_no_impact` | 按方差筛选，仍进行前瞻 | 学习组影响是否改善候选筛选 |
| `jar_global` | 购买时只优化全局组 | 是否照顾到难恢复的子集 |
| `joint_no_local` | 重训，去除多尺度残差及覆盖率特征 | 观测上下文的作用 |
| `joint_reconstruction_only` | 重训，影响损失权重为零；方差筛选 | 联合训练目标的作用 |

`joint_reconstruction_only` 的训练短轨迹也使用方差选择，因此该消融包含训练状态分布的变化。它不应被解释为其他一切完全固定的纯梯度实验。`jar_no_impact` 才是固定模型的筛选器对照。

旧有 `quality_acquisition`、历史重建器、五个文献方法及 QMIX 相关历史代码保留，不属于这次新的主算法。文献方法原生流程和同一解码器的选择器比较应分别报告，不能用后一种比较冒充完整 SOTA 对比。

## 7. 运行方法

在实验分支仓库根目录执行，Python 至少 3.10：

```bash
python -m pip install -e ".[torch,test]"
python -m pytest tests/collection -q
python -m experiments.collection.joint_smoke --output artifacts/jar-smoke
```

最后一个命令生成标记为 `synthetic-fixture-smoke` 的合成小数据，只检查训练、冻结、执行、恢复和产物管线。它不会下载真实数据，也不能当作真实数据实验结果。重复运行请换一个新的输出目录。

已有数据需位于 `data/sparse_data`，或每条命令都传入同一 `--data-root`。若通过 Git LFS 存储，先在你的克隆中执行 `git lfs pull`。未拉取的 LFS 指针会被数据加载器拒绝。

先跑一个数据集、一个种子、两条测试记录的 pilot：

```bash
python -m collectbench train --suite experiments/collection/suites/joint_pilot.yaml
python -m collectbench tune --suite experiments/collection/suites/joint_pilot.yaml --freeze-output artifacts/jar/pilot/protocol.json
python -m collectbench run --suite experiments/collection/suites/joint_pilot.yaml --protocol artifacts/jar/pilot/protocol.json
python -m collectbench aggregate --manifest artifacts/jar/pilot/main_run_manifest.json
```

完成 pilot 后，用正式训练配置重新训练；不要把 pilot 模型直接用于正式结论：

```bash
python -m collectbench train --suite experiments/collection/suites/joint_main.yaml
python -m collectbench tune --suite experiments/collection/suites/joint_main.yaml --freeze-output artifacts/jar/main/protocol.json
python -m collectbench run --suite experiments/collection/suites/joint_main.yaml --protocol artifacts/jar/main/protocol.json
python -m collectbench run --suite experiments/collection/suites/joint_budget.yaml --protocol artifacts/jar/main/protocol.json
python -m collectbench aggregate --manifest artifacts/jar/main/joint_quality_manifest.json
python -m collectbench aggregate --manifest artifacts/jar/main/joint_budget_manifest.json
```

模型配置由原有验证流程按固定预算重建误差选择，策略超参数目前预先固定，未实现自动策略超参搜索。不要根据测试收益挑选配置。修改代码后旧协议会拒绝继续使用；需要重新训练/冻结到新的输出目录。

架构消融、严格质量协议各自拥有独立输出目录，分别执行 `train` 和 `tune`，再用自己的 protocol 运行：

- `joint_architecture.yaml`：三种结构独立训练，同一实验中比较。
- `joint_quality_strict.yaml`：exceedance 损失，独立训练影响头和冻结阈值。
- `joint_costs.yaml`：使用正式 protocol，改变公开价格及价格比。
- `joint_depth.yaml`：使用正式 protocol，扫描 1/2/3 步前瞻。
- `joint_batch.yaml`：使用正式 protocol，扫描单点及多种批比例。单点配置用于小规模机制实验；大记录上的超时必须保留。

`run --resume` 可继续中断任务。已有最终结果不会被覆盖。文件内的 `source_commit` 旧字段只是原协议遗留的说明字段；实际运行会记录当前提交和代码哈希。

## 8. 实验检查与当前边界

正式配置覆盖原项目 14 个数据集、5 个种子、三个质量等级及五个预算档位。这是实验定义，不代表已经完成这些实验。建议依次确认：

1. 相同预算、相同解码器下，主方法是否降低 NMAE 和最坏组误差。
2. 相同质量合同下，真实通过率是否不降低，包含核验的总费用是否下降。不能只统计成功样本的省钱比例。
3. 低成本信息单元、异质成本、组间冲突及局部变化场景中，三类结构消融是否支持设计动机。
4. 条件后续选择、影响预测和实际购买收益是否一致；失败场景是否来自先验偏差、影响头错误或剪枝。
5. 数据规模、批大小、候选数、深度与运行开销之间的关系。采购成本是主目标，计算时间和峰值内存是代价指标。
6. 与原生文献方法在相同记录、预算/质量合同、初始采样及种子下比较完整流程，同时报告各自重建器和训练成本。

聚合器已支持 JAR 的配对统计；固定预算报告 NMAE/rho 差异，固定质量报告总费用差异及共同成功样本比值。样本少于五个独立自然单元时保留条件性解释。失败记录保留，缺失的误差指标不填零。

默认搜索只保证在所生成候选和有限深度范围内比较，Gaussian 样本也可能失配。固定预算任务可能因候选模型失配而提前终止；应报告 `model_mismatch`，不能静默剔除。当前没有证明全局最优、实际长期收益或对 SOTA 的优势。可主张的研究问题是“共享重建表示、组影响监督和条件采集规划能否降低采购成本”，结论要等真实实验及相关工作比较。
