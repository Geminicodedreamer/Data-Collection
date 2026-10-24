# JAR 选点价值受控诊断 v3：结果分析

## 设计与范围

使用固定 JAR 检查点、原始准备数据、原冻结阈值和 development 样本；每个数据集 2 条开发记录、选择种子 0/1。种子是在同一个训练检查点下的选择重复，不是独立模型训练重复。主表在记录内先平均选择种子，再对两个记录等权平均。匹配状态报告也先在状态内平均四个随机批次，不能将 4 批当成独立记录。无测试集选择、重训、阈值修改或旧 Table 4 数据拼接。

共同协议为 `fresh_conditioned_worlds_no_rejection_gate`。完整轨迹每个数据集×预算均有两条配对记录；每条记录内所有策略实付费用相同。ρ 是按原阈值归一化的组风险比；Room/Metro 的极小阈值组会使 ρ 非常大且易被 floor 组主导，故同时查看原始最大组误差。开发集结果只提供诊断线索。

代码 `929cdaaf3230c66a784ff855b557474ed6ddd667` 修复了匹配回放在 `python -m` 入口下的数据源加载。smoke 的九条轨迹购买掩码和全部证据数组与旧失败 smoke 完全相同，NMAE、ρ 每步差值均为零；修复只恢复了三个同状态的 36 个动作并增加了失败报告。

验证：smoke 9/9 轨迹、45 前缀、3 状态、36 动作；pilot 504/504 轨迹、2016 前缀、84 状态、1008 动作。轨迹/回放核验全部通过，失败 0。manifest 预检确认 7 个数据集的检查点、sidecar、全数据哈希、实际开发划分一致；阈值未变，未评估测试记录。

## 1. 相同预算下 Full 与 Random

表内 Δ = Full − Random；NMAE 和 ρ 均越低越好。费用在每条配对记录内完全相同，表中为两条记录的平均费用。Room/Metro 的 ρ 方向需和最大原始组误差一起读。

| 数据集 | 预算 | 平均费用 | Δ NMAE | Δ ρ | Δ 最大原始组误差 | 方向 (NMAE / ρ) |
|---|---:|---:|---:|---:|---:|---|
| room_occupancy | 20% | 60.0 | +0.0453 | +510.7002 | +0.1234 | Full worse / Full worse |
| room_occupancy | 40% | 120.0 | +0.0976 | -38128.7950 | +0.3462 | Full worse / Full better |
| occupancy_detection | 20% | 102.0 | +0.0137 | +2.1625 | +0.0210 | Full worse / Full worse |
| occupancy_detection | 40% | 204.0 | +0.0239 | +4.1722 | +0.0623 | Full worse / Full worse |
| movement_rss | 20% | 8.5 | -0.0143 | -0.6159 | -0.0622 | Full better / Full better |
| movement_rss | 40% | 17.5 | -0.0084 | -0.3394 | -0.0289 | Full better / Full better |
| metro_traffic | 20% | 164.5 | +0.0563 | -9979.8977 | +0.1357 | Full worse / Full better |
| metro_traffic | 40% | 329.0 | +0.0122 | +5152.3607 | +0.0826 | Full worse / Full worse |
| tetouan_power | 20% | 230.0 | +0.3720 | +52.6642 | +1.0986 | Full worse / Full worse |
| tetouan_power | 40% | 460.0 | +0.0668 | +7.8158 | +0.1753 | Full worse / Full worse |
| seoul_bike | 20% | 302.0 | +0.4770 | +5.4148 | +0.7551 | Full worse / Full worse |
| seoul_bike | 40% | 604.0 | +0.0659 | +0.7990 | +0.1921 | Full worse / Full worse |
| har | 20% | 25.0 | +0.0142 | -1.6290 | -0.0863 | Full worse / Full better |
| har | 40% | 51.0 | +0.0047 | -1.5113 | -0.0353 | Full worse / Full better |

Movement 是唯一两个预算下 NMAE 和 ρ 均低于 Random 的数据集。HAR 两个预算下 ρ 和最大原始组误差较低，但 NMAE 较高；Room 仅 40% 预算、Metro 仅 20% 预算的 ρ 较低，对应最大原始组误差仍较高。不能将这些方向概括为 Full 同时更公平且更准。每个数据集只有两个开发记录，部分来自同一个独立对象。

## 2. 决策环节干预

