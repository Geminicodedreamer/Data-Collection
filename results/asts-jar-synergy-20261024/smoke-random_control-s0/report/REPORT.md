# JAR 选点价值：控制变量诊断

本报告检验选点是否有效，不预设 JAR 优于 Random。所有指标来自未参与决策的离线真值；未运行、失败和不完整配对不填补为零。

记录任务 7/7；记录轨迹 56/56；缺失轨迹 0；状态计数 `{"completed": 56}`。
证据核验状态：`verified`。

## 比较条件

同一个源记录、选择种子和预算下，所有策略使用同一冻结解码器、初始观测、初始重建、任务和最终实付费用。一个源记录在某预算下只有所有预注册种子、所有策略均完成才进入主表。先在源记录内平均选择种子，再在数据集内等权平均源记录。源记录可能共享同一独立对象；选择种子不是独立训练种子。这里只报告描述统计，不计算置信区间、不作显著性判断、不计算跨数据集 rho 均值。

预算分别从相同初始状态运行；不同预算的轨迹不要求嵌套。预测世界按当前已购值重新条件化；这轮关闭候选兼容性拒绝与在线质量停止，与旧版端到端试验的运行协议不同。

| 策略 | 优化量 | 根风险估计 |
|---|---|---|
| random | uniform | — |
| jar_full | worst_group | learned_sigma |
| jar_full_complementary | worst_group | learned_sigma |
| asts_jar | fitted_residual_ranking | — |
| asts_jar_planned | worst_group | learned_sigma |
| asts_jar_feedback | fitted_residual_ranking | — |
| asts_jar_feedback_planned | worst_group | learned_sigma |
| asts_jar_feedback_complementary | worst_group | learned_sigma |

global_ratio 是全局损失除以全局阈值；global_nmae 使用原始全局归一化绝对误差。同一任务的固定预算排序可能相同，但数值尺度与多步规划中的费用项不同，不能混称为同一干预。

## 完整配对的精度与组风险

NMAE、未购部分 NMAE、rho 和原始最差组损失越低越好。rho 使用原有组阈值；极小阈值会放大 rho，不能把 rho 下降自动解释为最差组的原始误差下降。

