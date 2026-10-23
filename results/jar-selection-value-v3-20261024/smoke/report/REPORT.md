# JAR 选点价值：控制变量诊断

本报告检验选点是否有效，不预设 JAR 优于 Random。所有指标来自未参与决策的离线真值；未运行、失败和不完整配对不填补为零。

记录任务 1/1；记录轨迹 9/9；缺失轨迹 0；状态计数 `{"completed": 9}`。
证据核验状态：`verified_with_failed_runs`。

## 比较条件

同一个源记录、选择种子和预算下，所有策略使用同一冻结解码器、初始观测、初始重建、任务和最终实付费用。一个源记录在某预算下只有所有预注册种子、所有策略均完成才进入主表。先在源记录内平均选择种子，再在数据集内等权平均源记录。源记录可能共享同一独立对象；选择种子不是独立训练种子。这里只报告描述统计，不计算置信区间、不作显著性判断、不计算跨数据集 rho 均值。

预算分别从相同初始状态运行；不同预算的轨迹不要求嵌套。预测世界按当前已购值重新条件化；这轮关闭候选兼容性拒绝与在线质量停止，与旧版端到端试验的运行协议不同。

| 策略 | 优化量 | 根风险估计 |
|---|---|---|
| random | uniform | — |
| jar_full | worst_group | learned_sigma |
| jar_myopic | worst_group | learned_sigma |
| jar_global | global_ratio | learned_sigma |
| jar_global_myopic | global_nmae | learned_sigma |
| jar_variance | variance | — |
| jar_no_impact | worst_group | learned_sigma |
| world_error_rho | worst_group | sampled_world |
| world_error_global | global_nmae | sampled_world |

global_ratio 是全局损失除以全局阈值；global_nmae 使用原始全局归一化绝对误差。同一任务的固定预算排序可能相同，但数值尺度与多步规划中的费用项不同，不能混称为同一干预。

## 完整配对的精度与组风险

NMAE、未购部分 NMAE、rho 和原始最差组损失越低越好。rho 使用原有组阈值；极小阈值会放大 rho，不能把 rho 下降自动解释为最差组的原始误差下降。

| 数据集 | 预算 | 策略 | 源记录 完成/计划 | 独立对象 | 种子行 | NMAE | 未购 NMAE | rho | 原始最差组损失 | 实付费用 |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| movement_rss | 40% | random | 1/1 | 1 | 1 | 0.255779 | 0.426298 | 2.38407 | 0.361968 | 22 |
| movement_rss | 40% | jar_full | 1/1 | 1 | 1 | 0.257179 | 0.428632 | 2.11992 | 0.343966 | 22 |
| movement_rss | 40% | jar_myopic | 1/1 | 1 | 1 | 0.258257 | 0.430429 | 2.02004 | 0.367874 | 22 |
| movement_rss | 40% | jar_global | 1/1 | 1 | 1 | 0.242738 | 0.404564 | 1.75158 | 0.335735 | 22 |
| movement_rss | 40% | jar_global_myopic | 1/1 | 1 | 1 | 0.248025 | 0.413375 | 1.84731 | 0.340437 | 22 |
| movement_rss | 40% | jar_variance | 1/1 | 1 | 1 | 0.253549 | 0.422582 | 1.72185 | 0.330037 | 22 |
| movement_rss | 40% | jar_no_impact | 1/1 | 1 | 1 | 0.245985 | 0.409975 | 1.87876 | 0.346371 | 22 |
| movement_rss | 40% | world_error_rho | 1/1 | 1 | 1 | 0.266788 | 0.444647 | 1.69375 | 0.377998 | 22 |
| movement_rss | 40% | world_error_global | 1/1 | 1 | 1 | 0.247542 | 0.41257 | 1.55546 | 0.324842 | 22 |

## 相对 Random 的配对差值