以下每组分别以注册的单因素基线作差：单步 vs Full；两步 global/epsilon 目标 vs Full；一步全表 NMAE 目标 vs 一步 rho 目标；取消 effect 筛选、使用方差候选 vs Full；预测世界 rho vs 一步 rho 方差评分；预测世界 global NMAE vs 一步 global NMAE 方差评分。Δ NMAE/Δρ 负值表示该指标改善。精确逐记录数值及配对方向见 `analysis/trajectory_interventions.csv`。

| 数据集 | 两预算上的观察 |
|---|---|
| room_occupancy | 两步 global、一步 global 和无 effect 筛选在两预算均降低 NMAE；单步在 20% 略差、40% 改善。预测世界 rho 降低 NMAE、提高 rho；预测世界 global 则提高 NMAE、降低 rho。rho 受 floor 组影响。 |
| occupancy_detection | 两步 global、一步 global 在两预算均降低 NMAE。单步及无 effect 筛选在 20% 变差、40% 改善。预测世界 rho 在 20% 相同、40% 变差；预测世界 global 两预算 NMAE 均变差。 |
| movement_rss | 单步和两步 global 相对 Full 在两预算均提高 NMAE；一步 global 在 20% 变差、40% 改善。无 effect 筛选略提高 NMAE。预测世界 rho 在 20% 变差、40% 改善；预测世界 global 两预算均改善 NMAE，rho 方向混合。 |
| metro_traffic | 单步、两步 global、一步 global 和无 effect 筛选在两预算均降低 NMAE，但 rho 常升高。预测世界 rho 提高 NMAE、降低 rho；预测世界 global 的变化较小且方向随预算变化。 |
| tetouan_power | 单步和两步 global 在两预算均改善 NMAE/rho。无 effect 筛选及一步 global 在 20% 降低 NMAE、40% 提高 NMAE。预测世界 rho 两预算均恶化 NMAE/rho；预测世界 global 在 20% 变差、40% 改善。 |
| seoul_bike | 两步 global、一步 global 和无 effect 筛选在两预算均降低 NMAE。单步在 20% 与 Full 相同、40% 变差。预测世界 rho 两预算均降低 NMAE/rho；预测世界 global 略降低 NMAE、提高 rho。 |
| har | 无 effect 筛选在两预算均降低 NMAE、提高 rho；单步在两预算均提高 NMAE/rho。两步 global 和一步 global 的 NMAE 在 20% 改善、40% 变差。预测世界两种目标在两预算均提高 NMAE/rho。 |

这些是受控但很小的开发面板：对两步 global/无 effect 的改善可优先提出目标校准或候选筛选修正假设；预测世界评分没有跨数据集的一致收益，因此不足以支持单独替换风险评分。要定位评分与筛选，需看同状态动作价值及逐记录动作表现，不能凭均值定因。

## 3. 完全相同付费状态的根动作

表内 Full − 四个随机批次均值；NMAE、ρ 越低越好。`direct` 与 `remaining` 是本动作后的 NMAE 改善分解；差值相加等于 −ΔNMAE。正的 direct 表示 Full 动作在刚买到的单元上移除了更多既有误差；负的 remaining 表示它对未购位置的重建传播少改善/更多伤害。费用和初态对所有动作逐状态相同。

