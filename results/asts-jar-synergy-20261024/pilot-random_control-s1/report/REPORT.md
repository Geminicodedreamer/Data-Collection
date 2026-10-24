# JAR 选点价值：控制变量诊断

本报告检验选点是否有效，不预设 JAR 优于 Random。所有指标来自未参与决策的离线真值；未运行、失败和不完整配对不填补为零。

记录任务 28/28；记录轨迹 224/224；缺失轨迹 0；状态计数 `{"completed": 224}`。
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
| har | 40% | random | 2/2 | 2 | 4 | 0.240718 | 0.400155 | 7.20422 | 0.506432 | 51 |
| har | 40% | jar_full | 2/2 | 2 | 4 | 0.240736 | 0.400185 | 5.12208 | 0.438008 | 51 |
| har | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.256783 | 0.42686 | 7.05213 | 0.564857 | 51 |
| har | 40% | asts_jar | 2/2 | 2 | 4 | 0.227579 | 0.378313 | 7.489 | 0.539795 | 51 |
| har | 40% | asts_jar_planned | 2/2 | 2 | 4 | 0.24541 | 0.407954 | 7.76627 | 0.581502 | 51 |
| har | 40% | asts_jar_feedback | 2/2 | 2 | 4 | 0.22184 | 0.368774 | 7.36099 | 0.525596 | 51 |
| har | 40% | asts_jar_feedback_planned | 2/2 | 2 | 4 | 0.239948 | 0.398875 | 7.72652 | 0.544233 | 51 |
| har | 40% | asts_jar_feedback_complementary | 2/2 | 2 | 4 | 0.227264 | 0.37779 | 6.51431 | 0.510291 | 51 |
| metro_traffic | 40% | random | 2/2 | 2 | 4 | 0.109643 | 0.182738 | 1919.59 | 0.265863 | 329 |
| metro_traffic | 40% | jar_full | 2/2 | 2 | 4 | 0.121898 | 0.203164 | 2557.87 | 0.313053 | 329 |
| metro_traffic | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.13059 | 0.21765 | 2783.89 | 0.350783 | 329 |
| metro_traffic | 40% | asts_jar | 2/2 | 2 | 4 | 0.0803164 | 0.133861 | 3293.57 | 0.139928 | 329 |
| metro_traffic | 40% | asts_jar_planned | 2/2 | 2 | 4 | 0.12099 | 0.20165 | 2835.82 | 0.309357 | 329 |
| metro_traffic | 40% | asts_jar_feedback | 2/2 | 2 | 4 | 0.0509472 | 0.0849121 | 6020.63 | 0.0988883 | 329 |
| metro_traffic | 40% | asts_jar_feedback_planned | 2/2 | 2 | 4 | 0.100533 | 0.167555 | 2969.04 | 0.219811 | 329 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 2/2 | 2 | 4 | 0.120003 | 0.200004 | 2575.48 | 0.298446 | 329 |
| movement_rss | 40% | random | 2/2 | 1 | 4 | 0.257189 | 0.422401 | 2.27865 | 0.371861 | 17.5 |
| movement_rss | 40% | jar_full | 2/2 | 1 | 4 | 0.248813 | 0.408841 | 1.86704 | 0.355729 | 17.5 |
| movement_rss | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.244459 | 0.401307 | 1.90298 | 0.346806 | 17.5 |
| movement_rss | 40% | asts_jar | 2/2 | 1 | 4 | 0.298942 | 0.492429 | 2.73373 | 0.486272 | 17.5 |
| movement_rss | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.240888 | 0.395818 | 1.84639 | 0.322949 | 17.5 |
| movement_rss | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.288991 | 0.47587 | 2.58802 | 0.461559 | 17.5 |
| movement_rss | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.247662 | 0.406847 | 1.84891 | 0.334622 | 17.5 |
| movement_rss | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.253825 | 0.416738 | 1.84732 | 0.338629 | 17.5 |
| occupancy_detection | 40% | random | 2/2 | 1 | 4 | 0.0256551 | 0.0426474 | 4.51229 | 0.0482077 | 204 |
| occupancy_detection | 40% | jar_full | 2/2 | 1 | 4 | 0.0477827 | 0.0794309 | 8.34528 | 0.108713 | 204 |
| occupancy_detection | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.0297952 | 0.0495297 | 4.41693 | 0.0576973 | 204 |
| occupancy_detection | 40% | asts_jar | 2/2 | 1 | 4 | 0.0227222 | 0.037772 | 4.20806 | 0.0399532 | 204 |
| occupancy_detection | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.02353 | 0.0391148 | 4.63109 | 0.0426742 | 204 |
| occupancy_detection | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.0234395 | 0.0389644 | 6.08366 | 0.0460449 | 204 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.0234335 | 0.0389543 | 4.43723 | 0.0390471 | 204 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.0243685 | 0.0405087 | 4.0632 | 0.0420538 | 204 |
| room_occupancy | 40% | random | 2/2 | 1 | 4 | 0.0373963 | 0.0623271 | 40658 | 0.0608564 | 120 |
| room_occupancy | 40% | jar_full | 2/2 | 1 | 4 | 0.135324 | 0.225539 | 4525.69 | 0.400028 | 120 |
| room_occupancy | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.124254 | 0.20709 | 5700.64 | 0.391725 | 120 |
| room_occupancy | 40% | asts_jar | 2/2 | 1 | 4 | 0.037928 | 0.0632133 | 25719.5 | 0.0607376 | 120 |
| room_occupancy | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.0379691 | 0.0632818 | 36510.8 | 0.0625095 | 120 |
| room_occupancy | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.0357956 | 0.0596593 | 26709.6 | 0.0639126 | 120 |
| room_occupancy | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.0326482 | 0.0544136 | 27064.9 | 0.0538889 | 120 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.0362853 | 0.0604755 | 27670.4 | 0.0635501 | 120 |
| seoul_bike | 40% | random | 2/2 | 2 | 4 | 0.146607 | 0.24413 | 2.11463 | 0.242291 | 604 |
| seoul_bike | 40% | jar_full | 2/2 | 2 | 4 | 0.325512 | 0.542042 | 4.4354 | 0.826136 | 604 |
| seoul_bike | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.155933 | 0.25966 | 2.07195 | 0.276527 | 604 |
| seoul_bike | 40% | asts_jar | 2/2 | 2 | 4 | 0.136077 | 0.226595 | 2.71506 | 0.18731 | 604 |
| seoul_bike | 40% | asts_jar_planned | 2/2 | 2 | 4 | 0.15284 | 0.254509 | 2.22622 | 0.270584 | 604 |
| seoul_bike | 40% | asts_jar_feedback | 2/2 | 2 | 4 | 0.273237 | 0.454994 | 5.41202 | 0.443137 | 604 |
| seoul_bike | 40% | asts_jar_feedback_planned | 2/2 | 2 | 4 | 0.158161 | 0.26337 | 2.04701 | 0.275392 | 604 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 2/2 | 2 | 4 | 0.170831 | 0.284468 | 2.33507 | 0.276123 | 604 |
| tetouan_power | 40% | random | 2/2 | 1 | 4 | 0.075708 | 0.126034 | 6.20772 | 0.111315 | 460 |
| tetouan_power | 40% | jar_full | 2/2 | 1 | 4 | 0.188517 | 0.313832 | 23.0479 | 0.410361 | 460 |
| tetouan_power | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.119409 | 0.198786 | 9.85159 | 0.186753 | 460 |
| tetouan_power | 40% | asts_jar | 2/2 | 1 | 4 | 0.0672286 | 0.111918 | 5.05852 | 0.0877346 | 460 |
| tetouan_power | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.0772477 | 0.128597 | 5.84065 | 0.120152 | 460 |
| tetouan_power | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.0847304 | 0.141054 | 6.73393 | 0.110234 | 460 |
| tetouan_power | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.0925566 | 0.154083 | 7.46587 | 0.15529 | 460 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.0820658 | 0.136618 | 6.71535 | 0.128133 | 460 |

