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
| har | 40% | random | 1/1 | 1 | 1 | 0.0187833 | 0.0312243 | 0.520807 | 0.0286674 | 51 |
| har | 40% | jar_full | 1/1 | 1 | 1 | 0.0220606 | 0.0366722 | 0.628423 | 0.0290133 | 51 |
| har | 40% | jar_full_complementary | 1/1 | 1 | 1 | 0.0202443 | 0.0336529 | 0.521065 | 0.029114 | 51 |
| har | 40% | asts_jar | 1/1 | 1 | 1 | 0.0177846 | 0.0295641 | 0.47954 | 0.0245508 | 51 |
| har | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.0186178 | 0.0309491 | 0.466893 | 0.0267243 | 51 |
| har | 40% | asts_jar_feedback | 1/1 | 1 | 1 | 0.0168064 | 0.027938 | 0.467367 | 0.0233971 | 51 |
| har | 40% | asts_jar_feedback_planned | 1/1 | 1 | 1 | 0.017891 | 0.0297409 | 0.401256 | 0.0244933 | 51 |
| har | 40% | asts_jar_feedback_complementary | 1/1 | 1 | 1 | 0.0181251 | 0.03013 | 0.462652 | 0.0265284 | 51 |
| metro_traffic | 40% | random | 1/1 | 1 | 1 | 0.0851032 | 0.141839 | 10310.2 | 0.211964 | 336 |
| metro_traffic | 40% | jar_full | 1/1 | 1 | 1 | 0.0930962 | 0.15516 | 8287.58 | 0.254482 | 336 |
| metro_traffic | 40% | jar_full_complementary | 1/1 | 1 | 1 | 0.151103 | 0.251838 | 6.13613 | 0.335442 | 336 |
| metro_traffic | 40% | asts_jar | 1/1 | 1 | 1 | 0.0693747 | 0.115624 | 15172 | 0.124529 | 336 |
| metro_traffic | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.10002 | 0.1667 | 10973.4 | 0.266916 | 336 |
| metro_traffic | 40% | asts_jar_feedback | 1/1 | 1 | 1 | 0.0487085 | 0.0811808 | 24506.8 | 0.090582 | 336 |
| metro_traffic | 40% | asts_jar_feedback_planned | 1/1 | 1 | 1 | 0.0811093 | 0.135182 | 16355.6 | 0.177788 | 336 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 1/1 | 1 | 1 | 0.109817 | 0.183029 | 13686.6 | 0.316048 | 336 |
| movement_rss | 40% | random | 1/1 | 1 | 1 | 0.255779 | 0.426298 | 2.38407 | 0.361968 | 22 |
| movement_rss | 40% | jar_full | 1/1 | 1 | 1 | 0.257179 | 0.428632 | 2.11992 | 0.343966 | 22 |
| movement_rss | 40% | jar_full_complementary | 1/1 | 1 | 1 | 0.26167 | 0.436116 | 2.07389 | 0.327267 | 22 |
| movement_rss | 40% | asts_jar | 1/1 | 1 | 1 | 0.352764 | 0.58794 | 3.54953 | 0.631384 | 22 |
| movement_rss | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.256628 | 0.427713 | 2.08945 | 0.400497 | 22 |
| movement_rss | 40% | asts_jar_feedback | 1/1 | 1 | 1 | 0.333159 | 0.555265 | 3.27166 | 0.58532 | 22 |
| movement_rss | 40% | asts_jar_feedback_planned | 1/1 | 1 | 1 | 0.261401 | 0.435668 | 1.90501 | 0.323305 | 22 |
| movement_rss | 40% | asts_jar_feedback_complementary | 1/1 | 1 | 1 | 0.242098 | 0.403497 | 1.75601 | 0.32977 | 22 |
| occupancy_detection | 40% | random | 1/1 | 1 | 1 | 0.0153678 | 0.0255464 | 3.78547 | 0.0273225 | 204 |
| occupancy_detection | 40% | jar_full | 1/1 | 1 | 1 | 0.0455022 | 0.0756401 | 8.1055 | 0.138677 | 204 |
| occupancy_detection | 40% | jar_full_complementary | 1/1 | 1 | 1 | 0.0160176 | 0.0266266 | 4.18197 | 0.0301844 | 204 |
| occupancy_detection | 40% | asts_jar | 1/1 | 1 | 1 | 0.0149109 | 0.0247869 | 4.44098 | 0.0320539 | 204 |
| occupancy_detection | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.0161185 | 0.0267944 | 4.1533 | 0.0299775 | 204 |
| occupancy_detection | 40% | asts_jar_feedback | 1/1 | 1 | 1 | 0.0191377 | 0.0318133 | 7.35551 | 0.0530902 | 204 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 1/1 | 1 | 1 | 0.0168408 | 0.0279951 | 4.59582 | 0.0331715 | 204 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 1/1 | 1 | 1 | 0.0146253 | 0.0243121 | 4.23836 | 0.0305914 | 204 |
| room_occupancy | 40% | random | 1/1 | 1 | 1 | 0.0197448 | 0.0329081 | 16709.6 | 0.0283815 | 192 |
| room_occupancy | 40% | jar_full | 1/1 | 1 | 1 | 0.0522862 | 0.0871436 | 4028.58 | 0.113854 | 192 |
| room_occupancy | 40% | jar_full_complementary | 1/1 | 1 | 1 | 0.0344199 | 0.0573666 | 9967.9 | 0.0854006 | 192 |
| room_occupancy | 40% | asts_jar | 1/1 | 1 | 1 | 0.0225033 | 0.0375055 | 17897.8 | 0.032709 | 192 |
| room_occupancy | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.0264568 | 0.0440947 | 26341.1 | 0.0402065 | 192 |
| room_occupancy | 40% | asts_jar_feedback | 1/1 | 1 | 1 | 0.0218445 | 0.0364074 | 21250 | 0.0350983 | 192 |
| room_occupancy | 40% | asts_jar_feedback_planned | 1/1 | 1 | 1 | 0.0219337 | 0.0365562 | 18440.4 | 0.0319523 | 192 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 1/1 | 1 | 1 | 0.0193033 | 0.0321721 | 13240.8 | 0.0355027 | 192 |
| seoul_bike | 40% | random | 1/1 | 1 | 1 | 0.129331 | 0.215361 | 1.35653 | 0.217557 | 604 |
| seoul_bike | 40% | jar_full | 1/1 | 1 | 1 | 0.270798 | 0.450932 | 3.76987 | 0.705202 | 604 |
| seoul_bike | 40% | jar_full_complementary | 1/1 | 1 | 1 | 0.139954 | 0.233051 | 1.84104 | 0.260241 | 604 |
| seoul_bike | 40% | asts_jar | 1/1 | 1 | 1 | 0.125417 | 0.208844 | 1.91653 | 0.166667 | 604 |
| seoul_bike | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.138539 | 0.230695 | 1.73617 | 0.248762 | 604 |
| seoul_bike | 40% | asts_jar_feedback | 1/1 | 1 | 1 | 0.244815 | 0.407665 | 5.09503 | 0.417182 | 604 |
| seoul_bike | 40% | asts_jar_feedback_planned | 1/1 | 1 | 1 | 0.137665 | 0.229239 | 1.83895 | 0.245962 | 604 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 1/1 | 1 | 1 | 0.166138 | 0.276652 | 1.88977 | 0.279425 | 604 |
| tetouan_power | 40% | random | 1/1 | 1 | 1 | 0.0978961 | 0.162972 | 7.91027 | 0.149183 | 460 |
| tetouan_power | 40% | jar_full | 1/1 | 1 | 1 | 0.174184 | 0.289972 | 23.2403 | 0.337055 | 460 |
| tetouan_power | 40% | jar_full_complementary | 1/1 | 1 | 1 | 0.130324 | 0.216955 | 7.35844 | 0.200301 | 460 |
| tetouan_power | 40% | asts_jar | 1/1 | 1 | 1 | 0.0849181 | 0.141367 | 6.10222 | 0.115084 | 460 |
| tetouan_power | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.0926208 | 0.154189 | 6.97928 | 0.143575 | 460 |
| tetouan_power | 40% | asts_jar_feedback | 1/1 | 1 | 1 | 0.118833 | 0.197827 | 9.91892 | 0.180115 | 460 |
| tetouan_power | 40% | asts_jar_feedback_planned | 1/1 | 1 | 1 | 0.0929467 | 0.154732 | 7.29509 | 0.145034 | 460 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 1/1 | 1 | 1 | 0.102958 | 0.171398 | 10.3744 | 0.188386 | 460 |

