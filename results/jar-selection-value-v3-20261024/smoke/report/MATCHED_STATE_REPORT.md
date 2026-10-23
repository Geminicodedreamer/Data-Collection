# 相同已购状态下的选点价值

从 Random/JAR 轨迹冻结同一已购状态，先封存全部选点，再用离线真实返回值重放各个等价费用的根动作。所有策略共用当前已购值、模型、剩余预算和候选随机数流；重放结果不反馈给选点。

记录任务 1/1；唯一物理状态 0；缺失任务 0；核验状态 `verified_with_failures`。

每个状态先平均预注册的随机动作，再在源记录内平均选择种子；源记录等权汇总。所有动作及种子均完整的源记录才进入对应状态来源/比例条件。共用的空初始状态只展示一次；不同条件分别展示，不将重复状态合并计算独立样本数。随机动作可能重合，这是有限随机对照，不是真实最优动作。

差值 = 策略 − 随机均值。NMAE、rho、原始最差组损失差值越低越好；直接消除、未购改善和总改善差值越高越好。前者可以说明当前状态下选点是否更值得购买；它不能替代完整闭环策略的最终质量比较。

| 数据集 | 状态来源 | 请求比例 | 策略 | 完整/计划源数 | ΔNMAE | Δrho | Δ原始最差组 | Δ直接消除 | Δ未购改善 | NMAE 胜/平/负 |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| movement_rss | common_initial | 0% | jar_full | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | common_initial | 0% | jar_myopic | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | common_initial | 0% | jar_global | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | common_initial | 0% | jar_global_myopic | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | common_initial | 0% | jar_variance | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | common_initial | 0% | jar_no_impact | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | common_initial | 0% | world_error_rho | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | common_initial | 0% | world_error_global | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | random | 20% | jar_full | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | random | 20% | jar_myopic | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | random | 20% | jar_global | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | random | 20% | jar_global_myopic | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | random | 20% | jar_variance | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | random | 20% | jar_no_impact | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | random | 20% | world_error_rho | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | random | 20% | world_error_global | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | jar_full | 20% | jar_full | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | jar_full | 20% | jar_myopic | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | jar_full | 20% | jar_global | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | jar_full | 20% | jar_global_myopic | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | jar_full | 20% | jar_variance | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | jar_full | 20% | jar_no_impact | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | jar_full | 20% | world_error_rho | 0/1 | — | — | — | — | — | 0/0/0 |
| movement_rss | jar_full | 20% | world_error_global | 0/1 | — | — | — | — | — | 0/0/0 |

排除源记录-条件组合 3；记录问题 0。完整排除原因保存在 matched_state_summary.json。描述统计不提供显著性或泛化保证。
