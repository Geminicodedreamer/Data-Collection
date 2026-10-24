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
| har | 40% | random | 1/1 | 1 | 1 | 0.0165701 | 0.0275451 | 0.438276 | 0.0262281 | 51 |
| har | 40% | jar_full | 1/1 | 1 | 1 | 0.0231972 | 0.0385616 | 0.540642 | 0.0323647 | 51 |
| har | 40% | jar_full_complementary | 1/1 | 1 | 1 | 0.0207954 | 0.0345689 | 0.545308 | 0.0293654 | 51 |
| har | 40% | asts_jar | 1/1 | 1 | 1 | 0.0161012 | 0.0267656 | 0.440232 | 0.024368 | 51 |
| har | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.0164752 | 0.0273873 | 0.423641 | 0.0248161 | 51 |
| har | 40% | asts_jar_feedback | 1/1 | 1 | 1 | 0.0148039 | 0.0246091 | 0.398077 | 0.0217993 | 51 |
| har | 40% | asts_jar_feedback_planned | 1/1 | 1 | 1 | 0.0163518 | 0.0271823 | 0.372226 | 0.0254306 | 51 |
| har | 40% | asts_jar_feedback_complementary | 1/1 | 1 | 1 | 0.0164198 | 0.0272952 | 0.411891 | 0.0256671 | 51 |
| metro_traffic | 40% | random | 1/1 | 1 | 1 | 0.080284 | 0.133807 | 1566.8 | 0.209405 | 336 |
| metro_traffic | 40% | jar_full | 1/1 | 1 | 1 | 0.151242 | 0.252069 | 5.81658 | 0.390964 | 336 |
| metro_traffic | 40% | jar_full_complementary | 1/1 | 1 | 1 | 0.168013 | 0.280022 | 4.95406 | 0.483067 | 336 |
| metro_traffic | 40% | asts_jar | 1/1 | 1 | 1 | 0.0628945 | 0.104824 | 2033.44 | 0.121164 | 336 |
| metro_traffic | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.0955916 | 0.159319 | 1390.83 | 0.265828 | 336 |
| metro_traffic | 40% | asts_jar_feedback | 1/1 | 1 | 1 | 0.0388443 | 0.0647404 | 3535.52 | 0.0761024 | 336 |
| metro_traffic | 40% | asts_jar_feedback_planned | 1/1 | 1 | 1 | 0.0794076 | 0.132346 | 1902.58 | 0.168231 | 336 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 1/1 | 1 | 1 | 0.103319 | 0.172199 | 1852.27 | 0.312145 | 336 |
| movement_rss | 40% | random | 1/1 | 1 | 1 | 0.25369 | 0.422817 | 2.34962 | 0.356738 | 22 |
| movement_rss | 40% | jar_full | 1/1 | 1 | 1 | 0.242797 | 0.404661 | 1.73018 | 0.341088 | 22 |
| movement_rss | 40% | jar_full_complementary | 1/1 | 1 | 1 | 0.225324 | 0.37554 | 1.88559 | 0.343389 | 22 |
| movement_rss | 40% | asts_jar | 1/1 | 1 | 1 | 0.354 | 0.589999 | 3.55552 | 0.63245 | 22 |
| movement_rss | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.255734 | 0.426224 | 2.08411 | 0.399473 | 22 |
| movement_rss | 40% | asts_jar_feedback | 1/1 | 1 | 1 | 0.335499 | 0.559164 | 3.29868 | 0.590464 | 22 |
| movement_rss | 40% | asts_jar_feedback_planned | 1/1 | 1 | 1 | 0.260988 | 0.43498 | 1.91808 | 0.321318 | 22 |
| movement_rss | 40% | asts_jar_feedback_complementary | 1/1 | 1 | 1 | 0.24186 | 0.403101 | 1.77289 | 0.330638 | 22 |
| occupancy_detection | 40% | random | 1/1 | 1 | 1 | 0.0147585 | 0.0245336 | 3.73727 | 0.0269747 | 204 |
| occupancy_detection | 40% | jar_full | 1/1 | 1 | 1 | 0.0147656 | 0.0245454 | 2.305 | 0.0229512 | 204 |
| occupancy_detection | 40% | jar_full_complementary | 1/1 | 1 | 1 | 0.0174894 | 0.0290733 | 4.41444 | 0.0318623 | 204 |
| occupancy_detection | 40% | asts_jar | 1/1 | 1 | 1 | 0.0145652 | 0.0242123 | 4.22713 | 0.0305103 | 204 |
| occupancy_detection | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.0169479 | 0.0281732 | 4.72499 | 0.0341038 | 204 |
| occupancy_detection | 40% | asts_jar_feedback | 1/1 | 1 | 1 | 0.0181108 | 0.0301063 | 6.96251 | 0.0502536 | 204 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 1/1 | 1 | 1 | 0.0158222 | 0.0263019 | 4.46668 | 0.0322394 | 204 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 1/1 | 1 | 1 | 0.0142902 | 0.0237552 | 4.07047 | 0.0293796 | 204 |
| room_occupancy | 40% | random | 1/1 | 1 | 1 | 0.0204497 | 0.0340829 | 16607.1 | 0.0297135 | 192 |
| room_occupancy | 40% | jar_full | 1/1 | 1 | 1 | 0.0265299 | 0.0442166 | 4975.63 | 0.0523672 | 192 |
| room_occupancy | 40% | jar_full_complementary | 1/1 | 1 | 1 | 0.0357479 | 0.0595798 | 5742.79 | 0.0905588 | 192 |
| room_occupancy | 40% | asts_jar | 1/1 | 1 | 1 | 0.0206882 | 0.0344804 | 12670.8 | 0.0314707 | 192 |
| room_occupancy | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.024164 | 0.0402733 | 22010.7 | 0.0378512 | 192 |
| room_occupancy | 40% | asts_jar_feedback | 1/1 | 1 | 1 | 0.0187347 | 0.0312245 | 13518.5 | 0.0292637 | 192 |
| room_occupancy | 40% | asts_jar_feedback_planned | 1/1 | 1 | 1 | 0.0197391 | 0.0328984 | 16493.1 | 0.0308259 | 192 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 1/1 | 1 | 1 | 0.0181299 | 0.0302165 | 11740.4 | 0.0336171 | 192 |
| seoul_bike | 40% | random | 1/1 | 1 | 1 | 0.130124 | 0.216683 | 1.37706 | 0.215439 | 604 |
| seoul_bike | 40% | jar_full | 1/1 | 1 | 1 | 0.172248 | 0.286827 | 2.7575 | 0.255967 | 604 |
| seoul_bike | 40% | jar_full_complementary | 1/1 | 1 | 1 | 0.170591 | 0.284068 | 1.98691 | 0.371676 | 604 |
| seoul_bike | 40% | asts_jar | 1/1 | 1 | 1 | 0.12543 | 0.208866 | 1.97091 | 0.166887 | 604 |
| seoul_bike | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.138792 | 0.231116 | 1.69886 | 0.249576 | 604 |
| seoul_bike | 40% | asts_jar_feedback | 1/1 | 1 | 1 | 0.252833 | 0.421018 | 5.18852 | 0.424837 | 604 |
| seoul_bike | 40% | asts_jar_feedback_planned | 1/1 | 1 | 1 | 0.138031 | 0.22985 | 1.75283 | 0.244589 | 604 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 1/1 | 1 | 1 | 0.163117 | 0.271622 | 1.83802 | 0.280458 | 604 |
| tetouan_power | 40% | random | 1/1 | 1 | 1 | 0.0915273 | 0.152369 | 7.33129 | 0.138264 | 460 |
| tetouan_power | 40% | jar_full | 1/1 | 1 | 1 | 0.162145 | 0.26993 | 14.3701 | 0.260943 | 460 |
| tetouan_power | 40% | jar_full_complementary | 1/1 | 1 | 1 | 0.117053 | 0.194863 | 7.93618 | 0.20297 | 460 |
| tetouan_power | 40% | asts_jar | 1/1 | 1 | 1 | 0.0777103 | 0.129367 | 5.45268 | 0.102834 | 460 |
| tetouan_power | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.0860589 | 0.143266 | 6.46301 | 0.132955 | 460 |
| tetouan_power | 40% | asts_jar_feedback | 1/1 | 1 | 1 | 0.103382 | 0.172105 | 7.4583 | 0.135433 | 460 |
| tetouan_power | 40% | asts_jar_feedback_planned | 1/1 | 1 | 1 | 0.0946531 | 0.157573 | 7.14902 | 0.134826 | 460 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 1/1 | 1 | 1 | 0.0850557 | 0.141596 | 5.35105 | 0.110696 | 460 |