| 数据集 | 状态来源 | 实际已购比例 | Δ NMAE | Δρ | Δ直接消除 | Δ未购改善 | Full 按记录 NMAE 胜/负 |
|---|---|---:|---:|---:|---:|---:|---:|
| room_occupancy | 初始 | 0% | +0.1170 | +89280.8716 | +0.0011 | -0.1181 | 0/2 |
| room_occupancy | random 轨迹状态 | 20.0%–20.0% | +0.0106 | +25073.9286 | +0.0067 | -0.0173 | 1/1 |
| room_occupancy | jar_full 轨迹状态 | 20.0%–20.0% | +0.0549 | -1342.7605 | -0.0067 | -0.0482 | 0/2 |
| occupancy_detection | 初始 | 0% | +0.4410 | +152.4132 | +0.0179 | -0.4589 | 0/2 |
| occupancy_detection | random 轨迹状态 | 10.2%–10.2% | +0.0090 | +0.2067 | +0.0004 | -0.0094 | 0/2 |
| occupancy_detection | jar_full 轨迹状态 | 10.2%–10.2% | +0.0144 | +4.4397 | +0.0018 | -0.0162 | 0/2 |
| movement_rss | 初始 | 0% | +0.3311 | +3.5741 | -0.0146 | -0.3166 | 0/2 |
| movement_rss | random 轨迹状态 | 10.9%–11.8% | +0.0279 | -0.0622 | +0.0024 | -0.0303 | 0/2 |
| movement_rss | jar_full 轨迹状态 | 10.9%–11.8% | -0.0048 | -0.4881 | +0.0071 | -0.0023 | 1/1 |
| metro_traffic | 初始 | 0% | +0.0531 | -561.8606 | +0.0139 | -0.0670 | 0/2 |
| metro_traffic | random 轨迹状态 | 10.1%–20.0% | +0.0082 | +2124.7914 | +0.0131 | -0.0213 | 1/1 |
| metro_traffic | jar_full 轨迹状态 | 10.1%–20.0% | +0.0136 | -1162.3612 | +0.0165 | -0.0301 | 0/2 |
| tetouan_power | 初始 | 0% | +0.3896 | +42.3901 | +0.0026 | -0.3923 | 0/2 |
| tetouan_power | random 轨迹状态 | 10.1%–10.1% | +0.0502 | +2.2878 | +0.0122 | -0.0624 | 0/2 |
| tetouan_power | jar_full 轨迹状态 | 10.1%–10.1% | +0.2284 | +35.7750 | -0.0145 | -0.2139 | 0/2 |
| seoul_bike | 初始 | 0% | +0.3945 | +6.5559 | -0.0438 | -0.3507 | 0/2 |
| seoul_bike | random 轨迹状态 | 10.1%–10.1% | +0.0497 | +0.6129 | +0.0040 | -0.0538 | 0/2 |
| seoul_bike | jar_full 轨迹状态 | 10.1%–10.1% | +0.2467 | +3.8758 | -0.0040 | -0.2427 | 0/2 |
| har | 初始 | 0% | +0.0386 | +0.6411 | +0.0052 | -0.0438 | 0/2 |
| har | random 轨迹状态 | 10.2%–10.2% | +0.0439 | +1.8318 | +0.0014 | -0.0452 | 0/2 |
| har | jar_full 轨迹状态 | 10.2%–10.2% | +0.0217 | -1.4194 | +0.0000 | -0.0217 | 0/2 |

目标已购 20% 的状态采用不超过目标费用的最后一个真实购买前缀，实际比例为 10.1%–20.0%，并非全部恰好 20%。在这些 Random 来源状态，七个数据集的 Full 根动作平均 NMAE 均高于四批随机均值；在 Full 来源状态，除 Movement 外亦均高于随机均值，Movement 为 1/2 记录更好、1/2 更差。在共同空状态下，七个数据集的 Full 平均 NMAE 均高于随机。这表明当前 Full 根动作对状态依赖明显，且同状态局部动作价值并不支持普遍优势。

分解通常显示 Full 在直接购买误差移除方面相当或略好，但在未购位置改善方面更差；Tetouan、Seoul 的 Full 来源状态上直接项本身也落后。因而这批点的表面直接收益经常被更差的未购位置更新抵消，和“解码器/训练掩码对自适应购买状态不够稳健”相符。不过这不是机制证明：同一冻结模型下的单批离线回放、两个记录和四个有限随机批次无法区分效应头选择错误、预测世界失配及掩码/解码器响应。

## 4. 解释边界与下一步证据

- **较支持校准 Full 的目标或筛选：** Room、Metro、Tetouan、Seoul 的若干注册分支比 Full 降低 NMAE；无 effect 筛选在 Room/Metro/Seoul 多预算更好，提示效应筛选值得检查。两步 global 在 Room/Metro/Tetouan/Seoul 的 NMAE 有改善，但 rho 可恶化，必须先明确目标代价。
- **较像重建传播/掩码响应问题：** 同状态分解中 Full 的未购位置收益频繁低于随机，多个初始/Random 来源状态下为负的相对差；完整轨迹也常见直接移除较高、未购传播较差。此证据值得做匹配购买掩码训练/解码器鲁棒性验证，不能据此断言训练失配已被证明。
- **仍无法判断：** 预测世界评分只在少数数据集/目标下改善；本实验没有重新训练、独立模型种子或测试集确认，因而不能判定 effect head 过拟合、校准后的分支能否泛化，或最终是否优于 SOTA。Room/Metro 的 floor 阈值还让 ρ 与原始组误差发生表面分歧。

此次 smoke 复跑比较确认修复没有改变策略数值；pilot 与失败版旧结果分开保存。本结果是开发集诊断，不是最终方法胜出的证据。