## 相对 Random 的配对差值

差值 = 策略 − Random；负误差差值表示策略更好。胜/平/负按源记录内选择种子平均后判断，不是按单个选择种子计票。数值平局容差为 1e-10 + 1e-8 × 两个值绝对值的较大者。

| 数据集 | 预算 | 策略 | 指标 | 配对源数 | 平均差值 | 胜/平/负 |
|---|---:|---|---|---:|---:|---:|
| har | 40% | jar_full | fixed_nmae | 1 | 0.00327729 | 0/0/1 |
| har | 40% | jar_full | remaining_nmae | 1 | 0.00544796 | 0/0/1 |
| har | 40% | jar_full | rho | 1 | 0.107616 | 0/0/1 |
| har | 40% | jar_full | max_group_loss | 1 | 0.000345973 | 0/0/1 |
| har | 40% | jar_full_complementary | fixed_nmae | 1 | 0.00146098 | 0/0/1 |
| har | 40% | jar_full_complementary | remaining_nmae | 1 | 0.00242865 | 0/0/1 |
| har | 40% | jar_full_complementary | rho | 1 | 0.000258508 | 0/0/1 |
| har | 40% | jar_full_complementary | max_group_loss | 1 | 0.000446622 | 0/0/1 |
| har | 40% | asts_jar | fixed_nmae | 1 | -0.000998711 | 1/0/0 |
| har | 40% | asts_jar | remaining_nmae | 1 | -0.0016602 | 1/0/0 |
| har | 40% | asts_jar | rho | 1 | -0.0412665 | 1/0/0 |
| har | 40% | asts_jar | max_group_loss | 1 | -0.00411658 | 1/0/0 |
| har | 40% | asts_jar_planned | fixed_nmae | 1 | -0.000165515 | 1/0/0 |
| har | 40% | asts_jar_planned | remaining_nmae | 1 | -0.000275141 | 1/0/0 |
| har | 40% | asts_jar_planned | rho | 1 | -0.0539142 | 1/0/0 |
| har | 40% | asts_jar_planned | max_group_loss | 1 | -0.00194301 | 1/0/0 |
| har | 40% | asts_jar_feedback | fixed_nmae | 1 | -0.00197692 | 1/0/0 |
| har | 40% | asts_jar_feedback | remaining_nmae | 1 | -0.0032863 | 1/0/0 |
| har | 40% | asts_jar_feedback | rho | 1 | -0.0534396 | 1/0/0 |
| har | 40% | asts_jar_feedback | max_group_loss | 1 | -0.00527028 | 1/0/0 |
| har | 40% | asts_jar_feedback_planned | fixed_nmae | 1 | -0.00089236 | 1/0/0 |
| har | 40% | asts_jar_feedback_planned | remaining_nmae | 1 | -0.0014834 | 1/0/0 |
| har | 40% | asts_jar_feedback_planned | rho | 1 | -0.119551 | 1/0/0 |
| har | 40% | asts_jar_feedback_planned | max_group_loss | 1 | -0.00417408 | 1/0/0 |
| har | 40% | asts_jar_feedback_complementary | fixed_nmae | 1 | -0.000658272 | 1/0/0 |
| har | 40% | asts_jar_feedback_complementary | remaining_nmae | 1 | -0.00109427 | 1/0/0 |
| har | 40% | asts_jar_feedback_complementary | rho | 1 | -0.0581546 | 1/0/0 |
| har | 40% | asts_jar_feedback_complementary | max_group_loss | 1 | -0.00213891 | 1/0/0 |
| metro_traffic | 40% | jar_full | fixed_nmae | 1 | 0.00799302 | 0/0/1 |
| metro_traffic | 40% | jar_full | remaining_nmae | 1 | 0.0133217 | 0/0/1 |
| metro_traffic | 40% | jar_full | rho | 1 | -2022.59 | 1/0/0 |
| metro_traffic | 40% | jar_full | max_group_loss | 1 | 0.0425183 | 0/0/1 |
| metro_traffic | 40% | jar_full_complementary | fixed_nmae | 1 | 0.0659993 | 0/0/1 |
| metro_traffic | 40% | jar_full_complementary | remaining_nmae | 1 | 0.109999 | 0/0/1 |
| metro_traffic | 40% | jar_full_complementary | rho | 1 | -10304 | 1/0/0 |
| metro_traffic | 40% | jar_full_complementary | max_group_loss | 1 | 0.123478 | 0/0/1 |
| metro_traffic | 40% | asts_jar | fixed_nmae | 1 | -0.0157285 | 1/0/0 |
| metro_traffic | 40% | asts_jar | remaining_nmae | 1 | -0.0262142 | 1/0/0 |
| metro_traffic | 40% | asts_jar | rho | 1 | 4861.79 | 0/0/1 |
| metro_traffic | 40% | asts_jar | max_group_loss | 1 | -0.0874344 | 1/0/0 |
| metro_traffic | 40% | asts_jar_planned | fixed_nmae | 1 | 0.0149165 | 0/0/1 |
| metro_traffic | 40% | asts_jar_planned | remaining_nmae | 1 | 0.0248609 | 0/0/1 |
| metro_traffic | 40% | asts_jar_planned | rho | 1 | 663.257 | 0/0/1 |
| metro_traffic | 40% | asts_jar_planned | max_group_loss | 1 | 0.054952 | 0/0/1 |
| metro_traffic | 40% | asts_jar_feedback | fixed_nmae | 1 | -0.0363948 | 1/0/0 |
| metro_traffic | 40% | asts_jar_feedback | remaining_nmae | 1 | -0.0606579 | 1/0/0 |
| metro_traffic | 40% | asts_jar_feedback | rho | 1 | 14196.6 | 0/0/1 |
| metro_traffic | 40% | asts_jar_feedback | max_group_loss | 1 | -0.121382 | 1/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | fixed_nmae | 1 | -0.00399397 | 1/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | remaining_nmae | 1 | -0.00665661 | 1/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | rho | 1 | 6045.46 | 0/0/1 |
| metro_traffic | 40% | asts_jar_feedback_planned | max_group_loss | 1 | -0.0341757 | 1/0/0 |
| metro_traffic | 40% | asts_jar_feedback_complementary | fixed_nmae | 1 | 0.0247143 | 0/0/1 |
| metro_traffic | 40% | asts_jar_feedback_complementary | remaining_nmae | 1 | 0.0411904 | 0/0/1 |
| metro_traffic | 40% | asts_jar_feedback_complementary | rho | 1 | 3376.39 | 0/0/1 |
| metro_traffic | 40% | asts_jar_feedback_complementary | max_group_loss | 1 | 0.104084 | 0/0/1 |
| movement_rss | 40% | jar_full | fixed_nmae | 1 | 0.0014003 | 0/0/1 |
| movement_rss | 40% | jar_full | remaining_nmae | 1 | 0.00233383 | 0/0/1 |
| movement_rss | 40% | jar_full | rho | 1 | -0.264155 | 1/0/0 |
| movement_rss | 40% | jar_full | max_group_loss | 1 | -0.018002 | 1/0/0 |
| movement_rss | 40% | jar_full_complementary | fixed_nmae | 1 | 0.00589071 | 0/0/1 |
| movement_rss | 40% | jar_full_complementary | remaining_nmae | 1 | 0.00981785 | 0/0/1 |
| movement_rss | 40% | jar_full_complementary | rho | 1 | -0.310177 | 1/0/0 |
| movement_rss | 40% | jar_full_complementary | max_group_loss | 1 | -0.0347018 | 1/0/0 |
| movement_rss | 40% | asts_jar | fixed_nmae | 1 | 0.0969848 | 0/0/1 |
| movement_rss | 40% | asts_jar | remaining_nmae | 1 | 0.161641 | 0/0/1 |
| movement_rss | 40% | asts_jar | rho | 1 | 1.16546 | 0/0/1 |
| movement_rss | 40% | asts_jar | max_group_loss | 1 | 0.269416 | 0/0/1 |
| movement_rss | 40% | asts_jar_planned | fixed_nmae | 1 | 0.000848552 | 0/0/1 |
| movement_rss | 40% | asts_jar_planned | remaining_nmae | 1 | 0.00141425 | 0/0/1 |
| movement_rss | 40% | asts_jar_planned | rho | 1 | -0.29462 | 1/0/0 |
| movement_rss | 40% | asts_jar_planned | max_group_loss | 1 | 0.0385284 | 0/0/1 |
| movement_rss | 40% | asts_jar_feedback | fixed_nmae | 1 | 0.0773799 | 0/0/1 |
| movement_rss | 40% | asts_jar_feedback | remaining_nmae | 1 | 0.128967 | 0/0/1 |
| movement_rss | 40% | asts_jar_feedback | rho | 1 | 0.887591 | 0/0/1 |
| movement_rss | 40% | asts_jar_feedback | max_group_loss | 1 | 0.223352 | 0/0/1 |
| movement_rss | 40% | asts_jar_feedback_planned | fixed_nmae | 1 | 0.00562194 | 0/0/1 |
| movement_rss | 40% | asts_jar_feedback_planned | remaining_nmae | 1 | 0.00936989 | 0/0/1 |
| movement_rss | 40% | asts_jar_feedback_planned | rho | 1 | -0.479063 | 1/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | max_group_loss | 1 | -0.038663 | 1/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | fixed_nmae | 1 | -0.0136807 | 1/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | remaining_nmae | 1 | -0.0228011 | 1/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | rho | 1 | -0.628057 | 1/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | max_group_loss | 1 | -0.0321987 | 1/0/0 |
| occupancy_detection | 40% | jar_full | fixed_nmae | 1 | 0.0301345 | 0/0/1 |
| occupancy_detection | 40% | jar_full | remaining_nmae | 1 | 0.0500937 | 0/0/1 |
| occupancy_detection | 40% | jar_full | rho | 1 | 4.32003 | 0/0/1 |
| occupancy_detection | 40% | jar_full | max_group_loss | 1 | 0.111354 | 0/0/1 |
| occupancy_detection | 40% | jar_full_complementary | fixed_nmae | 1 | 0.000649831 | 0/0/1 |
| occupancy_detection | 40% | jar_full_complementary | remaining_nmae | 1 | 0.00108024 | 0/0/1 |
| occupancy_detection | 40% | jar_full_complementary | rho | 1 | 0.396507 | 0/0/1 |
| occupancy_detection | 40% | jar_full_complementary | max_group_loss | 1 | 0.00286189 | 0/0/1 |
| occupancy_detection | 40% | asts_jar | fixed_nmae | 1 | -0.000456857 | 1/0/0 |
| occupancy_detection | 40% | asts_jar | remaining_nmae | 1 | -0.00075945 | 1/0/0 |
| occupancy_detection | 40% | asts_jar | rho | 1 | 0.655517 | 0/0/1 |
| occupancy_detection | 40% | asts_jar | max_group_loss | 1 | 0.00473136 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_planned | fixed_nmae | 1 | 0.000750746 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_planned | remaining_nmae | 1 | 0.00124799 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_planned | rho | 1 | 0.367836 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_planned | max_group_loss | 1 | 0.00265494 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | fixed_nmae | 1 | 0.00376993 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | remaining_nmae | 1 | 0.0062669 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | rho | 1 | 3.57004 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | max_group_loss | 1 | 0.0257677 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | fixed_nmae | 1 | 0.00147307 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | remaining_nmae | 1 | 0.00244874 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | rho | 1 | 0.810355 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | max_group_loss | 1 | 0.00584894 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | fixed_nmae | 1 | -0.000742491 | 1/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | remaining_nmae | 1 | -0.00123427 | 1/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | rho | 1 | 0.452889 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | max_group_loss | 1 | 0.00326883 | 0/0/1 |
| room_occupancy | 40% | jar_full | fixed_nmae | 1 | 0.0325414 | 0/0/1 |
| room_occupancy | 40% | jar_full | remaining_nmae | 1 | 0.0542356 | 0/0/1 |
| room_occupancy | 40% | jar_full | rho | 1 | -12681.1 | 1/0/0 |
| room_occupancy | 40% | jar_full | max_group_loss | 1 | 0.0854721 | 0/0/1 |
| room_occupancy | 40% | jar_full_complementary | fixed_nmae | 1 | 0.0146751 | 0/0/1 |
| room_occupancy | 40% | jar_full_complementary | remaining_nmae | 1 | 0.0244585 | 0/0/1 |
| room_occupancy | 40% | jar_full_complementary | rho | 1 | -6741.74 | 1/0/0 |
| room_occupancy | 40% | jar_full_complementary | max_group_loss | 1 | 0.0570192 | 0/0/1 |
| room_occupancy | 40% | asts_jar | fixed_nmae | 1 | 0.00275844 | 0/0/1 |
| room_occupancy | 40% | asts_jar | remaining_nmae | 1 | 0.00459739 | 0/0/1 |
| room_occupancy | 40% | asts_jar | rho | 1 | 1188.21 | 0/0/1 |
| room_occupancy | 40% | asts_jar | max_group_loss | 1 | 0.00432757 | 0/0/1 |
| room_occupancy | 40% | asts_jar_planned | fixed_nmae | 1 | 0.006712 | 0/0/1 |
| room_occupancy | 40% | asts_jar_planned | remaining_nmae | 1 | 0.0111867 | 0/0/1 |
| room_occupancy | 40% | asts_jar_planned | rho | 1 | 9631.42 | 0/0/1 |
| room_occupancy | 40% | asts_jar_planned | max_group_loss | 1 | 0.011825 | 0/0/1 |
| room_occupancy | 40% | asts_jar_feedback | fixed_nmae | 1 | 0.00209962 | 0/0/1 |
| room_occupancy | 40% | asts_jar_feedback | remaining_nmae | 1 | 0.00349937 | 0/0/1 |
| room_occupancy | 40% | asts_jar_feedback | rho | 1 | 4540.34 | 0/0/1 |
| room_occupancy | 40% | asts_jar_feedback | max_group_loss | 1 | 0.0067168 | 0/0/1 |
| room_occupancy | 40% | asts_jar_feedback_planned | fixed_nmae | 1 | 0.00218889 | 0/0/1 |
| room_occupancy | 40% | asts_jar_feedback_planned | remaining_nmae | 1 | 0.00364814 | 0/0/1 |
| room_occupancy | 40% | asts_jar_feedback_planned | rho | 1 | 1730.76 | 0/0/1 |
| room_occupancy | 40% | asts_jar_feedback_planned | max_group_loss | 1 | 0.00357083 | 0/0/1 |
| room_occupancy | 40% | asts_jar_feedback_complementary | fixed_nmae | 1 | -0.000441572 | 1/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | remaining_nmae | 1 | -0.000735954 | 1/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | rho | 1 | -3468.86 | 1/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | max_group_loss | 1 | 0.00712125 | 0/0/1 |
| seoul_bike | 40% | jar_full | fixed_nmae | 1 | 0.141467 | 0/0/1 |
| seoul_bike | 40% | jar_full | remaining_nmae | 1 | 0.23557 | 0/0/1 |
| seoul_bike | 40% | jar_full | rho | 1 | 2.41334 | 0/0/1 |
| seoul_bike | 40% | jar_full | max_group_loss | 1 | 0.487645 | 0/0/1 |
| seoul_bike | 40% | jar_full_complementary | fixed_nmae | 1 | 0.0106231 | 0/0/1 |
| seoul_bike | 40% | jar_full_complementary | remaining_nmae | 1 | 0.0176895 | 0/0/1 |
| seoul_bike | 40% | jar_full_complementary | rho | 1 | 0.484505 | 0/0/1 |
| seoul_bike | 40% | jar_full_complementary | max_group_loss | 1 | 0.0426838 | 0/0/1 |
| seoul_bike | 40% | asts_jar | fixed_nmae | 1 | -0.00391367 | 1/0/0 |
| seoul_bike | 40% | asts_jar | remaining_nmae | 1 | -0.00651704 | 1/0/0 |
| seoul_bike | 40% | asts_jar | rho | 1 | 0.560002 | 0/0/1 |
| seoul_bike | 40% | asts_jar | max_group_loss | 1 | -0.0508898 | 1/0/0 |
| seoul_bike | 40% | asts_jar_planned | fixed_nmae | 1 | 0.00920808 | 0/0/1 |
| seoul_bike | 40% | asts_jar_planned | remaining_nmae | 1 | 0.0153333 | 0/0/1 |
| seoul_bike | 40% | asts_jar_planned | rho | 1 | 0.379641 | 0/0/1 |
| seoul_bike | 40% | asts_jar_planned | max_group_loss | 1 | 0.0312049 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback | fixed_nmae | 1 | 0.115484 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback | remaining_nmae | 1 | 0.192304 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback | rho | 1 | 3.7385 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback | max_group_loss | 1 | 0.199626 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_planned | fixed_nmae | 1 | 0.00833414 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_planned | remaining_nmae | 1 | 0.013878 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_planned | rho | 1 | 0.48242 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_planned | max_group_loss | 1 | 0.0284054 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_complementary | fixed_nmae | 1 | 0.0368068 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_complementary | remaining_nmae | 1 | 0.0612907 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_complementary | rho | 1 | 0.533237 | 0/0/1 |
| seoul_bike | 40% | asts_jar_feedback_complementary | max_group_loss | 1 | 0.0618682 | 0/0/1 |
| tetouan_power | 40% | jar_full | fixed_nmae | 1 | 0.0762883 | 0/0/1 |
| tetouan_power | 40% | jar_full | remaining_nmae | 1 | 0.127 | 0/0/1 |
| tetouan_power | 40% | jar_full | rho | 1 | 15.33 | 0/0/1 |
| tetouan_power | 40% | jar_full | max_group_loss | 1 | 0.187871 | 0/0/1 |
| tetouan_power | 40% | jar_full_complementary | fixed_nmae | 1 | 0.0324277 | 0/0/1 |
| tetouan_power | 40% | jar_full_complementary | remaining_nmae | 1 | 0.0539837 | 0/0/1 |
| tetouan_power | 40% | jar_full_complementary | rho | 1 | -0.551835 | 1/0/0 |
| tetouan_power | 40% | jar_full_complementary | max_group_loss | 1 | 0.0511179 | 0/0/1 |
| tetouan_power | 40% | asts_jar | fixed_nmae | 1 | -0.012978 | 1/0/0 |
| tetouan_power | 40% | asts_jar | remaining_nmae | 1 | -0.021605 | 1/0/0 |
| tetouan_power | 40% | asts_jar | rho | 1 | -1.80805 | 1/0/0 |
| tetouan_power | 40% | asts_jar | max_group_loss | 1 | -0.0340988 | 1/0/0 |
| tetouan_power | 40% | asts_jar_planned | fixed_nmae | 1 | -0.00527535 | 1/0/0 |
| tetouan_power | 40% | asts_jar_planned | remaining_nmae | 1 | -0.00878209 | 1/0/0 |
| tetouan_power | 40% | asts_jar_planned | rho | 1 | -0.930995 | 1/0/0 |
| tetouan_power | 40% | asts_jar_planned | max_group_loss | 1 | -0.00560802 | 1/0/0 |
| tetouan_power | 40% | asts_jar_feedback | fixed_nmae | 1 | 0.0209372 | 0/0/1 |
| tetouan_power | 40% | asts_jar_feedback | remaining_nmae | 1 | 0.034855 | 0/0/1 |
| tetouan_power | 40% | asts_jar_feedback | rho | 1 | 2.00865 | 0/0/1 |
| tetouan_power | 40% | asts_jar_feedback | max_group_loss | 1 | 0.0309319 | 0/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | fixed_nmae | 1 | -0.00494942 | 1/0/0 |
| tetouan_power | 40% | asts_jar_feedback_planned | remaining_nmae | 1 | -0.00823949 | 1/0/0 |
| tetouan_power | 40% | asts_jar_feedback_planned | rho | 1 | -0.615182 | 1/0/0 |
| tetouan_power | 40% | asts_jar_feedback_planned | max_group_loss | 1 | -0.00414885 | 1/0/0 |
| tetouan_power | 40% | asts_jar_feedback_complementary | fixed_nmae | 1 | 0.00506194 | 0/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | remaining_nmae | 1 | 0.00842681 | 0/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | rho | 1 | 2.46411 | 0/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | max_group_loss | 1 | 0.0392026 | 0/0/1 |