| 数据集 | 预算 | 策略 | 源记录 完成/计划 | 独立对象 | 种子行 | NMAE | 未购 NMAE | rho | 原始最差组损失 | 实付费用 |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| har | 40% | random | 1/1 | 1 | 1 | 0.0164858 | 0.0274049 | 0.438467 | 0.0264274 | 51 |
| har | 40% | jar_full | 1/1 | 1 | 1 | 0.0205252 | 0.0341198 | 0.585445 | 0.0272401 | 51 |
| har | 40% | jar_full_complementary | 1/1 | 1 | 1 | 0.0193984 | 0.0322468 | 0.441348 | 0.028924 | 51 |
| har | 40% | asts_jar | 1/1 | 1 | 1 | 0.0160256 | 0.02664 | 0.444019 | 0.0245689 | 51 |
| har | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.0180998 | 0.0300879 | 0.613863 | 0.0299761 | 51 |
| har | 40% | asts_jar_feedback | 1/1 | 1 | 1 | 0.0147585 | 0.0245336 | 0.398341 | 0.0219533 | 51 |
| har | 40% | asts_jar_feedback_planned | 1/1 | 1 | 1 | 0.0162633 | 0.027035 | 0.37149 | 0.0239851 | 51 |
| har | 40% | asts_jar_feedback_complementary | 1/1 | 1 | 1 | 0.0164603 | 0.0273625 | 0.414078 | 0.0259026 | 51 |
| metro_traffic | 40% | random | 1/1 | 1 | 1 | 0.0801339 | 0.133556 | 1089.02 | 0.209334 | 336 |
| metro_traffic | 40% | jar_full | 1/1 | 1 | 1 | 0.0914848 | 0.152475 | 2102.53 | 0.27474 | 336 |
| metro_traffic | 40% | jar_full_complementary | 1/1 | 1 | 1 | 0.0928553 | 0.154759 | 1188.85 | 0.236541 | 336 |
| metro_traffic | 40% | asts_jar | 1/1 | 1 | 1 | 0.0630696 | 0.105116 | 2148.26 | 0.121639 | 336 |
| metro_traffic | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.0843487 | 0.140581 | 1138.72 | 0.240125 | 336 |
| metro_traffic | 40% | asts_jar_feedback | 1/1 | 1 | 1 | 0.0396736 | 0.0661227 | 5636.21 | 0.0769732 | 336 |
| metro_traffic | 40% | asts_jar_feedback_planned | 1/1 | 1 | 1 | 0.0572143 | 0.0953572 | 2822.04 | 0.0894861 | 336 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 1/1 | 1 | 1 | 0.103157 | 0.171928 | 2266.4 | 0.311291 | 336 |
| movement_rss | 40% | random | 1/1 | 1 | 1 | 0.253632 | 0.422719 | 2.34951 | 0.356721 | 22 |
| movement_rss | 40% | jar_full | 1/1 | 1 | 1 | 0.250751 | 0.417918 | 1.7598 | 0.349648 | 22 |
| movement_rss | 40% | jar_full_complementary | 1/1 | 1 | 1 | 0.225262 | 0.375436 | 1.88891 | 0.343995 | 22 |
| movement_rss | 40% | asts_jar | 1/1 | 1 | 1 | 0.352721 | 0.587869 | 3.541 | 0.629867 | 22 |
| movement_rss | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.255445 | 0.425741 | 2.08369 | 0.399392 | 22 |
| movement_rss | 40% | asts_jar_feedback | 1/1 | 1 | 1 | 0.334185 | 0.556976 | 3.28242 | 0.588119 | 22 |
| movement_rss | 40% | asts_jar_feedback_planned | 1/1 | 1 | 1 | 0.261053 | 0.435089 | 1.91988 | 0.321311 | 22 |
| movement_rss | 40% | asts_jar_feedback_complementary | 1/1 | 1 | 1 | 0.241684 | 0.402807 | 1.76633 | 0.33022 | 22 |
| occupancy_detection | 40% | random | 1/1 | 1 | 1 | 0.0144492 | 0.0240194 | 3.74481 | 0.0270291 | 204 |
| occupancy_detection | 40% | jar_full | 1/1 | 1 | 1 | 0.0174247 | 0.0289658 | 3.70507 | 0.0267423 | 204 |
| occupancy_detection | 40% | jar_full_complementary | 1/1 | 1 | 1 | 0.0148934 | 0.0247578 | 2.86358 | 0.021665 | 204 |
| occupancy_detection | 40% | asts_jar | 1/1 | 1 | 1 | 0.014409 | 0.0239526 | 4.27187 | 0.0308333 | 204 |
| occupancy_detection | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.0150686 | 0.025049 | 4.15543 | 0.0299929 | 204 |
| occupancy_detection | 40% | asts_jar_feedback | 1/1 | 1 | 1 | 0.0181518 | 0.0301745 | 7.08069 | 0.0511066 | 204 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 1/1 | 1 | 1 | 0.0155959 | 0.0259257 | 4.48478 | 0.03237 | 204 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 1/1 | 1 | 1 | 0.0140233 | 0.0233114 | 4.11332 | 0.0296889 | 204 |
| room_occupancy | 40% | random | 1/1 | 1 | 1 | 0.0197518 | 0.0329196 | 15516.8 | 0.0284396 | 192 |
| room_occupancy | 40% | jar_full | 1/1 | 1 | 1 | 0.0559956 | 0.093326 | 3758.06 | 0.121346 | 192 |
| room_occupancy | 40% | jar_full_complementary | 1/1 | 1 | 1 | 0.0366796 | 0.0611326 | 7300.35 | 0.0898257 | 192 |
| room_occupancy | 40% | asts_jar | 1/1 | 1 | 1 | 0.0206762 | 0.0344603 | 12562.8 | 0.0315413 | 192 |
| room_occupancy | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.0243354 | 0.0405591 | 21766.8 | 0.0384852 | 192 |
| room_occupancy | 40% | asts_jar_feedback | 1/1 | 1 | 1 | 0.0185905 | 0.0309842 | 12614.9 | 0.0294582 | 192 |
| room_occupancy | 40% | asts_jar_feedback_planned | 1/1 | 1 | 1 | 0.0199427 | 0.0332378 | 16070.3 | 0.0311716 | 192 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 1/1 | 1 | 1 | 0.0176192 | 0.0293653 | 9851.14 | 0.033275 | 192 |
| seoul_bike | 40% | random | 1/1 | 1 | 1 | 0.129667 | 0.215922 | 1.36266 | 0.215748 | 604 |
| seoul_bike | 40% | jar_full | 1/1 | 1 | 1 | 0.362014 | 0.602824 | 4.60029 | 0.860542 | 604 |
| seoul_bike | 40% | jar_full_complementary | 1/1 | 1 | 1 | 0.160738 | 0.26766 | 3.40383 | 0.271054 | 604 |
| seoul_bike | 40% | asts_jar | 1/1 | 1 | 1 | 0.12573 | 0.209365 | 2.00818 | 0.168337 | 604 |
| seoul_bike | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.138562 | 0.230733 | 1.71781 | 0.251063 | 604 |
| seoul_bike | 40% | asts_jar_feedback | 1/1 | 1 | 1 | 0.250108 | 0.416479 | 5.07222 | 0.415315 | 604 |
| seoul_bike | 40% | asts_jar_feedback_planned | 1/1 | 1 | 1 | 0.136611 | 0.227485 | 1.76237 | 0.243066 | 604 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 1/1 | 1 | 1 | 0.16496 | 0.27469 | 1.86715 | 0.281986 | 604 |
| tetouan_power | 40% | random | 1/1 | 1 | 1 | 0.0880796 | 0.14663 | 7.0995 | 0.133892 | 460 |
| tetouan_power | 40% | jar_full | 1/1 | 1 | 1 | 0.199647 | 0.33236 | 23.9907 | 0.43564 | 460 |
| tetouan_power | 40% | jar_full_complementary | 1/1 | 1 | 1 | 0.129994 | 0.216406 | 10.3515 | 0.199572 | 460 |
| tetouan_power | 40% | asts_jar | 1/1 | 1 | 1 | 0.074227 | 0.123569 | 5.19498 | 0.0979743 | 460 |
| tetouan_power | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.0833023 | 0.138677 | 6.27083 | 0.129001 | 460 |
| tetouan_power | 40% | asts_jar_feedback | 1/1 | 1 | 1 | 0.0983767 | 0.163772 | 7.19476 | 0.127975 | 460 |
| tetouan_power | 40% | asts_jar_feedback_planned | 1/1 | 1 | 1 | 0.0907738 | 0.151115 | 6.85628 | 0.129305 | 460 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 1/1 | 1 | 1 | 0.0813229 | 0.135382 | 5.13425 | 0.106069 | 460 |

## 相对 Random 的配对差值

差值 = 策略 − Random；负误差差值表示策略更好。胜/平/负按源记录内选择种子平均后判断，不是按单个选择种子计票。数值平局容差为 1e-10 + 1e-8 × 两个值绝对值的较大者。