差值 = 策略 − Random；负误差差值表示策略更好。胜/平/负按源记录内选择种子平均后判断，不是按单个选择种子计票。数值平局容差为 1e-10 + 1e-8 × 两个值绝对值的较大者。

| 数据集 | 预算 | 策略 | 指标 | 配对源数 | 平均差值 | 胜/平/负 |
|---|---:|---|---|---:|---:|---:|
| movement_rss | 40% | jar_full | fixed_nmae | 1 | 0.0014003 | 0/0/1 |
| movement_rss | 40% | jar_full | remaining_nmae | 1 | 0.00233383 | 0/0/1 |
| movement_rss | 40% | jar_full | rho | 1 | -0.264155 | 1/0/0 |
| movement_rss | 40% | jar_full | max_group_loss | 1 | -0.018002 | 1/0/0 |
| movement_rss | 40% | jar_myopic | fixed_nmae | 1 | 0.00247837 | 0/0/1 |
| movement_rss | 40% | jar_myopic | remaining_nmae | 1 | 0.00413062 | 0/0/1 |
| movement_rss | 40% | jar_myopic | rho | 1 | -0.364034 | 1/0/0 |
| movement_rss | 40% | jar_myopic | max_group_loss | 1 | 0.00590581 | 0/0/1 |
| movement_rss | 40% | jar_global | fixed_nmae | 1 | -0.0130409 | 1/0/0 |
| movement_rss | 40% | jar_global | remaining_nmae | 1 | -0.0217349 | 1/0/0 |
| movement_rss | 40% | jar_global | rho | 1 | -0.63249 | 1/0/0 |
| movement_rss | 40% | jar_global | max_group_loss | 1 | -0.026233 | 1/0/0 |
| movement_rss | 40% | jar_global_myopic | fixed_nmae | 1 | -0.00775426 | 1/0/0 |
| movement_rss | 40% | jar_global_myopic | remaining_nmae | 1 | -0.0129238 | 1/0/0 |
| movement_rss | 40% | jar_global_myopic | rho | 1 | -0.536757 | 1/0/0 |
| movement_rss | 40% | jar_global_myopic | max_group_loss | 1 | -0.0215309 | 1/0/0 |
| movement_rss | 40% | jar_variance | fixed_nmae | 1 | -0.00223009 | 1/0/0 |
| movement_rss | 40% | jar_variance | remaining_nmae | 1 | -0.00371682 | 1/0/0 |
| movement_rss | 40% | jar_variance | rho | 1 | -0.662217 | 1/0/0 |
| movement_rss | 40% | jar_variance | max_group_loss | 1 | -0.031931 | 1/0/0 |
| movement_rss | 40% | jar_no_impact | fixed_nmae | 1 | -0.00979397 | 1/0/0 |
| movement_rss | 40% | jar_no_impact | remaining_nmae | 1 | -0.0163233 | 1/0/0 |
| movement_rss | 40% | jar_no_impact | rho | 1 | -0.50531 | 1/0/0 |
| movement_rss | 40% | jar_no_impact | max_group_loss | 1 | -0.0155968 | 1/0/0 |
| movement_rss | 40% | world_error_rho | fixed_nmae | 1 | 0.0110094 | 0/0/1 |
| movement_rss | 40% | world_error_rho | remaining_nmae | 1 | 0.0183489 | 0/0/1 |
| movement_rss | 40% | world_error_rho | rho | 1 | -0.690322 | 1/0/0 |
| movement_rss | 40% | world_error_rho | max_group_loss | 1 | 0.0160295 | 0/0/1 |
| movement_rss | 40% | world_error_global | fixed_nmae | 1 | -0.00823693 | 1/0/0 |
| movement_rss | 40% | world_error_global | remaining_nmae | 1 | -0.0137282 | 1/0/0 |
| movement_rss | 40% | world_error_global | rho | 1 | -0.828608 | 1/0/0 |
| movement_rss | 40% | world_error_global | max_group_loss | 1 | -0.0371261 | 1/0/0 |