## 相对 Random 的配对差值

差值 = 策略 − Random；负误差差值表示策略更好。胜/平/负按源记录内选择种子平均后判断，不是按单个选择种子计票。数值平局容差为 1e-10 + 1e-8 × 两个值绝对值的较大者。

| 数据集 | 预算 | 策略 | 指标 | 配对源数 | 平均差值 | 胜/平/负 |
|---|---:|---|---|---:|---:|---:|
| har | 40% | jar_full | fixed_nmae | 1 | 0.0066271 | 0/0/1 |
| har | 40% | jar_full | remaining_nmae | 1 | 0.0110165 | 0/0/1 |
| har | 40% | jar_full | rho | 1 | 0.102365 | 0/0/1 |
| har | 40% | jar_full | max_group_loss | 1 | 0.0061366 | 0/0/1 |
| har | 40% | jar_full_complementary | fixed_nmae | 1 | 0.00422525 | 0/0/1 |
| har | 40% | jar_full_complementary | remaining_nmae | 1 | 0.00702379 | 0/0/1 |
| har | 40% | jar_full_complementary | rho | 1 | 0.107031 | 0/0/1 |
| har | 40% | jar_full_complementary | max_group_loss | 1 | 0.00313729 | 0/0/1 |
| har | 40% | asts_jar | fixed_nmae | 1 | -0.000468903 | 1/0/0 |
| har | 40% | asts_jar | remaining_nmae | 1 | -0.000779475 | 1/0/0 |
| har | 40% | asts_jar | rho | 1 | 0.00195564 | 0/0/1 |
| har | 40% | asts_jar | max_group_loss | 1 | -0.00186013 | 1/0/0 |
| har | 40% | asts_jar_planned | fixed_nmae | 1 | -9.49105e-05 | 1/0/0 |
| har | 40% | asts_jar_planned | remaining_nmae | 1 | -0.000157773 | 1/0/0 |
| har | 40% | asts_jar_planned | rho | 1 | -0.0146355 | 1/0/0 |
| har | 40% | asts_jar_planned | max_group_loss | 1 | -0.00141198 | 1/0/0 |
| har | 40% | asts_jar_feedback | fixed_nmae | 1 | -0.00176619 | 1/0/0 |
| har | 40% | asts_jar_feedback | remaining_nmae | 1 | -0.00293601 | 1/0/0 |
| har | 40% | asts_jar_feedback | rho | 1 | -0.0401991 | 1/0/0 |
| har | 40% | asts_jar_feedback | max_group_loss | 1 | -0.00442883 | 1/0/0 |
| har | 40% | asts_jar_feedback_planned | fixed_nmae | 1 | -0.000218285 | 1/0/0 |
| har | 40% | asts_jar_feedback_planned | remaining_nmae | 1 | -0.000362863 | 1/0/0 |
| har | 40% | asts_jar_feedback_planned | rho | 1 | -0.0660499 | 1/0/0 |
| har | 40% | asts_jar_feedback_planned | max_group_loss | 1 | -0.000797488 | 1/0/0 |
| har | 40% | asts_jar_feedback_complementary | fixed_nmae | 1 | -0.000150333 | 1/0/0 |
| har | 40% | asts_jar_feedback_complementary | remaining_nmae | 1 | -0.000249905 | 1/0/0 |
| har | 40% | asts_jar_feedback_complementary | rho | 1 | -0.0263848 | 1/0/0 |
| har | 40% | asts_jar_feedback_complementary | max_group_loss | 1 | -0.000561044 | 1/0/0 |
| metro_traffic | 40% | jar_full | fixed_nmae | 1 | 0.0709576 | 0/0/1 |
| metro_traffic | 40% | jar_full | remaining_nmae | 1 | 0.118263 | 0/0/1 |
| metro_traffic | 40% | jar_full | rho | 1 | -1560.98 | 1/0/0 |
| metro_traffic | 40% | jar_full | max_group_loss | 1 | 0.181558 | 0/0/1 |
| metro_traffic | 40% | jar_full_complementary | fixed_nmae | 1 | 0.0877291 | 0/0/1 |
| metro_traffic | 40% | jar_full_complementary | remaining_nmae | 1 | 0.146215 | 0/0/1 |
| metro_traffic | 40% | jar_full_complementary | rho | 1 | -1561.84 | 1/0/0 |
| metro_traffic | 40% | jar_full_complementary | max_group_loss | 1 | 0.273662 | 0/0/1 |
| metro_traffic | 40% | asts_jar | fixed_nmae | 1 | -0.0173895 | 1/0/0 |
| metro_traffic | 40% | asts_jar | remaining_nmae | 1 | -0.0289825 | 1/0/0 |
| metro_traffic | 40% | asts_jar | rho | 1 | 466.639 | 0/0/1 |
| metro_traffic | 40% | asts_jar | max_group_loss | 1 | -0.0882412 | 1/0/0 |
| metro_traffic | 40% | asts_jar_planned | fixed_nmae | 1 | 0.0153075 | 0/0/1 |
| metro_traffic | 40% | asts_jar_planned | remaining_nmae | 1 | 0.0255126 | 0/0/1 |
| metro_traffic | 40% | asts_jar_planned | rho | 1 | -175.969 | 1/0/0 |
| metro_traffic | 40% | asts_jar_planned | max_group_loss | 1 | 0.0564229 | 0/0/1 |
| metro_traffic | 40% | asts_jar_feedback | fixed_nmae | 1 | -0.0414398 | 1/0/0 |
| metro_traffic | 40% | asts_jar_feedback | remaining_nmae | 1 | -0.0690663 | 1/0/0 |
| metro_traffic | 40% | asts_jar_feedback | rho | 1 | 1968.72 | 0/0/1 |
| metro_traffic | 40% | asts_jar_feedback | max_group_loss | 1 | -0.133303 | 1/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | fixed_nmae | 1 | -0.000876403 | 1/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | remaining_nmae | 1 | -0.00146067 | 1/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | rho | 1 | 335.787 | 0/0/1 |
| metro_traffic | 40% | asts_jar_feedback_planned | max_group_loss | 1 | -0.0411742 | 1/0/0 |
| metro_traffic | 40% | asts_jar_feedback_complementary | fixed_nmae | 1 | 0.0230355 | 0/0/1 |
| metro_traffic | 40% | asts_jar_feedback_complementary | remaining_nmae | 1 | 0.0383924 | 0/0/1 |
| metro_traffic | 40% | asts_jar_feedback_complementary | rho | 1 | 285.476 | 0/0/1 |
| metro_traffic | 40% | asts_jar_feedback_complementary | max_group_loss | 1 | 0.102739 | 0/0/1 |
| movement_rss | 40% | jar_full | fixed_nmae | 1 | -0.0108932 | 1/0/0 |
| movement_rss | 40% | jar_full | remaining_nmae | 1 | -0.0181554 | 1/0/0 |
| movement_rss | 40% | jar_full | rho | 1 | -0.619448 | 1/0/0 |
| movement_rss | 40% | jar_full | max_group_loss | 1 | -0.0156505 | 1/0/0 |
| movement_rss | 40% | jar_full_complementary | fixed_nmae | 1 | -0.0283662 | 1/0/0 |
| movement_rss | 40% | jar_full_complementary | remaining_nmae | 1 | -0.047277 | 1/0/0 |
| movement_rss | 40% | jar_full_complementary | rho | 1 | -0.464035 | 1/0/0 |
| movement_rss | 40% | jar_full_complementary | max_group_loss | 1 | -0.0133488 | 1/0/0 |
| movement_rss | 40% | asts_jar | fixed_nmae | 1 | 0.10031 | 0/0/1 |
| movement_rss | 40% | asts_jar | remaining_nmae | 1 | 0.167183 | 0/0/1 |
| movement_rss | 40% | asts_jar | rho | 1 | 1.2059 | 0/0/1 |
| movement_rss | 40% | asts_jar | max_group_loss | 1 | 0.275712 | 0/0/1 |
| movement_rss | 40% | asts_jar_planned | fixed_nmae | 1 | 0.00204407 | 0/0/1 |
| movement_rss | 40% | asts_jar_planned | remaining_nmae | 1 | 0.00340678 | 0/0/1 |
| movement_rss | 40% | asts_jar_planned | rho | 1 | -0.265511 | 1/0/0 |
| movement_rss | 40% | asts_jar_planned | max_group_loss | 1 | 0.0427352 | 0/0/1 |
| movement_rss | 40% | asts_jar_feedback | fixed_nmae | 1 | 0.0818085 | 0/0/1 |
| movement_rss | 40% | asts_jar_feedback | remaining_nmae | 1 | 0.136347 | 0/0/1 |
| movement_rss | 40% | asts_jar_feedback | rho | 1 | 0.949055 | 0/0/1 |
| movement_rss | 40% | asts_jar_feedback | max_group_loss | 1 | 0.233725 | 0/0/1 |
| movement_rss | 40% | asts_jar_feedback_planned | fixed_nmae | 1 | 0.00729805 | 0/0/1 |
| movement_rss | 40% | asts_jar_feedback_planned | remaining_nmae | 1 | 0.0121634 | 0/0/1 |
| movement_rss | 40% | asts_jar_feedback_planned | rho | 1 | -0.431541 | 1/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | max_group_loss | 1 | -0.0354204 | 1/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | fixed_nmae | 1 | -0.0118297 | 1/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | remaining_nmae | 1 | -0.0197162 | 1/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | rho | 1 | -0.576739 | 1/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | max_group_loss | 1 | -0.0261008 | 1/0/0 |
| occupancy_detection | 40% | jar_full | fixed_nmae | 1 | 7.14759e-06 | 0/0/1 |
| occupancy_detection | 40% | jar_full | remaining_nmae | 1 | 1.18817e-05 | 0/0/1 |
| occupancy_detection | 40% | jar_full | rho | 1 | -1.43227 | 1/0/0 |
| occupancy_detection | 40% | jar_full | max_group_loss | 1 | -0.00402345 | 1/0/0 |
| occupancy_detection | 40% | jar_full_complementary | fixed_nmae | 1 | 0.00273094 | 0/0/1 |
| occupancy_detection | 40% | jar_full_complementary | remaining_nmae | 1 | 0.00453974 | 0/0/1 |
| occupancy_detection | 40% | jar_full_complementary | rho | 1 | 0.677168 | 0/0/1 |
| occupancy_detection | 40% | jar_full_complementary | max_group_loss | 1 | 0.00488762 | 0/0/1 |
| occupancy_detection | 40% | asts_jar | fixed_nmae | 1 | -0.000193266 | 1/0/0 |
| occupancy_detection | 40% | asts_jar | remaining_nmae | 1 | -0.000321273 | 1/0/0 |
| occupancy_detection | 40% | asts_jar | rho | 1 | 0.489857 | 0/0/1 |
| occupancy_detection | 40% | asts_jar | max_group_loss | 1 | 0.00353566 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_planned | fixed_nmae | 1 | 0.00218948 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_planned | remaining_nmae | 1 | 0.00363965 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_planned | rho | 1 | 0.987722 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_planned | max_group_loss | 1 | 0.00712913 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | fixed_nmae | 1 | 0.00335237 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | remaining_nmae | 1 | 0.00557276 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | rho | 1 | 3.22523 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | max_group_loss | 1 | 0.0232789 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | fixed_nmae | 1 | 0.00106376 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | remaining_nmae | 1 | 0.00176833 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | rho | 1 | 0.729411 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | max_group_loss | 1 | 0.0052647 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | fixed_nmae | 1 | -0.000468231 | 1/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | remaining_nmae | 1 | -0.000778359 | 1/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | rho | 1 | 0.333196 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | max_group_loss | 1 | 0.00240492 | 0/0/1 |
| room_occupancy | 40% | jar_full | fixed_nmae | 1 | 0.0060802 | 0/0/1 |
| room_occupancy | 40% | jar_full | remaining_nmae | 1 | 0.0101337 | 0/0/1 |
| room_occupancy | 40% | jar_full | rho | 1 | -11631.5 | 1/0/0 |
| room_occupancy | 40% | jar_full | max_group_loss | 1 | 0.0226538 | 0/0/1 |
| room_occupancy | 40% | jar_full_complementary | fixed_nmae | 1 | 0.0152982 | 0/0/1 |
| room_occupancy | 40% | jar_full_complementary | remaining_nmae | 1 | 0.0254969 | 0/0/1 |
| room_occupancy | 40% | jar_full_complementary | rho | 1 | -10864.3 | 1/0/0 |
| room_occupancy | 40% | jar_full_complementary | max_group_loss | 1 | 0.0608453 | 0/0/1 |
| room_occupancy | 40% | asts_jar | fixed_nmae | 1 | 0.000238491 | 0/0/1 |
| room_occupancy | 40% | asts_jar | remaining_nmae | 1 | 0.000397485 | 0/0/1 |
| room_occupancy | 40% | asts_jar | rho | 1 | -3936.33 | 1/0/0 |
| room_occupancy | 40% | asts_jar | max_group_loss | 1 | 0.00175724 | 0/0/1 |
| room_occupancy | 40% | asts_jar_planned | fixed_nmae | 1 | 0.00371426 | 0/0/1 |
| room_occupancy | 40% | asts_jar_planned | remaining_nmae | 1 | 0.00619043 | 0/0/1 |
| room_occupancy | 40% | asts_jar_planned | rho | 1 | 5403.58 | 0/0/1 |
| room_occupancy | 40% | asts_jar_planned | max_group_loss | 1 | 0.00813773 | 0/0/1 |
| room_occupancy | 40% | asts_jar_feedback | fixed_nmae | 1 | -0.00171507 | 1/0/0 |
| room_occupancy | 40% | asts_jar_feedback | remaining_nmae | 1 | -0.00285845 | 1/0/0 |
| room_occupancy | 40% | asts_jar_feedback | rho | 1 | -3088.57 | 1/0/0 |
| room_occupancy | 40% | asts_jar_feedback | max_group_loss | 1 | -0.000449731 | 1/0/0 |
| room_occupancy | 40% | asts_jar_feedback_planned | fixed_nmae | 1 | -0.000710678 | 1/0/0 |
| room_occupancy | 40% | asts_jar_feedback_planned | remaining_nmae | 1 | -0.00118446 | 1/0/0 |
| room_occupancy | 40% | asts_jar_feedback_planned | rho | 1 | -114.033 | 1/0/0 |
| room_occupancy | 40% | asts_jar_feedback_planned | max_group_loss | 1 | 0.00111246 | 0/0/1 |
| room_occupancy | 40% | asts_jar_feedback_complementary | fixed_nmae | 1 | -0.00231985 | 1/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | remaining_nmae | 1 | -0.00386642 | 1/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | rho | 1 | -4866.68 | 1/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | max_group_loss | 1 | 0.00390364 | 0/0/1 |
| seoul_bike | 40% | jar_full | fixed_nmae | 1 | 0.0421236 | 0/0/1 |
| seoul_bike | 40% | jar_full | remaining_nmae | 1 | 0.0701442 | 0/0/1 |
| seoul_bike | 40% | jar_full | rho | 1 | 1.38044 | 0/0/1 |
| seoul_bike | 40% | jar_full | max_group_loss | 1 | 0.0405274 | 0/0/1 |
| seoul_bike | 40% | jar_full_complementary | fixed_nmae | 1 | 0.0404666 | 0/0/1 |
| seoul_bike | 40% | jar_full_complementary | remaining_nmae | 1 | 0.0673849 | 0/0/1 |
| seoul_bike | 40% | jar_full_complementary | rho | 1 | 0.609848 | 0/0/1 |
| seoul_bike | 40% | jar_full_complementary | max_group_loss | 1 | 0.156236 | 0/0/1 |
| seoul_bike | 40% | asts_jar | fixed_nmae | 1 | -0.00469404 | 1/0/0 |
| seoul_bike | 40% | asts_jar | remaining_nmae | 1 | -0.0078165 | 1/0/0 |
| seoul_bike | 40% | asts_jar | rho | 1 | 0.593857 | 0/0/1 |
| seoul_bike | 40% | asts_jar | max_group_loss | 1 | -0.0485529 | 1/0/0 |
| seoul_bike | 40% | asts_jar_planned | fixed_nmae | 1 | 0.0086676 | 0/0/1 |
| seoul_bike | 40% | asts_jar_planned | remaining_nmae | 1 | 0.0144333 | 0/0/1 |
| seoul_bike | 40% | asts_jar_planned | rho | 1 | 0.3218 | 0/0/1 |
| seoul_bike | 40% | asts_jar_planned | max_group_loss | 1 | 0.0341365 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback | fixed_nmae | 1 | 0.122709 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback | remaining_nmae | 1 | 0.204335 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback | rho | 1 | 3.81146 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback | max_group_loss | 1 | 0.209398 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_planned | fixed_nmae | 1 | 0.0079072 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_planned | remaining_nmae | 1 | 0.0131671 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_planned | rho | 1 | 0.37577 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_planned | max_group_loss | 1 | 0.0291491 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_complementary | fixed_nmae | 1 | 0.0329929 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_complementary | remaining_nmae | 1 | 0.0549398 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_complementary | rho | 1 | 0.460964 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_complementary | max_group_loss | 1 | 0.0650186 | 0/0/1 |
| tetouan_power | 40% | jar_full | fixed_nmae | 1 | 0.070618 | 0/0/1 |
| tetouan_power | 40% | jar_full | remaining_nmae | 1 | 0.117561 | 0/0/1 |
| tetouan_power | 40% | jar_full | rho | 1 | 7.03883 | 0/0/1 |
| tetouan_power | 40% | jar_full | max_group_loss | 1 | 0.122679 | 0/0/1 |
| tetouan_power | 40% | jar_full_complementary | fixed_nmae | 1 | 0.0255262 | 0/0/1 |
| tetouan_power | 40% | jar_full_complementary | remaining_nmae | 1 | 0.0424944 | 0/0/1 |
| tetouan_power | 40% | jar_full_complementary | rho | 1 | 0.604892 | 0/0/1 |
| tetouan_power | 40% | jar_full_complementary | max_group_loss | 1 | 0.0647058 | 0/0/1 |
| tetouan_power | 40% | asts_jar | fixed_nmae | 1 | -0.013817 | 1/0/0 |
| tetouan_power | 40% | asts_jar | remaining_nmae | 1 | -0.0230017 | 1/0/0 |
| tetouan_power | 40% | asts_jar | rho | 1 | -1.8786 | 1/0/0 |
| tetouan_power | 40% | asts_jar | max_group_loss | 1 | -0.0354293 | 1/0/0 |
| tetouan_power | 40% | asts_jar_planned | fixed_nmae | 1 | -0.00546836 | 1/0/0 |
| tetouan_power | 40% | asts_jar_planned | remaining_nmae | 1 | -0.0091034 | 1/0/0 |
| tetouan_power | 40% | asts_jar_planned | rho | 1 | -0.868276 | 1/0/0 |
| tetouan_power | 40% | asts_jar_planned | max_group_loss | 1 | -0.00530914 | 1/0/0 |
| tetouan_power | 40% | asts_jar_feedback | fixed_nmae | 1 | 0.0118551 | 0/0/1 |
| tetouan_power | 40% | asts_jar_feedback | remaining_nmae | 1 | 0.0197357 | 0/0/1 |
| tetouan_power | 40% | asts_jar_feedback | rho | 1 | 0.12701 | 0/0/1 |
| tetouan_power | 40% | asts_jar_feedback | max_group_loss | 1 | -0.00283056 | 1/0/0 |
| tetouan_power | 40% | asts_jar_feedback_planned | fixed_nmae | 1 | 0.0031258 | 0/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | remaining_nmae | 1 | 0.00520365 | 0/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | rho | 1 | -0.182267 | 1/0/0 |
| tetouan_power | 40% | asts_jar_feedback_planned | max_group_loss | 1 | -0.00343745 | 1/0/0 |
| tetouan_power | 40% | asts_jar_feedback_complementary | fixed_nmae | 1 | -0.00647157 | 1/0/0 |
| tetouan_power | 40% | asts_jar_feedback_complementary | remaining_nmae | 1 | -0.0107735 | 1/0/0 |
| tetouan_power | 40% | asts_jar_feedback_complementary | rho | 1 | -1.98024 | 1/0/0 |
| tetouan_power | 40% | asts_jar_feedback_complementary | max_group_loss | 1 | -0.0275681 | 1/0/0 |