| 数据集 | 预算 | 策略 | 指标 | 配对源数 | 平均差值 | 胜/平/负 |
|---|---:|---|---|---:|---:|---:|
| har | 40% | jar_full | fixed_nmae | 1 | 0.0040394 | 0/0/1 |
| har | 40% | jar_full | remaining_nmae | 1 | 0.00671485 | 0/0/1 |
| har | 40% | jar_full | rho | 1 | 0.146978 | 0/0/1 |
| har | 40% | jar_full | max_group_loss | 1 | 0.000812705 | 0/0/1 |
| har | 40% | jar_full_complementary | fixed_nmae | 1 | 0.00291265 | 0/0/1 |
| har | 40% | jar_full_complementary | remaining_nmae | 1 | 0.0048418 | 0/0/1 |
| har | 40% | jar_full_complementary | rho | 1 | 0.00288089 | 0/0/1 |
| har | 40% | jar_full_complementary | max_group_loss | 1 | 0.00249656 | 0/0/1 |
| har | 40% | asts_jar | fixed_nmae | 1 | -0.000460153 | 1/0/0 |
| har | 40% | asts_jar | remaining_nmae | 1 | -0.00076493 | 1/0/0 |
| har | 40% | asts_jar | rho | 1 | 0.00555147 | 0/0/1 |
| har | 40% | asts_jar | max_group_loss | 1 | -0.00185852 | 1/0/0 |
| har | 40% | asts_jar_planned | fixed_nmae | 1 | 0.00161398 | 0/0/1 |
| har | 40% | asts_jar_planned | remaining_nmae | 1 | 0.00268298 | 0/0/1 |
| har | 40% | asts_jar_planned | rho | 1 | 0.175396 | 0/0/1 |
| har | 40% | asts_jar_planned | max_group_loss | 1 | 0.00354868 | 0/0/1 |
| har | 40% | asts_jar_feedback | fixed_nmae | 1 | -0.00172732 | 1/0/0 |
| har | 40% | asts_jar_feedback | remaining_nmae | 1 | -0.0028714 | 1/0/0 |
| har | 40% | asts_jar_feedback | rho | 1 | -0.0401261 | 1/0/0 |
| har | 40% | asts_jar_feedback | max_group_loss | 1 | -0.00447413 | 1/0/0 |
| har | 40% | asts_jar_feedback_planned | fixed_nmae | 1 | -0.000222519 | 1/0/0 |
| har | 40% | asts_jar_feedback_planned | remaining_nmae | 1 | -0.000369902 | 1/0/0 |
| har | 40% | asts_jar_feedback_planned | rho | 1 | -0.0669768 | 1/0/0 |
| har | 40% | asts_jar_feedback_planned | max_group_loss | 1 | -0.00244233 | 1/0/0 |
| har | 40% | asts_jar_feedback_complementary | fixed_nmae | 1 | -2.55207e-05 | 1/0/0 |
| har | 40% | asts_jar_feedback_complementary | remaining_nmae | 1 | -4.2424e-05 | 1/0/0 |
| har | 40% | asts_jar_feedback_complementary | rho | 1 | -0.0243893 | 1/0/0 |
| har | 40% | asts_jar_feedback_complementary | max_group_loss | 1 | -0.000524794 | 1/0/0 |
| metro_traffic | 40% | jar_full | fixed_nmae | 1 | 0.0113509 | 0/0/1 |
| metro_traffic | 40% | jar_full | remaining_nmae | 1 | 0.0189182 | 0/0/1 |
| metro_traffic | 40% | jar_full | rho | 1 | 1013.51 | 0/0/1 |
| metro_traffic | 40% | jar_full | max_group_loss | 1 | 0.0654051 | 0/0/1 |
| metro_traffic | 40% | jar_full_complementary | fixed_nmae | 1 | 0.0127214 | 0/0/1 |
| metro_traffic | 40% | jar_full_complementary | remaining_nmae | 1 | 0.0212024 | 0/0/1 |
| metro_traffic | 40% | jar_full_complementary | rho | 1 | 99.83 | 0/0/1 |
| metro_traffic | 40% | jar_full_complementary | max_group_loss | 1 | 0.0272068 | 0/0/1 |
| metro_traffic | 40% | asts_jar | fixed_nmae | 1 | -0.0170642 | 1/0/0 |
| metro_traffic | 40% | asts_jar | remaining_nmae | 1 | -0.0284404 | 1/0/0 |
| metro_traffic | 40% | asts_jar | rho | 1 | 1059.24 | 0/0/1 |
| metro_traffic | 40% | asts_jar | max_group_loss | 1 | -0.0876956 | 1/0/0 |
| metro_traffic | 40% | asts_jar_planned | fixed_nmae | 1 | 0.00421486 | 0/0/1 |
| metro_traffic | 40% | asts_jar_planned | remaining_nmae | 1 | 0.00702476 | 0/0/1 |
| metro_traffic | 40% | asts_jar_planned | rho | 1 | 49.6969 | 0/0/1 |
| metro_traffic | 40% | asts_jar_planned | max_group_loss | 1 | 0.0307907 | 0/0/1 |
| metro_traffic | 40% | asts_jar_feedback | fixed_nmae | 1 | -0.0404602 | 1/0/0 |
| metro_traffic | 40% | asts_jar_feedback | remaining_nmae | 1 | -0.0674337 | 1/0/0 |
| metro_traffic | 40% | asts_jar_feedback | rho | 1 | 4547.19 | 0/0/1 |
| metro_traffic | 40% | asts_jar_feedback | max_group_loss | 1 | -0.132361 | 1/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | fixed_nmae | 1 | -0.0229196 | 1/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | remaining_nmae | 1 | -0.0381993 | 1/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | rho | 1 | 1733.02 | 0/0/1 |
| metro_traffic | 40% | asts_jar_feedback_planned | max_group_loss | 1 | -0.119848 | 1/0/0 |
| metro_traffic | 40% | asts_jar_feedback_complementary | fixed_nmae | 1 | 0.023023 | 0/0/1 |
| metro_traffic | 40% | asts_jar_feedback_complementary | remaining_nmae | 1 | 0.0383716 | 0/0/1 |
| metro_traffic | 40% | asts_jar_feedback_complementary | rho | 1 | 1177.38 | 0/0/1 |
| metro_traffic | 40% | asts_jar_feedback_complementary | max_group_loss | 1 | 0.101957 | 0/0/1 |
| movement_rss | 40% | jar_full | fixed_nmae | 1 | -0.00288107 | 1/0/0 |
| movement_rss | 40% | jar_full | remaining_nmae | 1 | -0.00480179 | 1/0/0 |
| movement_rss | 40% | jar_full | rho | 1 | -0.589715 | 1/0/0 |
| movement_rss | 40% | jar_full | max_group_loss | 1 | -0.00707322 | 1/0/0 |
| movement_rss | 40% | jar_full_complementary | fixed_nmae | 1 | -0.0283698 | 1/0/0 |
| movement_rss | 40% | jar_full_complementary | remaining_nmae | 1 | -0.047283 | 1/0/0 |
| movement_rss | 40% | jar_full_complementary | rho | 1 | -0.460599 | 1/0/0 |
| movement_rss | 40% | jar_full_complementary | max_group_loss | 1 | -0.0127265 | 1/0/0 |
| movement_rss | 40% | asts_jar | fixed_nmae | 1 | 0.0990897 | 0/0/1 |
| movement_rss | 40% | asts_jar | remaining_nmae | 1 | 0.16515 | 0/0/1 |
| movement_rss | 40% | asts_jar | rho | 1 | 1.19148 | 0/0/1 |
| movement_rss | 40% | asts_jar | max_group_loss | 1 | 0.273145 | 0/0/1 |
| movement_rss | 40% | asts_jar_planned | fixed_nmae | 1 | 0.00181324 | 0/0/1 |
| movement_rss | 40% | asts_jar_planned | remaining_nmae | 1 | 0.00302206 | 0/0/1 |
| movement_rss | 40% | asts_jar_planned | rho | 1 | -0.265825 | 1/0/0 |
| movement_rss | 40% | asts_jar_planned | max_group_loss | 1 | 0.0426707 | 0/0/1 |
| movement_rss | 40% | asts_jar_feedback | fixed_nmae | 1 | 0.0805538 | 0/0/1 |
| movement_rss | 40% | asts_jar_feedback | remaining_nmae | 1 | 0.134256 | 0/0/1 |
| movement_rss | 40% | asts_jar_feedback | rho | 1 | 0.932911 | 0/0/1 |
| movement_rss | 40% | asts_jar_feedback | max_group_loss | 1 | 0.231398 | 0/0/1 |
| movement_rss | 40% | asts_jar_feedback_planned | fixed_nmae | 1 | 0.00742189 | 0/0/1 |
| movement_rss | 40% | asts_jar_feedback_planned | remaining_nmae | 1 | 0.0123698 | 0/0/1 |
| movement_rss | 40% | asts_jar_feedback_planned | rho | 1 | -0.429628 | 1/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | max_group_loss | 1 | -0.0354104 | 1/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | fixed_nmae | 1 | -0.0119474 | 1/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | remaining_nmae | 1 | -0.0199124 | 1/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | rho | 1 | -0.583179 | 1/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | max_group_loss | 1 | -0.0265012 | 1/0/0 |
| occupancy_detection | 40% | jar_full | fixed_nmae | 1 | 0.00297556 | 0/0/1 |
| occupancy_detection | 40% | jar_full | remaining_nmae | 1 | 0.00494638 | 0/0/1 |
| occupancy_detection | 40% | jar_full | rho | 1 | -0.0397407 | 1/0/0 |
| occupancy_detection | 40% | jar_full | max_group_loss | 1 | -0.000286838 | 1/0/0 |
| occupancy_detection | 40% | jar_full_complementary | fixed_nmae | 1 | 0.000444209 | 0/0/1 |
| occupancy_detection | 40% | jar_full_complementary | remaining_nmae | 1 | 0.000738425 | 0/0/1 |
| occupancy_detection | 40% | jar_full_complementary | rho | 1 | -0.881234 | 1/0/0 |
| occupancy_detection | 40% | jar_full_complementary | max_group_loss | 1 | -0.00536405 | 1/0/0 |
| occupancy_detection | 40% | asts_jar | fixed_nmae | 1 | -4.01574e-05 | 1/0/0 |
| occupancy_detection | 40% | asts_jar | remaining_nmae | 1 | -6.67551e-05 | 1/0/0 |
| occupancy_detection | 40% | asts_jar | rho | 1 | 0.527064 | 0/0/1 |
| occupancy_detection | 40% | asts_jar | max_group_loss | 1 | 0.00380421 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_planned | fixed_nmae | 1 | 0.000619407 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_planned | remaining_nmae | 1 | 0.00102966 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_planned | rho | 1 | 0.410623 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_planned | max_group_loss | 1 | 0.00296377 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | fixed_nmae | 1 | 0.00370267 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | remaining_nmae | 1 | 0.00615508 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | rho | 1 | 3.33588 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | max_group_loss | 1 | 0.0240775 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | fixed_nmae | 1 | 0.00114676 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | remaining_nmae | 1 | 0.00190631 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | rho | 1 | 0.739965 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | max_group_loss | 1 | 0.00534088 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | fixed_nmae | 1 | -0.000425872 | 1/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | remaining_nmae | 1 | -0.000707943 | 1/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | rho | 1 | 0.36851 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | max_group_loss | 1 | 0.00265981 | 0/0/1 |
| room_occupancy | 40% | jar_full | fixed_nmae | 1 | 0.0362439 | 0/0/1 |
| room_occupancy | 40% | jar_full | remaining_nmae | 1 | 0.0604065 | 0/0/1 |
| room_occupancy | 40% | jar_full | rho | 1 | -11758.8 | 1/0/0 |
| room_occupancy | 40% | jar_full | max_group_loss | 1 | 0.0929062 | 0/0/1 |
| room_occupancy | 40% | jar_full_complementary | fixed_nmae | 1 | 0.0169278 | 0/0/1 |
| room_occupancy | 40% | jar_full_complementary | remaining_nmae | 1 | 0.0282131 | 0/0/1 |
| room_occupancy | 40% | jar_full_complementary | rho | 1 | -8216.5 | 1/0/0 |
| room_occupancy | 40% | jar_full_complementary | max_group_loss | 1 | 0.0613861 | 0/0/1 |
| room_occupancy | 40% | asts_jar | fixed_nmae | 1 | 0.00092443 | 0/0/1 |
| room_occupancy | 40% | asts_jar | remaining_nmae | 1 | 0.00154072 | 0/0/1 |
| room_occupancy | 40% | asts_jar | rho | 1 | -2954.08 | 1/0/0 |
| room_occupancy | 40% | asts_jar | max_group_loss | 1 | 0.00310171 | 0/0/1 |
| room_occupancy | 40% | asts_jar_planned | fixed_nmae | 1 | 0.00458369 | 0/0/1 |
| room_occupancy | 40% | asts_jar_planned | remaining_nmae | 1 | 0.00763949 | 0/0/1 |
| room_occupancy | 40% | asts_jar_planned | rho | 1 | 6250 | 0/0/1 |
| room_occupancy | 40% | asts_jar_planned | max_group_loss | 1 | 0.0100456 | 0/0/1 |
| room_occupancy | 40% | asts_jar_feedback | fixed_nmae | 1 | -0.00116126 | 1/0/0 |
| room_occupancy | 40% | asts_jar_feedback | remaining_nmae | 1 | -0.00193543 | 1/0/0 |
| room_occupancy | 40% | asts_jar_feedback | rho | 1 | -2901.91 | 1/0/0 |
| room_occupancy | 40% | asts_jar_feedback | max_group_loss | 1 | 0.00101859 | 0/0/1 |
| room_occupancy | 40% | asts_jar_feedback_planned | fixed_nmae | 1 | 0.000190941 | 0/0/1 |
| room_occupancy | 40% | asts_jar_feedback_planned | remaining_nmae | 1 | 0.000318234 | 0/0/1 |
| room_occupancy | 40% | asts_jar_feedback_planned | rho | 1 | 553.447 | 0/0/1 |
| room_occupancy | 40% | asts_jar_feedback_planned | max_group_loss | 1 | 0.00273197 | 0/0/1 |
| room_occupancy | 40% | asts_jar_feedback_complementary | fixed_nmae | 1 | -0.00213258 | 1/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | remaining_nmae | 1 | -0.0035543 | 1/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | rho | 1 | -5665.71 | 1/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | max_group_loss | 1 | 0.00483545 | 0/0/1 |
| seoul_bike | 40% | jar_full | fixed_nmae | 1 | 0.232346 | 0/0/1 |
| seoul_bike | 40% | jar_full | remaining_nmae | 1 | 0.386903 | 0/0/1 |
| seoul_bike | 40% | jar_full | rho | 1 | 3.23762 | 0/0/1 |
| seoul_bike | 40% | jar_full | max_group_loss | 1 | 0.644794 | 0/0/1 |
| seoul_bike | 40% | jar_full_complementary | fixed_nmae | 1 | 0.0310702 | 0/0/1 |
| seoul_bike | 40% | jar_full_complementary | remaining_nmae | 1 | 0.0517381 | 0/0/1 |
| seoul_bike | 40% | jar_full_complementary | rho | 1 | 2.04117 | 0/0/1 |
| seoul_bike | 40% | jar_full_complementary | max_group_loss | 1 | 0.055306 | 0/0/1 |
| seoul_bike | 40% | asts_jar | fixed_nmae | 1 | -0.00393758 | 1/0/0 |
| seoul_bike | 40% | asts_jar | remaining_nmae | 1 | -0.00655685 | 1/0/0 |
| seoul_bike | 40% | asts_jar | rho | 1 | 0.645517 | 0/0/1 |
| seoul_bike | 40% | asts_jar | max_group_loss | 1 | -0.0474116 | 1/0/0 |
| seoul_bike | 40% | asts_jar_planned | fixed_nmae | 1 | 0.0088944 | 0/0/1 |
| seoul_bike | 40% | asts_jar_planned | remaining_nmae | 1 | 0.0148109 | 0/0/1 |
| seoul_bike | 40% | asts_jar_planned | rho | 1 | 0.355146 | 0/0/1 |
| seoul_bike | 40% | asts_jar_planned | max_group_loss | 1 | 0.035315 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback | fixed_nmae | 1 | 0.12044 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback | remaining_nmae | 1 | 0.200557 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback | rho | 1 | 3.70956 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback | max_group_loss | 1 | 0.199567 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_planned | fixed_nmae | 1 | 0.00694393 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_planned | remaining_nmae | 1 | 0.011563 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_planned | rho | 1 | 0.399704 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_planned | max_group_loss | 1 | 0.0273181 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_complementary | fixed_nmae | 1 | 0.0352923 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_complementary | remaining_nmae | 1 | 0.0587686 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_complementary | rho | 1 | 0.504487 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_complementary | max_group_loss | 1 | 0.0662377 | 0/0/1 |
| tetouan_power | 40% | jar_full | fixed_nmae | 1 | 0.111568 | 0/0/1 |
| tetouan_power | 40% | jar_full | remaining_nmae | 1 | 0.185731 | 0/0/1 |
| tetouan_power | 40% | jar_full | rho | 1 | 16.8912 | 0/0/1 |
| tetouan_power | 40% | jar_full | max_group_loss | 1 | 0.301748 | 0/0/1 |
| tetouan_power | 40% | jar_full_complementary | fixed_nmae | 1 | 0.0419145 | 0/0/1 |
| tetouan_power | 40% | jar_full_complementary | remaining_nmae | 1 | 0.0697768 | 0/0/1 |
| tetouan_power | 40% | jar_full_complementary | rho | 1 | 3.25203 | 0/0/1 |
| tetouan_power | 40% | jar_full_complementary | max_group_loss | 1 | 0.0656793 | 0/0/1 |
| tetouan_power | 40% | asts_jar | fixed_nmae | 1 | -0.0138526 | 1/0/0 |
| tetouan_power | 40% | asts_jar | remaining_nmae | 1 | -0.0230609 | 1/0/0 |
| tetouan_power | 40% | asts_jar | rho | 1 | -1.90452 | 1/0/0 |
| tetouan_power | 40% | asts_jar | max_group_loss | 1 | -0.0359181 | 1/0/0 |
| tetouan_power | 40% | asts_jar_planned | fixed_nmae | 1 | -0.00477726 | 1/0/0 |
| tetouan_power | 40% | asts_jar_planned | remaining_nmae | 1 | -0.0079529 | 1/0/0 |
| tetouan_power | 40% | asts_jar_planned | rho | 1 | -0.828668 | 1/0/0 |
| tetouan_power | 40% | asts_jar_planned | max_group_loss | 1 | -0.00489119 | 1/0/0 |
| tetouan_power | 40% | asts_jar_feedback | fixed_nmae | 1 | 0.0102971 | 0/0/1 |
| tetouan_power | 40% | asts_jar_feedback | remaining_nmae | 1 | 0.017142 | 0/0/1 |
| tetouan_power | 40% | asts_jar_feedback | rho | 1 | 0.0952583 | 0/0/1 |
| tetouan_power | 40% | asts_jar_feedback | max_group_loss | 1 | -0.00591723 | 1/0/0 |
| tetouan_power | 40% | asts_jar_feedback_planned | fixed_nmae | 1 | 0.0026942 | 0/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | remaining_nmae | 1 | 0.00448514 | 0/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | rho | 1 | -0.243216 | 1/0/0 |
| tetouan_power | 40% | asts_jar_feedback_planned | max_group_loss | 1 | -0.00458691 | 1/0/0 |
| tetouan_power | 40% | asts_jar_feedback_complementary | fixed_nmae | 1 | -0.00675665 | 1/0/0 |
| tetouan_power | 40% | asts_jar_feedback_complementary | remaining_nmae | 1 | -0.0112481 | 1/0/0 |
| tetouan_power | 40% | asts_jar_feedback_complementary | rho | 1 | -1.96525 | 1/0/0 |
| tetouan_power | 40% | asts_jar_feedback_complementary | max_group_loss | 1 | -0.0278235 | 1/0/0 |