## 购买本身与重建更新的贡献

逐次购买的精确分解：初始 NMAE − 最终 NMAE = 新购位置的旧误差移除量 + 仍未购位置的误差改善量。两项使用同一个全表分母，并沿轨迹求和。前者是实测值回填直接消除的误差，后者可为负，表示重建更新损害了尚未购买部分。它们描述当前解码器下的实际轨迹；不能单独证明过拟合或因果机制。

| 数据集 | 预算 | 策略 | 初始 NMAE | 直接消除 | 未购部分改善 | 总改善 | 直接消除差值 vs Random | 未购改善差值 vs Random |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| movement_rss | 40% | random | 0.698029 | 0.202336 | 0.239914 | 0.44225 | — | — |
| movement_rss | 40% | jar_full | 0.698029 | 0.194877 | 0.245973 | 0.44085 | -0.0074592 | 0.00605891 |
| movement_rss | 40% | jar_myopic | 0.698029 | 0.188768 | 0.251004 | 0.439772 | -0.0135689 | 0.0110905 |
| movement_rss | 40% | jar_global | 0.698029 | 0.211858 | 0.243433 | 0.455291 | 0.00952143 | 0.0035195 |
| movement_rss | 40% | jar_global_myopic | 0.698029 | 0.196571 | 0.253433 | 0.450004 | -0.00576488 | 0.0135191 |
| movement_rss | 40% | jar_variance | 0.698029 | 0.251369 | 0.193112 | 0.44448 | 0.0490322 | -0.0468021 |
| movement_rss | 40% | jar_no_impact | 0.698029 | 0.199021 | 0.253023 | 0.452044 | -0.00331517 | 0.0131091 |
| movement_rss | 40% | world_error_rho | 0.698029 | 0.195683 | 0.235558 | 0.431241 | -0.00665349 | -0.00435588 |
| movement_rss | 40% | world_error_global | 0.698029 | 0.210505 | 0.239982 | 0.450487 | 0.0081683 | 6.86379e-05 |

## 缺失模式与覆盖

列覆盖差是各列已购比例的最大值减最小值；空间 HHI 是按归一化坐标划为 4×4 格后，各格已购单元占比的平方和（空集为零）。它们用于描述购买是否集中，没有普适的最佳值。按组覆盖比例保存在 source_means.csv/summary.json。

| 数据集 | 预算 | 策略 | 已购条目比例 | 已购单元比例 | 列覆盖差 | 空间 HHI |
|---|---:|---|---:|---:|---:|---:|
| movement_rss | 40% | random | 0.4 | 0.4 | 0 | 0.289256 |
| movement_rss | 40% | jar_full | 0.4 | 0.4 | 0 | 0.285124 |
| movement_rss | 40% | jar_myopic | 0.4 | 0.4 | 0 | 0.301653 |
| movement_rss | 40% | jar_global | 0.4 | 0.4 | 0 | 0.27686 |
| movement_rss | 40% | jar_global_myopic | 0.4 | 0.4 | 0 | 0.334711 |
| movement_rss | 40% | jar_variance | 0.4 | 0.4 | 0 | 0.260331 |
| movement_rss | 40% | jar_no_impact | 0.4 | 0.4 | 0 | 0.309917 |
| movement_rss | 40% | world_error_rho | 0.4 | 0.4 | 0 | 0.268595 |
| movement_rss | 40% | world_error_global | 0.4 | 0.4 | 0 | 0.272727 |

## 缺失、失败与面板排除

排除的源记录-预算组合：0。完整主表条件于这些结果可用；故障原因和原始已完成证据保留，不能据此挑选有利源记录。

| 数据集 | 源记录 | 预算 | 不完整策略×种子 / 计划 |
|---|---|---:|---:|

| 数据集 | 源记录 | 种子 | 预算 | 策略 | 状态 | 原因 |
|---|---|---:|---:|---|---|---|