## 购买本身与重建更新的贡献

逐次购买的精确分解：初始 NMAE − 最终 NMAE = 新购位置的旧误差移除量 + 仍未购位置的误差改善量。两项使用同一个全表分母，并沿轨迹求和。前者是实测值回填直接消除的误差，后者可为负，表示重建更新损害了尚未购买部分。它们描述当前解码器下的实际轨迹；不能单独证明过拟合或因果机制。

| 数据集 | 预算 | 策略 | 初始 NMAE | 直接消除 | 未购部分改善 | 总改善 | 直接消除差值 vs Random | 未购改善差值 vs Random |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| har | 40% | random | 0.285408 | 0.0431122 | 0.223512 | 0.266625 | — | — |
| har | 40% | jar_full | 0.285408 | 0.04646 | 0.216887 | 0.263347 | 0.0033478 | -0.00662509 |
| har | 40% | jar_full_complementary | 0.285408 | 0.047453 | 0.217711 | 0.265164 | 0.0043408 | -0.00580178 |
| har | 40% | asts_jar | 0.285408 | 0.0446888 | 0.222934 | 0.267623 | 0.00157659 | -0.000577879 |
| har | 40% | asts_jar_planned | 0.285408 | 0.0418146 | 0.224976 | 0.26679 | -0.00129764 | 0.00146315 |
| har | 40% | asts_jar_feedback | 0.285408 | 0.044925 | 0.223676 | 0.268602 | 0.00181279 | 0.000164125 |
| har | 40% | asts_jar_feedback_planned | 0.285408 | 0.0416411 | 0.225876 | 0.267517 | -0.00147111 | 0.00236347 |
| har | 40% | asts_jar_feedback_complementary | 0.285408 | 0.0428321 | 0.224451 | 0.267283 | -0.000280145 | 0.000938416 |
| metro_traffic | 40% | random | 0.350778 | 0.0940204 | 0.171655 | 0.265675 | — | — |
| metro_traffic | 40% | jar_full | 0.350778 | 0.0805207 | 0.177161 | 0.257682 | -0.0134997 | 0.00550668 |
| metro_traffic | 40% | jar_full_complementary | 0.350778 | 0.0432198 | 0.156456 | 0.199676 | -0.0508006 | -0.0151987 |
| metro_traffic | 40% | asts_jar | 0.350778 | 0.146438 | 0.134966 | 0.281403 | 0.0524173 | -0.0366888 |
| metro_traffic | 40% | asts_jar_planned | 0.350778 | 0.0868542 | 0.163904 | 0.250758 | -0.00716623 | -0.00775029 |
| metro_traffic | 40% | asts_jar_feedback | 0.350778 | 0.198137 | 0.103933 | 0.30207 | 0.104117 | -0.0677218 |
| metro_traffic | 40% | asts_jar_feedback_planned | 0.350778 | 0.1415 | 0.128168 | 0.269669 | 0.04748 | -0.0434861 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 0.350778 | 0.0913824 | 0.149578 | 0.240961 | -0.002638 | -0.0220763 |
| movement_rss | 40% | random | 0.698029 | 0.202336 | 0.239914 | 0.44225 | — | — |
| movement_rss | 40% | jar_full | 0.698029 | 0.194877 | 0.245973 | 0.44085 | -0.0074592 | 0.00605891 |
| movement_rss | 40% | jar_full_complementary | 0.698029 | 0.220792 | 0.215567 | 0.436359 | 0.0184556 | -0.0243463 |
| movement_rss | 40% | asts_jar | 0.698029 | 0.172387 | 0.172879 | 0.345265 | -0.0299498 | -0.0670349 |
| movement_rss | 40% | asts_jar_planned | 0.698029 | 0.199065 | 0.242337 | 0.441402 | -0.00327146 | 0.00242291 |
| movement_rss | 40% | asts_jar_feedback | 0.698029 | 0.173326 | 0.191544 | 0.36487 | -0.0290102 | -0.0483697 |
| movement_rss | 40% | asts_jar_feedback_planned | 0.698029 | 0.17616 | 0.260468 | 0.436628 | -0.0261766 | 0.0205546 |
| movement_rss | 40% | asts_jar_feedback_complementary | 0.698029 | 0.181872 | 0.274059 | 0.455931 | -0.0204644 | 0.034145 |
| occupancy_detection | 40% | random | 0.225489 | 0.031849 | 0.178272 | 0.210121 | — | — |
| occupancy_detection | 40% | jar_full | 0.225489 | 0.0321715 | 0.147815 | 0.179987 | 0.000322494 | -0.030457 |
| occupancy_detection | 40% | jar_full_complementary | 0.225489 | 0.0305735 | 0.178898 | 0.209471 | -0.00127548 | 0.000625649 |
| occupancy_detection | 40% | asts_jar | 0.225489 | 0.0418007 | 0.168777 | 0.210578 | 0.00995171 | -0.00949486 |
| occupancy_detection | 40% | asts_jar_planned | 0.225489 | 0.0459091 | 0.163461 | 0.20937 | 0.0140601 | -0.0148108 |
| occupancy_detection | 40% | asts_jar_feedback | 0.225489 | 0.0565089 | 0.149842 | 0.206351 | 0.0246599 | -0.0284298 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 0.225489 | 0.0490606 | 0.159587 | 0.208648 | 0.0172116 | -0.0186847 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 0.225489 | 0.0288627 | 0.182001 | 0.210864 | -0.00298632 | 0.00372881 |
| room_occupancy | 40% | random | 0.620692 | 0.0709864 | 0.529961 | 0.600947 | — | — |
| room_occupancy | 40% | jar_full | 0.620692 | 0.120243 | 0.448163 | 0.568406 | 0.0492568 | -0.0817982 |
| room_occupancy | 40% | jar_full_complementary | 0.620692 | 0.0497718 | 0.536501 | 0.586272 | -0.0212146 | 0.00653955 |
| room_occupancy | 40% | asts_jar | 0.620692 | 0.0911185 | 0.50707 | 0.598189 | 0.0201321 | -0.0228905 |
| room_occupancy | 40% | asts_jar_planned | 0.620692 | 0.0919336 | 0.502302 | 0.594235 | 0.0209472 | -0.0276592 |
| room_occupancy | 40% | asts_jar_feedback | 0.620692 | 0.0867833 | 0.512064 | 0.598848 | 0.0157969 | -0.0178966 |
| room_occupancy | 40% | asts_jar_feedback_planned | 0.620692 | 0.0909584 | 0.5078 | 0.598758 | 0.019972 | -0.0221609 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 0.620692 | 0.0453167 | 0.556072 | 0.601389 | -0.0256697 | 0.0261113 |
| seoul_bike | 40% | random | 0.699911 | 0.151411 | 0.419169 | 0.57058 | — | — |
| seoul_bike | 40% | jar_full | 0.699911 | 0.233242 | 0.195872 | 0.429113 | 0.0818304 | -0.223297 |
| seoul_bike | 40% | jar_full_complementary | 0.699911 | 0.179927 | 0.38003 | 0.559957 | 0.0285161 | -0.0391392 |
| seoul_bike | 40% | asts_jar | 0.699911 | 0.196436 | 0.378057 | 0.574494 | 0.045025 | -0.0411113 |
| seoul_bike | 40% | asts_jar_planned | 0.699911 | 0.17014 | 0.391232 | 0.561372 | 0.0187291 | -0.0279372 |
| seoul_bike | 40% | asts_jar_feedback | 0.699911 | 0.18272 | 0.272376 | 0.455096 | 0.0313085 | -0.146792 |
| seoul_bike | 40% | asts_jar_feedback_planned | 0.699911 | 0.161678 | 0.400568 | 0.562246 | 0.0102665 | -0.0186006 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 0.699911 | 0.131626 | 0.402147 | 0.533773 | -0.0197852 | -0.0170216 |
| tetouan_power | 40% | random | 0.570442 | 0.113762 | 0.358783 | 0.472546 | — | — |
| tetouan_power | 40% | jar_full | 0.570442 | 0.167191 | 0.229066 | 0.396258 | 0.0534288 | -0.129717 |
| tetouan_power | 40% | jar_full_complementary | 0.570442 | 0.134513 | 0.305605 | 0.440118 | 0.0207509 | -0.0531786 |
| tetouan_power | 40% | asts_jar | 0.570442 | 0.182265 | 0.303258 | 0.485524 | 0.068503 | -0.055525 |
| tetouan_power | 40% | asts_jar_planned | 0.570442 | 0.143047 | 0.334774 | 0.477821 | 0.0292845 | -0.0240091 |
| tetouan_power | 40% | asts_jar_feedback | 0.570442 | 0.210083 | 0.241525 | 0.451609 | 0.0963208 | -0.117258 |
| tetouan_power | 40% | asts_jar_feedback_planned | 0.570442 | 0.172936 | 0.304559 | 0.477495 | 0.0591734 | -0.054224 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 0.570442 | 0.114159 | 0.353325 | 0.467484 | 0.000396771 | -0.00545871 |