## 相对 Random 的配对差值

差值 = 策略 − Random；负误差差值表示策略更好。胜/平/负按源记录内选择种子平均后判断，不是按单个选择种子计票。数值平局容差为 1e-10 + 1e-8 × 两个值绝对值的较大者。

| 数据集 | 预算 | 策略 | 指标 | 配对源数 | 平均差值 | 胜/平/负 |
|---|---:|---|---|---:|---:|---:|
| har | 40% | jar_full | fixed_nmae | 2 | 1.83081e-05 | 1/0/1 |
| har | 40% | jar_full | remaining_nmae | 2 | 3.04343e-05 | 1/0/1 |
| har | 40% | jar_full | rho | 2 | -2.08213 | 1/0/1 |
| har | 40% | jar_full | max_group_loss | 2 | -0.0684242 | 1/0/1 |
| har | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0160651 | 0/0/2 |
| har | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0267056 | 0/0/2 |
| har | 40% | jar_full_complementary | rho | 2 | -0.152084 | 1/0/1 |
| har | 40% | jar_full_complementary | max_group_loss | 2 | 0.0584246 | 0/0/2 |
| har | 40% | asts_jar | fixed_nmae | 2 | -0.0131392 | 2/0/0 |
| har | 40% | asts_jar | remaining_nmae | 2 | -0.0218418 | 2/0/0 |
| har | 40% | asts_jar | rho | 2 | 0.284788 | 0/0/2 |
| har | 40% | asts_jar | max_group_loss | 2 | 0.0333626 | 1/0/1 |
| har | 40% | asts_jar_planned | fixed_nmae | 2 | 0.00469156 | 0/0/2 |
| har | 40% | asts_jar_planned | remaining_nmae | 2 | 0.00779897 | 0/0/2 |
| har | 40% | asts_jar_planned | rho | 2 | 0.562054 | 0/0/2 |
| har | 40% | asts_jar_planned | max_group_loss | 2 | 0.0750693 | 0/0/2 |
| har | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.0188778 | 2/0/0 |
| har | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.0313813 | 2/0/0 |
| har | 40% | asts_jar_feedback | rho | 2 | 0.156775 | 1/0/1 |
| har | 40% | asts_jar_feedback | max_group_loss | 2 | 0.019164 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.000770191 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.00128032 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | rho | 2 | 0.522303 | 0/0/2 |
| har | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.0378004 | 0/0/2 |
| har | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.013454 | 1/0/1 |
| har | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.0223651 | 1/0/1 |
| har | 40% | asts_jar_feedback_complementary | rho | 2 | -0.689901 | 1/0/1 |
| har | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.00385852 | 0/0/2 |
| metro_traffic | 40% | jar_full | fixed_nmae | 2 | 0.0122552 | 0/0/2 |
| metro_traffic | 40% | jar_full | remaining_nmae | 2 | 0.0204254 | 0/0/2 |
| metro_traffic | 40% | jar_full | rho | 2 | 638.281 | 0/0/2 |
| metro_traffic | 40% | jar_full | max_group_loss | 2 | 0.0471903 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | fixed_nmae | 2 | 0.020947 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0349116 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | rho | 2 | 864.3 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | max_group_loss | 2 | 0.0849205 | 0/0/2 |
| metro_traffic | 40% | asts_jar | fixed_nmae | 2 | -0.0293267 | 2/0/0 |
| metro_traffic | 40% | asts_jar | remaining_nmae | 2 | -0.0488778 | 2/0/0 |
| metro_traffic | 40% | asts_jar | rho | 2 | 1373.98 | 0/0/2 |
| metro_traffic | 40% | asts_jar | max_group_loss | 2 | -0.125935 | 2/0/0 |
| metro_traffic | 40% | asts_jar_planned | fixed_nmae | 2 | 0.0113469 | 0/0/2 |
| metro_traffic | 40% | asts_jar_planned | remaining_nmae | 2 | 0.0189116 | 0/0/2 |
| metro_traffic | 40% | asts_jar_planned | rho | 2 | 916.23 | 0/0/2 |
| metro_traffic | 40% | asts_jar_planned | max_group_loss | 2 | 0.0434942 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.0586958 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.0978264 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback | rho | 2 | 4101.05 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback | max_group_loss | 2 | -0.166974 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.00910994 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.0151832 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | rho | 2 | 1049.46 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.0460515 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | 0.0103596 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | 0.0172659 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_complementary | rho | 2 | 655.892 | 1/0/1 |
| metro_traffic | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.0325834 | 1/0/1 |
| movement_rss | 40% | jar_full | fixed_nmae | 2 | -0.0083754 | 2/0/0 |
| movement_rss | 40% | jar_full | remaining_nmae | 2 | -0.0135603 | 2/0/0 |
| movement_rss | 40% | jar_full | rho | 2 | -0.411613 | 2/0/0 |
| movement_rss | 40% | jar_full | max_group_loss | 2 | -0.0161327 | 1/0/1 |
| movement_rss | 40% | jar_full_complementary | fixed_nmae | 2 | -0.0127293 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | remaining_nmae | 2 | -0.0210936 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | rho | 2 | -0.375671 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | max_group_loss | 2 | -0.025055 | 1/0/1 |
| movement_rss | 40% | asts_jar | fixed_nmae | 2 | 0.0417536 | 1/0/1 |
| movement_rss | 40% | asts_jar | remaining_nmae | 2 | 0.0700287 | 1/0/1 |
| movement_rss | 40% | asts_jar | rho | 2 | 0.455085 | 1/0/1 |
| movement_rss | 40% | asts_jar | max_group_loss | 2 | 0.114411 | 1/0/1 |
| movement_rss | 40% | asts_jar_planned | fixed_nmae | 2 | -0.016301 | 2/0/0 |
| movement_rss | 40% | asts_jar_planned | remaining_nmae | 2 | -0.0265831 | 2/0/0 |
| movement_rss | 40% | asts_jar_planned | rho | 2 | -0.432254 | 2/0/0 |
| movement_rss | 40% | asts_jar_planned | max_group_loss | 2 | -0.0489126 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.0318021 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.0534692 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | rho | 2 | 0.309369 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | max_group_loss | 2 | 0.0896973 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.00952698 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.0155538 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | rho | 2 | -0.429735 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.0372398 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.00336406 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.00566249 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback_complementary | rho | 2 | -0.431333 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | -0.0332321 | 2/0/0 |
| occupancy_detection | 40% | jar_full | fixed_nmae | 2 | 0.0221276 | 0/0/2 |
| occupancy_detection | 40% | jar_full | remaining_nmae | 2 | 0.0367836 | 0/0/2 |
| occupancy_detection | 40% | jar_full | rho | 2 | 3.83299 | 0/0/2 |
| occupancy_detection | 40% | jar_full | max_group_loss | 2 | 0.0605056 | 0/0/2 |
| occupancy_detection | 40% | jar_full_complementary | fixed_nmae | 2 | 0.00414016 | 1/0/1 |
| occupancy_detection | 40% | jar_full_complementary | remaining_nmae | 2 | 0.00688235 | 1/0/1 |
| occupancy_detection | 40% | jar_full_complementary | rho | 2 | -0.0953601 | 1/0/1 |
| occupancy_detection | 40% | jar_full_complementary | max_group_loss | 2 | 0.00948961 | 1/0/1 |
| occupancy_detection | 40% | asts_jar | fixed_nmae | 2 | -0.00293283 | 2/0/0 |
| occupancy_detection | 40% | asts_jar | remaining_nmae | 2 | -0.00487535 | 2/0/0 |
| occupancy_detection | 40% | asts_jar | rho | 2 | -0.304238 | 1/0/1 |
| occupancy_detection | 40% | asts_jar | max_group_loss | 2 | -0.00825453 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | fixed_nmae | 2 | -0.00212506 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | remaining_nmae | 2 | -0.00353256 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | rho | 2 | 0.118793 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | max_group_loss | 2 | -0.00553358 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.00221557 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.00368303 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | rho | 2 | 1.57136 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | max_group_loss | 2 | -0.00216284 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.00222161 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.00369306 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | rho | 2 | -0.0750609 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.00916064 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.00128656 | 2/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.0021387 | 2/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | rho | 2 | -0.449096 | 2/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | -0.00615399 | 2/0/0 |
| room_occupancy | 40% | jar_full | fixed_nmae | 2 | 0.0979274 | 0/0/2 |
| room_occupancy | 40% | jar_full | remaining_nmae | 2 | 0.163212 | 0/0/2 |
| room_occupancy | 40% | jar_full | rho | 2 | -36132.3 | 2/0/0 |
| room_occupancy | 40% | jar_full | max_group_loss | 2 | 0.339172 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0868575 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | remaining_nmae | 2 | 0.144762 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | rho | 2 | -34957.4 | 2/0/0 |
| room_occupancy | 40% | jar_full_complementary | max_group_loss | 2 | 0.330868 | 0/0/2 |
| room_occupancy | 40% | asts_jar | fixed_nmae | 2 | 0.000531681 | 0/0/2 |
| room_occupancy | 40% | asts_jar | remaining_nmae | 2 | 0.000886134 | 0/0/2 |
| room_occupancy | 40% | asts_jar | rho | 2 | -14938.5 | 2/0/0 |
| room_occupancy | 40% | asts_jar | max_group_loss | 2 | -0.000118825 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | fixed_nmae | 2 | 0.00057279 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | remaining_nmae | 2 | 0.00095465 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | rho | 2 | -4147.2 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | max_group_loss | 2 | 0.00165309 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.00160067 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.00266779 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback | rho | 2 | -13948.4 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback | max_group_loss | 2 | 0.00305625 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.0047481 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.00791349 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_planned | rho | 2 | -13593.1 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.00696745 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.00111096 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.0018516 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | rho | 2 | -12987.6 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.00269369 | 0/0/2 |
| seoul_bike | 40% | jar_full | fixed_nmae | 2 | 0.178905 | 0/0/2 |
| seoul_bike | 40% | jar_full | remaining_nmae | 2 | 0.297912 | 0/0/2 |
| seoul_bike | 40% | jar_full | rho | 2 | 2.32077 | 0/0/2 |
| seoul_bike | 40% | jar_full | max_group_loss | 2 | 0.583845 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | fixed_nmae | 2 | 0.00932584 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0155294 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | rho | 2 | -0.0426761 | 1/0/1 |
| seoul_bike | 40% | jar_full_complementary | max_group_loss | 2 | 0.0342358 | 0/0/2 |
| seoul_bike | 40% | asts_jar | fixed_nmae | 2 | -0.0105306 | 2/0/0 |
| seoul_bike | 40% | asts_jar | remaining_nmae | 2 | -0.0175355 | 2/0/0 |
| seoul_bike | 40% | asts_jar | rho | 2 | 0.600431 | 0/0/2 |
| seoul_bike | 40% | asts_jar | max_group_loss | 2 | -0.0549804 | 2/0/0 |
| seoul_bike | 40% | asts_jar_planned | fixed_nmae | 2 | 0.00623287 | 0/0/2 |
| seoul_bike | 40% | asts_jar_planned | remaining_nmae | 2 | 0.010379 | 0/0/2 |
| seoul_bike | 40% | asts_jar_planned | rho | 2 | 0.111587 | 0/0/2 |
| seoul_bike | 40% | asts_jar_planned | max_group_loss | 2 | 0.0282935 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.12663 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.210863 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | rho | 2 | 3.29739 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | max_group_loss | 2 | 0.200847 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | 0.0115539 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | 0.0192395 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_planned | rho | 2 | -0.0676153 | 1/0/1 |
| seoul_bike | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.0331011 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | 0.0242238 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | 0.0403373 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | rho | 2 | 0.22044 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.0338318 | 0/0/2 |
| tetouan_power | 40% | jar_full | fixed_nmae | 2 | 0.112809 | 0/0/2 |
| tetouan_power | 40% | jar_full | remaining_nmae | 2 | 0.187798 | 0/0/2 |
| tetouan_power | 40% | jar_full | rho | 2 | 16.8402 | 0/0/2 |
| tetouan_power | 40% | jar_full | max_group_loss | 2 | 0.299046 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0437014 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0727514 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | rho | 2 | 3.64386 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | max_group_loss | 2 | 0.0754377 | 0/0/2 |
| tetouan_power | 40% | asts_jar | fixed_nmae | 2 | -0.00847933 | 2/0/0 |
| tetouan_power | 40% | asts_jar | remaining_nmae | 2 | -0.0141159 | 2/0/0 |
| tetouan_power | 40% | asts_jar | rho | 2 | -1.1492 | 2/0/0 |
| tetouan_power | 40% | asts_jar | max_group_loss | 2 | -0.0235803 | 2/0/0 |
| tetouan_power | 40% | asts_jar_planned | fixed_nmae | 2 | 0.0015397 | 1/0/1 |
| tetouan_power | 40% | asts_jar_planned | remaining_nmae | 2 | 0.00256321 | 1/0/1 |
| tetouan_power | 40% | asts_jar_planned | rho | 2 | -0.367071 | 1/0/1 |
| tetouan_power | 40% | asts_jar_planned | max_group_loss | 2 | 0.00883676 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.00902246 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.01502 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | rho | 2 | 0.526206 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | max_group_loss | 2 | -0.00108067 | 2/0/0 |
| tetouan_power | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | 0.0168486 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | 0.0280486 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | rho | 2 | 1.25815 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.0439752 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | 0.00635779 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | 0.0105841 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | rho | 2 | 0.50763 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.0168179 | 1/0/1 |