## 购买本身与重建更新的贡献

逐次购买的精确分解：初始 NMAE − 最终 NMAE = 新购位置的旧误差移除量 + 仍未购位置的误差改善量。两项使用同一个全表分母，并沿轨迹求和。前者是实测值回填直接消除的误差，后者可为负，表示重建更新损害了尚未购买部分。它们描述当前解码器下的实际轨迹；不能单独证明过拟合或因果机制。

| 数据集 | 预算 | 策略 | 初始 NMAE | 直接消除 | 未购部分改善 | 总改善 | 直接消除差值 vs Random | 未购改善差值 vs Random |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| har | 40% | random | 0.292897 | 0.043842 | 0.23257 | 0.276411 | — | — |
| har | 40% | jar_full | 0.292897 | 0.0471417 | 0.22523 | 0.272372 | 0.00329971 | -0.00733911 |
| har | 40% | jar_full_complementary | 0.292897 | 0.0482669 | 0.225232 | 0.273499 | 0.00442494 | -0.00733759 |
| har | 40% | asts_jar | 0.292897 | 0.0448897 | 0.231982 | 0.276872 | 0.00104773 | -0.000587578 |
| har | 40% | asts_jar_planned | 0.292897 | 0.0412983 | 0.233499 | 0.274797 | -0.00254368 | 0.0009297 |
| har | 40% | asts_jar_feedback | 0.292897 | 0.0456887 | 0.23245 | 0.278139 | 0.00184674 | -0.000119416 |
| har | 40% | asts_jar_feedback_planned | 0.292897 | 0.0422089 | 0.234425 | 0.276634 | -0.00163306 | 0.00185558 |
| har | 40% | asts_jar_feedback_complementary | 0.292897 | 0.0431311 | 0.233306 | 0.276437 | -0.000710864 | 0.000736385 |
| metro_traffic | 40% | random | 0.349451 | 0.0920499 | 0.177267 | 0.269317 | — | — |
| metro_traffic | 40% | jar_full | 0.349451 | 0.111237 | 0.146729 | 0.257966 | 0.0191872 | -0.0305382 |
| metro_traffic | 40% | jar_full_complementary | 0.349451 | 0.0860385 | 0.170557 | 0.256595 | -0.00601136 | -0.00671005 |
| metro_traffic | 40% | asts_jar | 0.349451 | 0.144697 | 0.141684 | 0.286381 | 0.0526473 | -0.0355831 |
| metro_traffic | 40% | asts_jar_planned | 0.349451 | 0.0907019 | 0.1744 | 0.265102 | -0.00134798 | -0.00286687 |
| metro_traffic | 40% | asts_jar_feedback | 0.349451 | 0.196347 | 0.11343 | 0.309777 | 0.104297 | -0.0638365 |
| metro_traffic | 40% | asts_jar_feedback_planned | 0.349451 | 0.13197 | 0.160267 | 0.292236 | 0.0399198 | -0.0170002 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 0.349451 | 0.0887332 | 0.15756 | 0.246294 | -0.00331664 | -0.0197063 |
| movement_rss | 40% | random | 0.702245 | 0.201637 | 0.246976 | 0.448613 | — | — |
| movement_rss | 40% | jar_full | 0.702245 | 0.195686 | 0.255808 | 0.451494 | -0.00595162 | 0.00883269 |
| movement_rss | 40% | jar_full_complementary | 0.702245 | 0.237419 | 0.239564 | 0.476983 | 0.0357811 | -0.00741132 |
| movement_rss | 40% | asts_jar | 0.702245 | 0.172333 | 0.177191 | 0.349523 | -0.0293049 | -0.0697848 |
| movement_rss | 40% | asts_jar_planned | 0.702245 | 0.198119 | 0.248681 | 0.4468 | -0.00351856 | 0.00170532 |
| movement_rss | 40% | asts_jar_feedback | 0.702245 | 0.173522 | 0.194537 | 0.368059 | -0.0281153 | -0.0524385 |
| movement_rss | 40% | asts_jar_feedback_planned | 0.702245 | 0.176381 | 0.26481 | 0.441191 | -0.0252563 | 0.0178344 |
| movement_rss | 40% | asts_jar_feedback_complementary | 0.702245 | 0.182679 | 0.277882 | 0.460561 | -0.0189584 | 0.0309058 |
| occupancy_detection | 40% | random | 0.191664 | 0.028719 | 0.148496 | 0.177215 | — | — |
| occupancy_detection | 40% | jar_full | 0.191664 | 0.0261775 | 0.148062 | 0.174239 | -0.00254152 | -0.000434035 |
| occupancy_detection | 40% | jar_full_complementary | 0.191664 | 0.0279306 | 0.14884 | 0.17677 | -0.000788431 | 0.000344222 |
| occupancy_detection | 40% | asts_jar | 0.191664 | 0.039307 | 0.137948 | 0.177255 | 0.010588 | -0.0105478 |
| occupancy_detection | 40% | asts_jar_planned | 0.191664 | 0.0426682 | 0.133927 | 0.176595 | 0.0139491 | -0.0145686 |
| occupancy_detection | 40% | asts_jar_feedback | 0.191664 | 0.058732 | 0.11478 | 0.173512 | 0.0300129 | -0.0337156 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 0.191664 | 0.0509267 | 0.125141 | 0.176068 | 0.0222076 | -0.0233544 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 0.191664 | 0.0239151 | 0.153726 | 0.177641 | -0.00480396 | 0.00522984 |
| room_occupancy | 40% | random | 0.518715 | 0.0604554 | 0.438508 | 0.498963 | — | — |
| room_occupancy | 40% | jar_full | 0.518715 | 0.103403 | 0.359316 | 0.462719 | 0.0429481 | -0.0791919 |
| room_occupancy | 40% | jar_full_complementary | 0.518715 | 0.0369564 | 0.445079 | 0.482035 | -0.023499 | 0.00657118 |
| room_occupancy | 40% | asts_jar | 0.518715 | 0.0818971 | 0.416142 | 0.498039 | 0.0214417 | -0.0223662 |
| room_occupancy | 40% | asts_jar_planned | 0.518715 | 0.0811745 | 0.413205 | 0.494379 | 0.0207192 | -0.0253029 |
| room_occupancy | 40% | asts_jar_feedback | 0.518715 | 0.0793504 | 0.420774 | 0.500124 | 0.018895 | -0.0177338 |
| room_occupancy | 40% | asts_jar_feedback_planned | 0.518715 | 0.0813812 | 0.417391 | 0.498772 | 0.0209258 | -0.0211168 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 0.518715 | 0.0371236 | 0.463972 | 0.501096 | -0.0233318 | 0.0254644 |
| seoul_bike | 40% | random | 0.718741 | 0.153287 | 0.435787 | 0.589074 | — | — |
| seoul_bike | 40% | jar_full | 0.718741 | 0.212705 | 0.144022 | 0.356728 | 0.0594181 | -0.291764 |
| seoul_bike | 40% | jar_full_complementary | 0.718741 | 0.153454 | 0.40455 | 0.558004 | 0.000166246 | -0.0312365 |
| seoul_bike | 40% | asts_jar | 0.718741 | 0.199857 | 0.393155 | 0.593012 | 0.0465696 | -0.042632 |
| seoul_bike | 40% | asts_jar_planned | 0.718741 | 0.172905 | 0.407274 | 0.58018 | 0.0196177 | -0.0285121 |
| seoul_bike | 40% | asts_jar_feedback | 0.718741 | 0.18425 | 0.284383 | 0.468634 | 0.0309627 | -0.151403 |
| seoul_bike | 40% | asts_jar_feedback_planned | 0.718741 | 0.16306 | 0.41907 | 0.58213 | 0.00977265 | -0.0167166 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 0.718741 | 0.132764 | 0.421018 | 0.553782 | -0.0205237 | -0.0147685 |
| tetouan_power | 40% | random | 0.566688 | 0.109651 | 0.368958 | 0.478609 | — | — |
| tetouan_power | 40% | jar_full | 0.566688 | 0.299462 | 0.0675793 | 0.367041 | 0.189811 | -0.301379 |
| tetouan_power | 40% | jar_full_complementary | 0.566688 | 0.188478 | 0.248216 | 0.436694 | 0.0788274 | -0.120742 |
| tetouan_power | 40% | asts_jar | 0.566688 | 0.181001 | 0.311461 | 0.492461 | 0.0713499 | -0.0574973 |
| tetouan_power | 40% | asts_jar_planned | 0.566688 | 0.140797 | 0.342589 | 0.483386 | 0.031146 | -0.0263687 |
| tetouan_power | 40% | asts_jar_feedback | 0.566688 | 0.207719 | 0.260593 | 0.468311 | 0.0980681 | -0.108365 |
| tetouan_power | 40% | asts_jar_feedback_planned | 0.566688 | 0.132308 | 0.343606 | 0.475914 | 0.0226574 | -0.0253516 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 0.566688 | 0.129135 | 0.35623 | 0.485365 | 0.0194841 | -0.0127275 |