## 购买本身与重建更新的贡献

逐次购买的精确分解：初始 NMAE − 最终 NMAE = 新购位置的旧误差移除量 + 仍未购位置的误差改善量。两项使用同一个全表分母，并沿轨迹求和。前者是实测值回填直接消除的误差，后者可为负，表示重建更新损害了尚未购买部分。它们描述当前解码器下的实际轨迹；不能单独证明过拟合或因果机制。

| 数据集 | 预算 | 策略 | 初始 NMAE | 直接消除 | 未购部分改善 | 总改善 | 直接消除差值 vs Random | 未购改善差值 vs Random |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| har | 40% | random | 0.29541 | 0.0441503 | 0.23469 | 0.27884 | — | — |
| har | 40% | jar_full | 0.29541 | 0.0499206 | 0.222293 | 0.272213 | 0.00577033 | -0.0123974 |
| har | 40% | jar_full_complementary | 0.29541 | 0.0515054 | 0.22311 | 0.274615 | 0.00735513 | -0.0115804 |
| har | 40% | asts_jar | 0.29541 | 0.0451037 | 0.234205 | 0.279309 | 0.000953441 | -0.000484538 |
| har | 40% | asts_jar_planned | 0.29541 | 0.0422209 | 0.236714 | 0.278935 | -0.00192938 | 0.00202429 |
| har | 40% | asts_jar_feedback | 0.29541 | 0.0460133 | 0.234593 | 0.280606 | 0.00186296 | -9.67714e-05 |
| har | 40% | asts_jar_feedback_planned | 0.29541 | 0.0440352 | 0.235023 | 0.279059 | -0.000115062 | 0.000333347 |
| har | 40% | asts_jar_feedback_complementary | 0.29541 | 0.0434582 | 0.235532 | 0.278991 | -0.000692104 | 0.000842437 |
| metro_traffic | 40% | random | 0.34931 | 0.0920445 | 0.176982 | 0.269026 | — | — |
| metro_traffic | 40% | jar_full | 0.34931 | 0.0529663 | 0.145102 | 0.198069 | -0.0390782 | -0.0318794 |
| metro_traffic | 40% | jar_full_complementary | 0.34931 | 0.0524466 | 0.128851 | 0.181297 | -0.0395978 | -0.0481313 |
| metro_traffic | 40% | asts_jar | 0.34931 | 0.144865 | 0.141551 | 0.286416 | 0.0528206 | -0.0354311 |
| metro_traffic | 40% | asts_jar_planned | 0.34931 | 0.0845356 | 0.169183 | 0.253719 | -0.0075088 | -0.00779874 |
| metro_traffic | 40% | asts_jar_feedback | 0.34931 | 0.196837 | 0.113629 | 0.310466 | 0.104793 | -0.0633529 |
| metro_traffic | 40% | asts_jar_feedback_planned | 0.34931 | 0.144766 | 0.125137 | 0.269903 | 0.0527211 | -0.0518447 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 0.34931 | 0.088655 | 0.157336 | 0.245991 | -0.00338943 | -0.019646 |
| movement_rss | 40% | random | 0.703323 | 0.201873 | 0.24776 | 0.449633 | — | — |
| movement_rss | 40% | jar_full | 0.703323 | 0.194634 | 0.265892 | 0.460526 | -0.00723922 | 0.0181325 |
| movement_rss | 40% | jar_full_complementary | 0.703323 | 0.237646 | 0.240352 | 0.477999 | 0.0357733 | -0.00740712 |
| movement_rss | 40% | asts_jar | 0.703323 | 0.172456 | 0.176867 | 0.349323 | -0.0294174 | -0.0708921 |
| movement_rss | 40% | asts_jar_planned | 0.703323 | 0.198104 | 0.249485 | 0.447588 | -0.00376909 | 0.00172502 |
| movement_rss | 40% | asts_jar_feedback | 0.703323 | 0.173674 | 0.19415 | 0.367824 | -0.0281987 | -0.0536098 |
| movement_rss | 40% | asts_jar_feedback_planned | 0.703323 | 0.176452 | 0.265883 | 0.442334 | -0.0254212 | 0.0181232 |
| movement_rss | 40% | asts_jar_feedback_complementary | 0.703323 | 0.183008 | 0.278454 | 0.461462 | -0.018865 | 0.0306947 |
| occupancy_detection | 40% | random | 0.193112 | 0.028927 | 0.149427 | 0.178354 | — | — |
| occupancy_detection | 40% | jar_full | 0.193112 | 0.0267638 | 0.151583 | 0.178346 | -0.00216316 | 0.00215601 |
| occupancy_detection | 40% | jar_full_complementary | 0.193112 | 0.0315917 | 0.144031 | 0.175623 | 0.00266475 | -0.00539569 |
| occupancy_detection | 40% | asts_jar | 0.193112 | 0.0394097 | 0.139137 | 0.178547 | 0.0104827 | -0.0102895 |
| occupancy_detection | 40% | asts_jar_planned | 0.193112 | 0.0394715 | 0.136693 | 0.176164 | 0.0105446 | -0.012734 |
| occupancy_detection | 40% | asts_jar_feedback | 0.193112 | 0.0589529 | 0.116048 | 0.175001 | 0.030026 | -0.0333783 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 0.193112 | 0.050998 | 0.126292 | 0.17729 | 0.022071 | -0.0231348 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 0.193112 | 0.0241227 | 0.154699 | 0.178822 | -0.00480429 | 0.00527252 |
| room_occupancy | 40% | random | 0.518506 | 0.060559 | 0.437498 | 0.498057 | — | — |
| room_occupancy | 40% | jar_full | 0.518506 | 0.0928147 | 0.399162 | 0.491977 | 0.0322557 | -0.0383359 |
| room_occupancy | 40% | jar_full_complementary | 0.518506 | 0.0384086 | 0.44435 | 0.482759 | -0.0221504 | 0.00685222 |
| room_occupancy | 40% | asts_jar | 0.518506 | 0.0821212 | 0.415697 | 0.497818 | 0.0215622 | -0.0218007 |
| room_occupancy | 40% | asts_jar_planned | 0.518506 | 0.0811473 | 0.413195 | 0.494342 | 0.0205883 | -0.0243026 |
| room_occupancy | 40% | asts_jar_feedback | 0.518506 | 0.0798535 | 0.419918 | 0.499772 | 0.0192945 | -0.0175795 |
| room_occupancy | 40% | asts_jar_feedback_planned | 0.518506 | 0.0817415 | 0.417026 | 0.498767 | 0.0211825 | -0.0204718 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 0.518506 | 0.0368879 | 0.463489 | 0.500377 | -0.0236711 | 0.0259909 |
| seoul_bike | 40% | random | 0.716707 | 0.153592 | 0.432991 | 0.586583 | — | — |
| seoul_bike | 40% | jar_full | 0.716707 | 0.184181 | 0.360278 | 0.544459 | 0.0305894 | -0.072713 |
| seoul_bike | 40% | jar_full_complementary | 0.716707 | 0.167742 | 0.378374 | 0.546116 | 0.0141504 | -0.054617 |
| seoul_bike | 40% | asts_jar | 0.716707 | 0.199589 | 0.391688 | 0.591277 | 0.0459972 | -0.0413032 |
| seoul_bike | 40% | asts_jar_planned | 0.716707 | 0.172805 | 0.40511 | 0.577915 | 0.0192133 | -0.0278809 |
| seoul_bike | 40% | asts_jar_feedback | 0.716707 | 0.183291 | 0.280583 | 0.463874 | 0.0296992 | -0.152408 |
| seoul_bike | 40% | asts_jar_feedback_planned | 0.716707 | 0.162788 | 0.415888 | 0.578676 | 0.00919593 | -0.0171031 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 0.716707 | 0.132917 | 0.420673 | 0.55359 | -0.0206746 | -0.0123183 |
| tetouan_power | 40% | random | 0.565613 | 0.110371 | 0.363715 | 0.474086 | — | — |
| tetouan_power | 40% | jar_full | 0.565613 | 0.329975 | 0.0734932 | 0.403468 | 0.219604 | -0.290222 |
| tetouan_power | 40% | jar_full_complementary | 0.565613 | 0.15757 | 0.29099 | 0.44856 | 0.0471993 | -0.0727255 |
| tetouan_power | 40% | asts_jar | 0.565613 | 0.180678 | 0.307225 | 0.487903 | 0.0703073 | -0.0564904 |
| tetouan_power | 40% | asts_jar_planned | 0.565613 | 0.141187 | 0.338367 | 0.479554 | 0.0308166 | -0.0253482 |
| tetouan_power | 40% | asts_jar_feedback | 0.565613 | 0.207824 | 0.254407 | 0.462231 | 0.0974534 | -0.109309 |
| tetouan_power | 40% | asts_jar_feedback_planned | 0.565613 | 0.1333 | 0.33766 | 0.47096 | 0.0229294 | -0.0260552 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 0.565613 | 0.130168 | 0.350389 | 0.480558 | 0.0197975 | -0.013326 |