## 购买本身与重建更新的贡献

逐次购买的精确分解：初始 NMAE − 最终 NMAE = 新购位置的旧误差移除量 + 仍未购位置的误差改善量。两项使用同一个全表分母，并沿轨迹求和。前者是实测值回填直接消除的误差，后者可为负，表示重建更新损害了尚未购买部分。它们描述当前解码器下的实际轨迹；不能单独证明过拟合或因果机制。

| 数据集 | 预算 | 策略 | 初始 NMAE | 直接消除 | 未购部分改善 | 总改善 | 直接消除差值 vs Random | 未购改善差值 vs Random |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| har | 40% | random | 0.626067 | 0.200151 | 0.185198 | 0.385348 | — | — |
| har | 40% | jar_full | 0.626067 | 0.222877 | 0.162453 | 0.38533 | 0.0227261 | -0.0227444 |
| har | 40% | jar_full_complementary | 0.626067 | 0.197851 | 0.171432 | 0.369283 | -0.00229957 | -0.0137655 |
| har | 40% | asts_jar | 0.626067 | 0.209046 | 0.189442 | 0.398488 | 0.00889498 | 0.00424422 |
| har | 40% | asts_jar_planned | 0.626067 | 0.189035 | 0.191622 | 0.380657 | -0.0111157 | 0.0064241 |
| har | 40% | asts_jar_feedback | 0.626067 | 0.202815 | 0.201411 | 0.404226 | 0.00266397 | 0.0162138 |
| har | 40% | asts_jar_feedback_planned | 0.626067 | 0.19331 | 0.192809 | 0.386119 | -0.00684124 | 0.00761143 |
| har | 40% | asts_jar_feedback_complementary | 0.626067 | 0.190657 | 0.208146 | 0.398802 | -0.00949417 | 0.0229482 |
| metro_traffic | 40% | random | 0.530354 | 0.123502 | 0.297209 | 0.420711 | — | — |
| metro_traffic | 40% | jar_full | 0.530354 | 0.13589 | 0.272566 | 0.408456 | 0.0123879 | -0.0246431 |
| metro_traffic | 40% | jar_full_complementary | 0.530354 | 0.156407 | 0.243357 | 0.399764 | 0.0329051 | -0.0538521 |
| metro_traffic | 40% | asts_jar | 0.530354 | 0.205013 | 0.245025 | 0.450038 | 0.0815109 | -0.0521842 |
| metro_traffic | 40% | asts_jar_planned | 0.530354 | 0.139311 | 0.270053 | 0.409364 | 0.015809 | -0.0271559 |
| metro_traffic | 40% | asts_jar_feedback | 0.530354 | 0.262128 | 0.217279 | 0.479407 | 0.138626 | -0.0799303 |
| metro_traffic | 40% | asts_jar_feedback_planned | 0.530354 | 0.153823 | 0.275998 | 0.429821 | 0.0303211 | -0.0212112 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 0.530354 | 0.107967 | 0.302385 | 0.410352 | -0.0155357 | 0.00517611 |
| movement_rss | 40% | random | 0.720315 | 0.192697 | 0.270429 | 0.463126 | — | — |
| movement_rss | 40% | jar_full | 0.720315 | 0.21965 | 0.251852 | 0.471502 | 0.0269532 | -0.0185778 |
| movement_rss | 40% | jar_full_complementary | 0.720315 | 0.224833 | 0.251022 | 0.475856 | 0.0321365 | -0.0194072 |
| movement_rss | 40% | asts_jar | 0.720315 | 0.202738 | 0.218635 | 0.421373 | 0.0100411 | -0.0517947 |
| movement_rss | 40% | asts_jar_planned | 0.720315 | 0.200472 | 0.278955 | 0.479427 | 0.00777531 | 0.00852564 |
| movement_rss | 40% | asts_jar_feedback | 0.720315 | 0.211477 | 0.219847 | 0.431324 | 0.0187803 | -0.0505824 |
| movement_rss | 40% | asts_jar_feedback_planned | 0.720315 | 0.198977 | 0.273676 | 0.472653 | 0.00628008 | 0.0032469 |
| movement_rss | 40% | asts_jar_feedback_complementary | 0.720315 | 0.194668 | 0.271822 | 0.46649 | 0.0019714 | 0.00139266 |
| occupancy_detection | 40% | random | 0.78011 | 0.0925586 | 0.661896 | 0.754455 | — | — |
| occupancy_detection | 40% | jar_full | 0.78011 | 0.180441 | 0.551886 | 0.732327 | 0.0878828 | -0.11001 |
| occupancy_detection | 40% | jar_full_complementary | 0.78011 | 0.100187 | 0.650128 | 0.750315 | 0.00762838 | -0.0117685 |
| occupancy_detection | 40% | asts_jar | 0.78011 | 0.11495 | 0.642438 | 0.757388 | 0.022391 | -0.0194582 |
| occupancy_detection | 40% | asts_jar_planned | 0.78011 | 0.10852 | 0.64806 | 0.75658 | 0.015961 | -0.013836 |
| occupancy_detection | 40% | asts_jar_feedback | 0.78011 | 0.161564 | 0.595107 | 0.756671 | 0.0690053 | -0.0667897 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 0.78011 | 0.156082 | 0.600594 | 0.756677 | 0.0635237 | -0.0613021 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 0.78011 | 0.0937048 | 0.662037 | 0.755742 | 0.00114621 | 0.000140352 |
| room_occupancy | 40% | random | 0.556484 | 0.0880196 | 0.431068 | 0.519088 | — | — |
| room_occupancy | 40% | jar_full | 0.556484 | 0.113508 | 0.307652 | 0.42116 | 0.0254886 | -0.123416 |
| room_occupancy | 40% | jar_full_complementary | 0.556484 | 0.0511559 | 0.381074 | 0.43223 | -0.0368637 | -0.0499938 |
| room_occupancy | 40% | asts_jar | 0.556484 | 0.127034 | 0.391522 | 0.518556 | 0.0390143 | -0.039546 |
| room_occupancy | 40% | asts_jar_planned | 0.556484 | 0.09238 | 0.426135 | 0.518515 | 0.00436047 | -0.00493326 |
| room_occupancy | 40% | asts_jar_feedback | 0.556484 | 0.118042 | 0.402647 | 0.520688 | 0.0300223 | -0.0284216 |
| room_occupancy | 40% | asts_jar_feedback_planned | 0.556484 | 0.10795 | 0.415886 | 0.523836 | 0.0199301 | -0.015182 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 0.556484 | 0.0661569 | 0.454042 | 0.520199 | -0.0218626 | 0.0229736 |
| seoul_bike | 40% | random | 0.731928 | 0.159586 | 0.425734 | 0.58532 | — | — |
| seoul_bike | 40% | jar_full | 0.731928 | 0.240814 | 0.165602 | 0.406416 | 0.0812278 | -0.260133 |
| seoul_bike | 40% | jar_full_complementary | 0.731928 | 0.188835 | 0.387159 | 0.575995 | 0.0292491 | -0.0385749 |
| seoul_bike | 40% | asts_jar | 0.731928 | 0.222186 | 0.373665 | 0.595851 | 0.0625995 | -0.0520689 |
| seoul_bike | 40% | asts_jar_planned | 0.731928 | 0.170346 | 0.408742 | 0.579088 | 0.0107599 | -0.0169928 |
| seoul_bike | 40% | asts_jar_feedback | 0.731928 | 0.197657 | 0.261034 | 0.458691 | 0.0380711 | -0.164701 |
| seoul_bike | 40% | asts_jar_feedback_planned | 0.731928 | 0.16757 | 0.406196 | 0.573767 | 0.00798406 | -0.0195379 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 0.731928 | 0.156787 | 0.404309 | 0.561097 | -0.0027987 | -0.0214251 |
| tetouan_power | 40% | random | 0.514266 | 0.103825 | 0.334733 | 0.438558 | — | — |
| tetouan_power | 40% | jar_full | 0.514266 | 0.182975 | 0.142773 | 0.325748 | 0.07915 | -0.191959 |
| tetouan_power | 40% | jar_full_complementary | 0.514266 | 0.167077 | 0.227779 | 0.394856 | 0.0632521 | -0.106953 |
| tetouan_power | 40% | asts_jar | 0.514266 | 0.16356 | 0.283477 | 0.447037 | 0.0597351 | -0.0512558 |
| tetouan_power | 40% | asts_jar_planned | 0.514266 | 0.131982 | 0.305036 | 0.437018 | 0.0281574 | -0.0296972 |
| tetouan_power | 40% | asts_jar_feedback | 0.514266 | 0.172428 | 0.257107 | 0.429535 | 0.068603 | -0.0776254 |
| tetouan_power | 40% | asts_jar_feedback_planned | 0.514266 | 0.115451 | 0.306258 | 0.421709 | 0.0116259 | -0.0284745 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 0.514266 | 0.111895 | 0.320305 | 0.4322 | 0.00806979 | -0.0144276 |