## 缺失模式与覆盖

列覆盖差是各列已购比例的最大值减最小值；空间 HHI 是按归一化坐标划为 4×4 格后，各格已购单元占比的平方和（空集为零）。它们用于描述购买是否集中，没有普适的最佳值。按组覆盖比例保存在 source_means.csv/summary.json。

| 数据集 | 预算 | 策略 | 已购条目比例 | 已购单元比例 | 列覆盖差 | 空间 HHI |
|---|---:|---|---:|---:|---:|---:|
| har | 40% | random | 0.398438 | 0.398438 | 0 | 0.252595 |
| har | 40% | jar_full | 0.398438 | 0.398438 | 0 | 0.281815 |
| har | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0 | 0.281815 |
| har | 40% | asts_jar | 0.398438 | 0.398438 | 0 | 0.254902 |
| har | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0 | 0.261822 |
| har | 40% | asts_jar_feedback | 0.398438 | 0.398438 | 0 | 0.251057 |
| har | 40% | asts_jar_feedback_planned | 0.398438 | 0.398438 | 0 | 0.251826 |
| har | 40% | asts_jar_feedback_complementary | 0.398438 | 0.398438 | 0 | 0.255671 |
| metro_traffic | 40% | random | 0.4 | 0.4 | 0.0654762 | 0.0706491 |
| metro_traffic | 40% | jar_full | 0.4 | 0.4 | 0.345238 | 0.0878153 |
| metro_traffic | 40% | jar_full_complementary | 0.4 | 0.4 | 0.214286 | 0.0688067 |
| metro_traffic | 40% | asts_jar | 0.4 | 0.4 | 0.434524 | 0.101757 |
| metro_traffic | 40% | asts_jar_planned | 0.4 | 0.4 | 0.178571 | 0.0811012 |
| metro_traffic | 40% | asts_jar_feedback | 0.4 | 0.4 | 1 | 0.193399 |
| metro_traffic | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0.607143 | 0.127941 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0.5 | 0.116408 |
| movement_rss | 40% | random | 0.4 | 0.4 | 0 | 0.289256 |
| movement_rss | 40% | jar_full | 0.4 | 0.4 | 0 | 0.285124 |
| movement_rss | 40% | jar_full_complementary | 0.4 | 0.4 | 0 | 0.371901 |
| movement_rss | 40% | asts_jar | 0.4 | 0.4 | 0 | 0.466942 |
| movement_rss | 40% | asts_jar_planned | 0.4 | 0.4 | 0 | 0.285124 |
| movement_rss | 40% | asts_jar_feedback | 0.4 | 0.4 | 0 | 0.466942 |
| movement_rss | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0 | 0.268595 |
| movement_rss | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0 | 0.322314 |
| occupancy_detection | 40% | random | 0.398438 | 0.398438 | 0.0703125 | 0.0663687 |
| occupancy_detection | 40% | jar_full | 0.398438 | 0.398438 | 0.296875 | 0.0856401 |
| occupancy_detection | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0.28125 | 0.0857843 |
| occupancy_detection | 40% | asts_jar | 0.398438 | 0.398438 | 0.1875 | 0.0643983 |
| occupancy_detection | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0.0859375 | 0.0728085 |
| occupancy_detection | 40% | asts_jar_feedback | 0.398438 | 0.398438 | 0.78125 | 0.101307 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 0.398438 | 0.398438 | 0.179688 | 0.0804498 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 0.398438 | 0.398438 | 0.0625 | 0.0655998 |
| room_occupancy | 40% | random | 0.4 | 0.4 | 0.1875 | 0.0679796 |
| room_occupancy | 40% | jar_full | 0.4 | 0.4 | 1 | 0.103353 |
| room_occupancy | 40% | jar_full_complementary | 0.4 | 0.4 | 1 | 0.0844727 |
| room_occupancy | 40% | asts_jar | 0.4 | 0.4 | 0.6875 | 0.0665148 |
| room_occupancy | 40% | asts_jar_planned | 0.4 | 0.4 | 0.53125 | 0.0801866 |
| room_occupancy | 40% | asts_jar_feedback | 0.4 | 0.4 | 0.5625 | 0.0826823 |
| room_occupancy | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0.46875 | 0.0736762 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0.3125 | 0.0700955 |
| seoul_bike | 40% | random | 0.399471 | 0.399471 | 0.125 | 0.0644106 |
| seoul_bike | 40% | jar_full | 0.399471 | 0.399471 | 0.946429 | 0.114726 |
| seoul_bike | 40% | jar_full_complementary | 0.399471 | 0.399471 | 0.625 | 0.0851004 |
| seoul_bike | 40% | asts_jar | 0.399471 | 0.399471 | 0.571429 | 0.0662964 |
| seoul_bike | 40% | asts_jar_planned | 0.399471 | 0.399471 | 0.107143 | 0.0677108 |
| seoul_bike | 40% | asts_jar_feedback | 0.399471 | 0.399471 | 1 | 0.069054 |
| seoul_bike | 40% | asts_jar_feedback_planned | 0.399471 | 0.399471 | 0.244048 | 0.0655399 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 0.399471 | 0.399471 | 0.285714 | 0.0711263 |
| tetouan_power | 40% | random | 0.399306 | 0.399306 | 0.131944 | 0.0642344 |
| tetouan_power | 40% | jar_full | 0.399306 | 0.399306 | 0.597222 | 0.0803592 |
| tetouan_power | 40% | jar_full_complementary | 0.399306 | 0.399306 | 0.694444 | 0.0959924 |
| tetouan_power | 40% | asts_jar | 0.399306 | 0.399306 | 0.25 | 0.0643573 |
| tetouan_power | 40% | asts_jar_planned | 0.399306 | 0.399306 | 0.166667 | 0.0730813 |
| tetouan_power | 40% | asts_jar_feedback | 0.399306 | 0.399306 | 0.875 | 0.0742344 |
| tetouan_power | 40% | asts_jar_feedback_planned | 0.399306 | 0.399306 | 0.354167 | 0.0690832 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 0.399306 | 0.399306 | 0.326389 | 0.0672495 |

## 缺失、失败与面板排除

排除的源记录-预算组合：0。完整主表条件于这些结果可用；故障原因和原始已完成证据保留，不能据此挑选有利源记录。

| 数据集 | 源记录 | 预算 | 不完整策略×种子 / 计划 |
|---|---|---:|---:|

| 数据集 | 源记录 | 种子 | 预算 | 策略 | 状态 | 原因 |
|---|---|---:|---:|---|---|---|