## 缺失模式与覆盖

列覆盖差是各列已购比例的最大值减最小值；空间 HHI 是按归一化坐标划为 4×4 格后，各格已购单元占比的平方和（空集为零）。它们用于描述购买是否集中，没有普适的最佳值。按组覆盖比例保存在 source_means.csv/summary.json。

| 数据集 | 预算 | 策略 | 已购条目比例 | 已购单元比例 | 列覆盖差 | 空间 HHI |
|---|---:|---|---:|---:|---:|---:|
| har | 40% | random | 0.398438 | 0.398438 | 0 | 0.252595 |
| har | 40% | jar_full | 0.398438 | 0.398438 | 0 | 0.288735 |
| har | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0 | 0.288735 |
| har | 40% | asts_jar | 0.398438 | 0.398438 | 0 | 0.254902 |
| har | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0 | 0.251057 |
| har | 40% | asts_jar_feedback | 0.398438 | 0.398438 | 0 | 0.251057 |
| har | 40% | asts_jar_feedback_planned | 0.398438 | 0.398438 | 0 | 0.251826 |
| har | 40% | asts_jar_feedback_complementary | 0.398438 | 0.398438 | 0 | 0.255671 |
| metro_traffic | 40% | random | 0.4 | 0.4 | 0.0654762 | 0.0706491 |
| metro_traffic | 40% | jar_full | 0.4 | 0.4 | 0.89881 | 0.0914647 |
| metro_traffic | 40% | jar_full_complementary | 0.4 | 0.4 | 1 | 0.0986926 |
| metro_traffic | 40% | asts_jar | 0.4 | 0.4 | 0.434524 | 0.101757 |
| metro_traffic | 40% | asts_jar_planned | 0.4 | 0.4 | 0.0654762 | 0.0793296 |
| metro_traffic | 40% | asts_jar_feedback | 0.4 | 0.4 | 1 | 0.193399 |
| metro_traffic | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0.178571 | 0.0774518 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0.5 | 0.116408 |
| movement_rss | 40% | random | 0.4 | 0.4 | 0 | 0.289256 |
| movement_rss | 40% | jar_full | 0.4 | 0.4 | 0 | 0.301653 |
| movement_rss | 40% | jar_full_complementary | 0.4 | 0.4 | 0 | 0.371901 |
| movement_rss | 40% | asts_jar | 0.4 | 0.4 | 0 | 0.466942 |
| movement_rss | 40% | asts_jar_planned | 0.4 | 0.4 | 0 | 0.285124 |
| movement_rss | 40% | asts_jar_feedback | 0.4 | 0.4 | 0 | 0.466942 |
| movement_rss | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0 | 0.268595 |
| movement_rss | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0 | 0.322314 |
| occupancy_detection | 40% | random | 0.398438 | 0.398438 | 0.0703125 | 0.0663687 |
| occupancy_detection | 40% | jar_full | 0.398438 | 0.398438 | 0.34375 | 0.0917436 |
| occupancy_detection | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0.328125 | 0.0841984 |
| occupancy_detection | 40% | asts_jar | 0.398438 | 0.398438 | 0.1875 | 0.0643983 |
| occupancy_detection | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0.148438 | 0.0749712 |
| occupancy_detection | 40% | asts_jar_feedback | 0.398438 | 0.398438 | 0.78125 | 0.101307 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 0.398438 | 0.398438 | 0.179688 | 0.0804498 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 0.398438 | 0.398438 | 0.0625 | 0.0655998 |
| room_occupancy | 40% | random | 0.4 | 0.4 | 0.1875 | 0.0679796 |
| room_occupancy | 40% | jar_full | 0.4 | 0.4 | 0.9375 | 0.0967339 |
| room_occupancy | 40% | jar_full_complementary | 0.4 | 0.4 | 0.96875 | 0.0872396 |
| room_occupancy | 40% | asts_jar | 0.4 | 0.4 | 0.6875 | 0.0665148 |
| room_occupancy | 40% | asts_jar_planned | 0.4 | 0.4 | 0.53125 | 0.0801866 |
| room_occupancy | 40% | asts_jar_feedback | 0.4 | 0.4 | 0.5625 | 0.0826823 |
| room_occupancy | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0.46875 | 0.0736762 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0.3125 | 0.0700955 |
| seoul_bike | 40% | random | 0.399471 | 0.399471 | 0.125 | 0.0644106 |
| seoul_bike | 40% | jar_full | 0.399471 | 0.399471 | 0.363095 | 0.0859228 |
| seoul_bike | 40% | jar_full_complementary | 0.399471 | 0.399471 | 0.75 | 0.108054 |
| seoul_bike | 40% | asts_jar | 0.399471 | 0.399471 | 0.571429 | 0.0662964 |
| seoul_bike | 40% | asts_jar_planned | 0.399471 | 0.399471 | 0.107143 | 0.0677108 |
| seoul_bike | 40% | asts_jar_feedback | 0.399471 | 0.399471 | 1 | 0.069054 |
| seoul_bike | 40% | asts_jar_feedback_planned | 0.399471 | 0.399471 | 0.244048 | 0.0655399 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 0.399471 | 0.399471 | 0.285714 | 0.0711263 |
| tetouan_power | 40% | random | 0.399306 | 0.399306 | 0.131944 | 0.0642344 |
| tetouan_power | 40% | jar_full | 0.399306 | 0.399306 | 0.486111 | 0.0794234 |
| tetouan_power | 40% | jar_full_complementary | 0.399306 | 0.399306 | 0.583333 | 0.0838374 |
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