## 缺失模式与覆盖

列覆盖差是各列已购比例的最大值减最小值；空间 HHI 是按归一化坐标划为 4×4 格后，各格已购单元占比的平方和（空集为零）。它们用于描述购买是否集中，没有普适的最佳值。按组覆盖比例保存在 source_means.csv/summary.json。

| 数据集 | 预算 | 策略 | 已购条目比例 | 已购单元比例 | 列覆盖差 | 空间 HHI |
|---|---:|---|---:|---:|---:|---:|
| har | 40% | random | 0.398438 | 0.398438 | 0 | 0.257017 |
| har | 40% | jar_full | 0.398438 | 0.398438 | 0 | 0.282776 |
| har | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0 | 0.293541 |
| har | 40% | asts_jar | 0.398438 | 0.398438 | 0 | 0.254902 |
| har | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0 | 0.287774 |
| har | 40% | asts_jar_feedback | 0.398438 | 0.398438 | 0 | 0.251057 |
| har | 40% | asts_jar_feedback_planned | 0.398438 | 0.398438 | 0 | 0.288351 |
| har | 40% | asts_jar_feedback_complementary | 0.398438 | 0.398438 | 0 | 0.2797 |
| metro_traffic | 40% | random | 0.4 | 0.4 | 0.0722269 | 0.0712651 |
| metro_traffic | 40% | jar_full | 0.4 | 0.4 | 0.412936 | 0.0797864 |
| metro_traffic | 40% | jar_full_complementary | 0.4 | 0.4 | 0.419833 | 0.0838441 |
| metro_traffic | 40% | asts_jar | 0.4 | 0.4 | 0.432564 | 0.101214 |
| metro_traffic | 40% | asts_jar_planned | 0.4 | 0.4 | 0.161105 | 0.112329 |
| metro_traffic | 40% | asts_jar_feedback | 0.4 | 0.4 | 1 | 0.192394 |
| metro_traffic | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0.32909 | 0.102205 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0.24358 | 0.109971 |
| movement_rss | 40% | random | 0.391176 | 0.391176 | 0 | 0.274384 |
| movement_rss | 40% | jar_full | 0.391176 | 0.391176 | 0 | 0.349846 |
| movement_rss | 40% | jar_full_complementary | 0.391176 | 0.391176 | 0 | 0.317821 |
| movement_rss | 40% | asts_jar | 0.391176 | 0.391176 | 0 | 0.419862 |
| movement_rss | 40% | asts_jar_planned | 0.391176 | 0.391176 | 0 | 0.283681 |
| movement_rss | 40% | asts_jar_feedback | 0.391176 | 0.391176 | 0 | 0.431696 |
| movement_rss | 40% | asts_jar_feedback_planned | 0.391176 | 0.391176 | 0 | 0.3004 |
| movement_rss | 40% | asts_jar_feedback_complementary | 0.391176 | 0.391176 | 0 | 0.29683 |
| occupancy_detection | 40% | random | 0.398438 | 0.398438 | 0.0761719 | 0.0651192 |
| occupancy_detection | 40% | jar_full | 0.398438 | 0.398438 | 0.285156 | 0.0939783 |
| occupancy_detection | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0.234375 | 0.0818195 |
| occupancy_detection | 40% | asts_jar | 0.398438 | 0.398438 | 0.1875 | 0.0643983 |
| occupancy_detection | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0.121094 | 0.0774221 |
| occupancy_detection | 40% | asts_jar_feedback | 0.398438 | 0.398438 | 0.78125 | 0.101307 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 0.398438 | 0.398438 | 0.257812 | 0.0782391 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 0.398438 | 0.398438 | 0.138672 | 0.0675101 |
| room_occupancy | 40% | random | 0.4 | 0.4 | 0.429688 | 0.0726997 |
| room_occupancy | 40% | jar_full | 0.4 | 0.4 | 1 | 0.100288 |
| room_occupancy | 40% | jar_full_complementary | 0.4 | 0.4 | 1 | 0.0961914 |
| room_occupancy | 40% | asts_jar | 0.4 | 0.4 | 0.65625 | 0.0701497 |
| room_occupancy | 40% | asts_jar_planned | 0.4 | 0.4 | 0.585938 | 0.0756836 |
| room_occupancy | 40% | asts_jar_feedback | 0.4 | 0.4 | 0.59375 | 0.0773655 |
| room_occupancy | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0.46875 | 0.0760091 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0.445312 | 0.0738932 |
| seoul_bike | 40% | random | 0.399471 | 0.399471 | 0.129464 | 0.0657441 |
| seoul_bike | 40% | jar_full | 0.399471 | 0.399471 | 0.732143 | 0.105714 |
| seoul_bike | 40% | jar_full_complementary | 0.399471 | 0.399471 | 0.462798 | 0.074099 |
| seoul_bike | 40% | asts_jar | 0.399471 | 0.399471 | 0.571429 | 0.0662964 |
| seoul_bike | 40% | asts_jar_planned | 0.399471 | 0.399471 | 0.144345 | 0.0691088 |
| seoul_bike | 40% | asts_jar_feedback | 0.399471 | 0.399471 | 1 | 0.069054 |
| seoul_bike | 40% | asts_jar_feedback_planned | 0.399471 | 0.399471 | 0.260417 | 0.0688649 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 0.399471 | 0.399471 | 0.261905 | 0.0704081 |
| tetouan_power | 40% | random | 0.399306 | 0.399306 | 0.123264 | 0.0638374 |
| tetouan_power | 40% | jar_full | 0.399306 | 0.399306 | 0.748264 | 0.089733 |
| tetouan_power | 40% | jar_full_complementary | 0.399306 | 0.399306 | 0.689236 | 0.0821999 |
| tetouan_power | 40% | asts_jar | 0.399306 | 0.399306 | 0.25 | 0.0643573 |
| tetouan_power | 40% | asts_jar_planned | 0.399306 | 0.399306 | 0.154514 | 0.0703474 |
| tetouan_power | 40% | asts_jar_feedback | 0.399306 | 0.399306 | 0.875 | 0.0742344 |
| tetouan_power | 40% | asts_jar_feedback_planned | 0.399306 | 0.399306 | 0.274306 | 0.0731404 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 0.399306 | 0.399306 | 0.34375 | 0.0710302 |

## 缺失、失败与面板排除

排除的源记录-预算组合：0。完整主表条件于这些结果可用；故障原因和原始已完成证据保留，不能据此挑选有利源记录。

| 数据集 | 源记录 | 预算 | 不完整策略×种子 / 计划 |
|---|---|---:|---:|

| 数据集 | 源记录 | 种子 | 预算 | 策略 | 状态 | 原因 |
|---|---|---:|---:|---|---|---|