## 缺失模式与覆盖

列覆盖差是各列已购比例的最大值减最小值；空间 HHI 是按归一化坐标划为 4×4 格后，各格已购单元占比的平方和（空集为零）。它们用于描述购买是否集中，没有普适的最佳值。按组覆盖比例保存在 source_means.csv/summary.json。

| 数据集 | 预算 | 策略 | 已购条目比例 | 已购单元比例 | 列覆盖差 | 空间 HHI |
|---|---:|---|---:|---:|---:|---:|
| har | 40% | random | 0.398438 | 0.398438 | 0 | 0.252595 |
| har | 40% | jar_full | 0.398438 | 0.398438 | 0 | 0.281815 |
| har | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0 | 0.281815 |
| har | 40% | asts_jar | 0.398438 | 0.398438 | 0 | 0.254902 |
| har | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0 | 0.251057 |
| har | 40% | asts_jar_feedback | 0.398438 | 0.398438 | 0 | 0.251057 |
| har | 40% | asts_jar_feedback_planned | 0.398438 | 0.398438 | 0 | 0.251826 |
| har | 40% | asts_jar_feedback_complementary | 0.398438 | 0.398438 | 0 | 0.255671 |
| metro_traffic | 40% | random | 0.4 | 0.4 | 0.0654762 | 0.0706491 |
| metro_traffic | 40% | jar_full | 0.4 | 0.4 | 0.22619 | 0.0768672 |
| metro_traffic | 40% | jar_full_complementary | 0.4 | 0.4 | 0.988095 | 0.0958581 |
| metro_traffic | 40% | asts_jar | 0.4 | 0.4 | 0.434524 | 0.101757 |
| metro_traffic | 40% | asts_jar_planned | 0.4 | 0.4 | 0.0654762 | 0.0793296 |
| metro_traffic | 40% | asts_jar_feedback | 0.4 | 0.4 | 1 | 0.193399 |
| metro_traffic | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0.470238 | 0.142414 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0.5 | 0.116408 |
| movement_rss | 40% | random | 0.4 | 0.4 | 0 | 0.289256 |
| movement_rss | 40% | jar_full | 0.4 | 0.4 | 0 | 0.285124 |
| movement_rss | 40% | jar_full_complementary | 0.4 | 0.4 | 0 | 0.252066 |
| movement_rss | 40% | asts_jar | 0.4 | 0.4 | 0 | 0.466942 |
| movement_rss | 40% | asts_jar_planned | 0.4 | 0.4 | 0 | 0.285124 |
| movement_rss | 40% | asts_jar_feedback | 0.4 | 0.4 | 0 | 0.466942 |
| movement_rss | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0 | 0.268595 |
| movement_rss | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0 | 0.322314 |
| occupancy_detection | 40% | random | 0.398438 | 0.398438 | 0.0703125 | 0.0663687 |
| occupancy_detection | 40% | jar_full | 0.398438 | 0.398438 | 0.46875 | 0.101836 |
| occupancy_detection | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0.375 | 0.0813149 |
| occupancy_detection | 40% | asts_jar | 0.398438 | 0.398438 | 0.1875 | 0.0643983 |
| occupancy_detection | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0.0859375 | 0.0728085 |
| occupancy_detection | 40% | asts_jar_feedback | 0.398438 | 0.398438 | 0.78125 | 0.101307 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 0.398438 | 0.398438 | 0.179688 | 0.0804498 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 0.398438 | 0.398438 | 0.0625 | 0.0655998 |
| room_occupancy | 40% | random | 0.4 | 0.4 | 0.1875 | 0.0679796 |
| room_occupancy | 40% | jar_full | 0.4 | 0.4 | 1 | 0.103353 |
| room_occupancy | 40% | jar_full_complementary | 0.4 | 0.4 | 1 | 0.0849067 |
| room_occupancy | 40% | asts_jar | 0.4 | 0.4 | 0.6875 | 0.0665148 |
| room_occupancy | 40% | asts_jar_planned | 0.4 | 0.4 | 0.53125 | 0.0801866 |
| room_occupancy | 40% | asts_jar_feedback | 0.4 | 0.4 | 0.5625 | 0.0826823 |
| room_occupancy | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0.46875 | 0.0736762 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0.3125 | 0.0700955 |
| seoul_bike | 40% | random | 0.399471 | 0.399471 | 0.125 | 0.0644106 |
| seoul_bike | 40% | jar_full | 0.399471 | 0.399471 | 0.636905 | 0.095714 |
| seoul_bike | 40% | jar_full_complementary | 0.399471 | 0.399471 | 0.464286 | 0.0785876 |
| seoul_bike | 40% | asts_jar | 0.399471 | 0.399471 | 0.571429 | 0.0662964 |
| seoul_bike | 40% | asts_jar_planned | 0.399471 | 0.399471 | 0.107143 | 0.0677108 |
| seoul_bike | 40% | asts_jar_feedback | 0.399471 | 0.399471 | 1 | 0.069054 |
| seoul_bike | 40% | asts_jar_feedback_planned | 0.399471 | 0.399471 | 0.244048 | 0.0655399 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 0.399471 | 0.399471 | 0.285714 | 0.0711263 |
| tetouan_power | 40% | random | 0.399306 | 0.399306 | 0.131944 | 0.0642344 |
| tetouan_power | 40% | jar_full | 0.399306 | 0.399306 | 0.465278 | 0.0839036 |
| tetouan_power | 40% | jar_full_complementary | 0.399306 | 0.399306 | 0.444444 | 0.072656 |
| tetouan_power | 40% | asts_jar | 0.399306 | 0.399306 | 0.25 | 0.0643573 |
| tetouan_power | 40% | asts_jar_planned | 0.399306 | 0.399306 | 0.166667 | 0.0730813 |
| tetouan_power | 40% | asts_jar_feedback | 0.399306 | 0.399306 | 0.875 | 0.0742344 |
| tetouan_power | 40% | asts_jar_feedback_planned | 0.399306 | 0.399306 | 0.277778 | 0.0683648 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 0.399306 | 0.399306 | 0.326389 | 0.0742911 |

## 缺失、失败与面板排除

排除的源记录-预算组合：0。完整主表条件于这些结果可用；故障原因和原始已完成证据保留，不能据此挑选有利源记录。

| 数据集 | 源记录 | 预算 | 不完整策略×种子 / 计划 |
|---|---|---:|---:|

| 数据集 | 源记录 | 种子 | 预算 | 策略 | 状态 | 原因 |
|---|---|---:|---:|---|---|---|
