# JAR 选点价值：控制变量诊断

本报告检验选点是否有效，不预设 JAR 优于 Random。所有指标来自未参与决策的离线真值；未运行、失败和不完整配对不填补为零。

记录任务 7/7；记录轨迹 28/28；缺失轨迹 0；状态计数 `{"completed": 28}`。
证据核验状态：`verified`。

## 比较条件

同一个源记录、选择种子和预算下，所有策略使用同一冻结解码器、初始观测、初始重建、任务和最终实付费用。一个源记录在某预算下只有所有预注册种子、所有策略均完成才进入主表。先在源记录内平均选择种子，再在数据集内等权平均源记录。源记录可能共享同一独立对象；选择种子不是独立训练种子。这里只报告描述统计，不计算置信区间、不作显著性判断、不计算跨数据集 rho 均值。

预算分别从相同初始状态运行；不同预算的轨迹不要求嵌套。预测世界按当前已购值重新条件化；这轮关闭候选兼容性拒绝与在线质量停止，与旧版端到端试验的运行协议不同。

| 策略 | 优化量 | 根风险估计 |
|---|---|---|
| random | uniform | — |
| jar_full | worst_group | learned_sigma |
| asts_jar | fitted_residual_ranking | — |
| asts_jar_planned | worst_group | learned_sigma |

global_ratio 是全局损失除以全局阈值；global_nmae 使用原始全局归一化绝对误差。同一任务的固定预算排序可能相同，但数值尺度与多步规划中的费用项不同，不能混称为同一干预。

## 完整配对的精度与组风险

NMAE、未购部分 NMAE、rho 和原始最差组损失越低越好。rho 使用原有组阈值；极小阈值会放大 rho，不能把 rho 下降自动解释为最差组的原始误差下降。

| 数据集 | 预算 | 策略 | 源记录 完成/计划 | 独立对象 | 种子行 | NMAE | 未购 NMAE | rho | 原始最差组损失 | 实付费用 |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| har | 40% | random | 1/1 | 1 | 1 | 0.0187833 | 0.0312243 | 0.520807 | 0.0286674 | 51 |
| har | 40% | jar_full | 1/1 | 1 | 1 | 0.0220606 | 0.0366722 | 0.628423 | 0.0290133 | 51 |
| har | 40% | asts_jar | 1/1 | 1 | 1 | 0.0177846 | 0.0295641 | 0.47954 | 0.0245508 | 51 |
| har | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.0186178 | 0.0309491 | 0.466893 | 0.0267243 | 51 |
| metro_traffic | 40% | random | 1/1 | 1 | 1 | 0.0851032 | 0.141839 | 10310.2 | 0.211964 | 336 |
| metro_traffic | 40% | jar_full | 1/1 | 1 | 1 | 0.0930962 | 0.15516 | 8287.58 | 0.254482 | 336 |
| metro_traffic | 40% | asts_jar | 1/1 | 1 | 1 | 0.0693747 | 0.115624 | 15172 | 0.124529 | 336 |
| metro_traffic | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.10002 | 0.1667 | 10973.4 | 0.266916 | 336 |
| movement_rss | 40% | random | 1/1 | 1 | 1 | 0.255779 | 0.426298 | 2.38407 | 0.361968 | 22 |
| movement_rss | 40% | jar_full | 1/1 | 1 | 1 | 0.257179 | 0.428632 | 2.11992 | 0.343966 | 22 |
| movement_rss | 40% | asts_jar | 1/1 | 1 | 1 | 0.352764 | 0.58794 | 3.54953 | 0.631384 | 22 |
| movement_rss | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.256628 | 0.427713 | 2.08945 | 0.400497 | 22 |
| occupancy_detection | 40% | random | 1/1 | 1 | 1 | 0.0153678 | 0.0255464 | 3.78547 | 0.0273225 | 204 |
| occupancy_detection | 40% | jar_full | 1/1 | 1 | 1 | 0.0455022 | 0.0756401 | 8.1055 | 0.138677 | 204 |
| occupancy_detection | 40% | asts_jar | 1/1 | 1 | 1 | 0.0149109 | 0.0247869 | 4.44098 | 0.0320539 | 204 |
| occupancy_detection | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.0161185 | 0.0267944 | 4.1533 | 0.0299775 | 204 |
| room_occupancy | 40% | random | 1/1 | 1 | 1 | 0.0197448 | 0.0329081 | 16709.6 | 0.0283815 | 192 |
| room_occupancy | 40% | jar_full | 1/1 | 1 | 1 | 0.0522862 | 0.0871436 | 4028.58 | 0.113854 | 192 |
| room_occupancy | 40% | asts_jar | 1/1 | 1 | 1 | 0.0225033 | 0.0375055 | 17897.8 | 0.032709 | 192 |
| room_occupancy | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.0264568 | 0.0440947 | 26341.1 | 0.0402065 | 192 |
| seoul_bike | 40% | random | 1/1 | 1 | 1 | 0.129331 | 0.215361 | 1.35653 | 0.217557 | 604 |
| seoul_bike | 40% | jar_full | 1/1 | 1 | 1 | 0.270798 | 0.450932 | 3.76987 | 0.705202 | 604 |
| seoul_bike | 40% | asts_jar | 1/1 | 1 | 1 | 0.125417 | 0.208844 | 1.91653 | 0.166667 | 604 |
| seoul_bike | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.138539 | 0.230695 | 1.73617 | 0.248762 | 604 |
| tetouan_power | 40% | random | 1/1 | 1 | 1 | 0.0978961 | 0.162972 | 7.91027 | 0.149183 | 460 |
| tetouan_power | 40% | jar_full | 1/1 | 1 | 1 | 0.174184 | 0.289972 | 23.2403 | 0.337055 | 460 |
| tetouan_power | 40% | asts_jar | 1/1 | 1 | 1 | 0.0849181 | 0.141367 | 6.10222 | 0.115084 | 460 |
| tetouan_power | 40% | asts_jar_planned | 1/1 | 1 | 1 | 0.0926208 | 0.154189 | 6.97928 | 0.143575 | 460 |

## 相对 Random 的配对差值

差值 = 策略 − Random；负误差差值表示策略更好。胜/平/负按源记录内选择种子平均后判断，不是按单个选择种子计票。数值平局容差为 1e-10 + 1e-8 × 两个值绝对值的较大者。

| 数据集 | 预算 | 策略 | 指标 | 配对源数 | 平均差值 | 胜/平/负 |
|---|---:|---|---|---:|---:|---:|
| har | 40% | jar_full | fixed_nmae | 1 | 0.00327729 | 0/0/1 |
| har | 40% | jar_full | remaining_nmae | 1 | 0.00544796 | 0/0/1 |
| har | 40% | jar_full | rho | 1 | 0.107616 | 0/0/1 |
| har | 40% | jar_full | max_group_loss | 1 | 0.000345973 | 0/0/1 |
| har | 40% | asts_jar | fixed_nmae | 1 | -0.000998711 | 1/0/0 |
| har | 40% | asts_jar | remaining_nmae | 1 | -0.0016602 | 1/0/0 |
| har | 40% | asts_jar | rho | 1 | -0.0412665 | 1/0/0 |
| har | 40% | asts_jar | max_group_loss | 1 | -0.00411658 | 1/0/0 |
| har | 40% | asts_jar_planned | fixed_nmae | 1 | -0.000165515 | 1/0/0 |
| har | 40% | asts_jar_planned | remaining_nmae | 1 | -0.000275141 | 1/0/0 |
| har | 40% | asts_jar_planned | rho | 1 | -0.0539142 | 1/0/0 |
| har | 40% | asts_jar_planned | max_group_loss | 1 | -0.00194301 | 1/0/0 |
| metro_traffic | 40% | jar_full | fixed_nmae | 1 | 0.00799302 | 0/0/1 |
| metro_traffic | 40% | jar_full | remaining_nmae | 1 | 0.0133217 | 0/0/1 |
| metro_traffic | 40% | jar_full | rho | 1 | -2022.59 | 1/0/0 |
| metro_traffic | 40% | jar_full | max_group_loss | 1 | 0.0425183 | 0/0/1 |
| metro_traffic | 40% | asts_jar | fixed_nmae | 1 | -0.0157285 | 1/0/0 |
| metro_traffic | 40% | asts_jar | remaining_nmae | 1 | -0.0262142 | 1/0/0 |
| metro_traffic | 40% | asts_jar | rho | 1 | 4861.79 | 0/0/1 |
| metro_traffic | 40% | asts_jar | max_group_loss | 1 | -0.0874344 | 1/0/0 |
| metro_traffic | 40% | asts_jar_planned | fixed_nmae | 1 | 0.0149165 | 0/0/1 |
| metro_traffic | 40% | asts_jar_planned | remaining_nmae | 1 | 0.0248609 | 0/0/1 |
| metro_traffic | 40% | asts_jar_planned | rho | 1 | 663.257 | 0/0/1 |
| metro_traffic | 40% | asts_jar_planned | max_group_loss | 1 | 0.054952 | 0/0/1 |
| movement_rss | 40% | jar_full | fixed_nmae | 1 | 0.0014003 | 0/0/1 |
| movement_rss | 40% | jar_full | remaining_nmae | 1 | 0.00233383 | 0/0/1 |
| movement_rss | 40% | jar_full | rho | 1 | -0.264155 | 1/0/0 |
| movement_rss | 40% | jar_full | max_group_loss | 1 | -0.018002 | 1/0/0 |
| movement_rss | 40% | asts_jar | fixed_nmae | 1 | 0.0969848 | 0/0/1 |
| movement_rss | 40% | asts_jar | remaining_nmae | 1 | 0.161641 | 0/0/1 |
| movement_rss | 40% | asts_jar | rho | 1 | 1.16546 | 0/0/1 |
| movement_rss | 40% | asts_jar | max_group_loss | 1 | 0.269416 | 0/0/1 |
| movement_rss | 40% | asts_jar_planned | fixed_nmae | 1 | 0.000848552 | 0/0/1 |
| movement_rss | 40% | asts_jar_planned | remaining_nmae | 1 | 0.00141425 | 0/0/1 |
| movement_rss | 40% | asts_jar_planned | rho | 1 | -0.29462 | 1/0/0 |
| movement_rss | 40% | asts_jar_planned | max_group_loss | 1 | 0.0385284 | 0/0/1 |
| occupancy_detection | 40% | jar_full | fixed_nmae | 1 | 0.0301345 | 0/0/1 |
| occupancy_detection | 40% | jar_full | remaining_nmae | 1 | 0.0500937 | 0/0/1 |
| occupancy_detection | 40% | jar_full | rho | 1 | 4.32003 | 0/0/1 |
| occupancy_detection | 40% | jar_full | max_group_loss | 1 | 0.111354 | 0/0/1 |
| occupancy_detection | 40% | asts_jar | fixed_nmae | 1 | -0.000456857 | 1/0/0 |
| occupancy_detection | 40% | asts_jar | remaining_nmae | 1 | -0.00075945 | 1/0/0 |
| occupancy_detection | 40% | asts_jar | rho | 1 | 0.655517 | 0/0/1 |
| occupancy_detection | 40% | asts_jar | max_group_loss | 1 | 0.00473136 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_planned | fixed_nmae | 1 | 0.000750746 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_planned | remaining_nmae | 1 | 0.00124799 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_planned | rho | 1 | 0.367836 | 0/0/1 |
| occupancy_detection | 40% | asts_jar_planned | max_group_loss | 1 | 0.00265494 | 0/0/1 |
| room_occupancy | 40% | jar_full | fixed_nmae | 1 | 0.0325414 | 0/0/1 |
| room_occupancy | 40% | jar_full | remaining_nmae | 1 | 0.0542356 | 0/0/1 |
| room_occupancy | 40% | jar_full | rho | 1 | -12681.1 | 1/0/0 |
| room_occupancy | 40% | jar_full | max_group_loss | 1 | 0.0854721 | 0/0/1 |
| room_occupancy | 40% | asts_jar | fixed_nmae | 1 | 0.00275844 | 0/0/1 |
| room_occupancy | 40% | asts_jar | remaining_nmae | 1 | 0.00459739 | 0/0/1 |
| room_occupancy | 40% | asts_jar | rho | 1 | 1188.21 | 0/0/1 |
| room_occupancy | 40% | asts_jar | max_group_loss | 1 | 0.00432757 | 0/0/1 |
| room_occupancy | 40% | asts_jar_planned | fixed_nmae | 1 | 0.006712 | 0/0/1 |
| room_occupancy | 40% | asts_jar_planned | remaining_nmae | 1 | 0.0111867 | 0/0/1 |
| room_occupancy | 40% | asts_jar_planned | rho | 1 | 9631.42 | 0/0/1 |
| room_occupancy | 40% | asts_jar_planned | max_group_loss | 1 | 0.011825 | 0/0/1 |
| seoul_bike | 40% | jar_full | fixed_nmae | 1 | 0.141467 | 0/0/1 |
| seoul_bike | 40% | jar_full | remaining_nmae | 1 | 0.23557 | 0/0/1 |
| seoul_bike | 40% | jar_full | rho | 1 | 2.41334 | 0/0/1 |
| seoul_bike | 40% | jar_full | max_group_loss | 1 | 0.487645 | 0/0/1 |
| seoul_bike | 40% | asts_jar | fixed_nmae | 1 | -0.00391367 | 1/0/0 |
| seoul_bike | 40% | asts_jar | remaining_nmae | 1 | -0.00651704 | 1/0/0 |
| seoul_bike | 40% | asts_jar | rho | 1 | 0.560002 | 0/0/1 |
| seoul_bike | 40% | asts_jar | max_group_loss | 1 | -0.0508898 | 1/0/0 |
| seoul_bike | 40% | asts_jar_planned | fixed_nmae | 1 | 0.00920808 | 0/0/1 |
| seoul_bike | 40% | asts_jar_planned | remaining_nmae | 1 | 0.0153333 | 0/0/1 |
| seoul_bike | 40% | asts_jar_planned | rho | 1 | 0.379641 | 0/0/1 |
| seoul_bike | 40% | asts_jar_planned | max_group_loss | 1 | 0.0312049 | 0/0/1 |
| tetouan_power | 40% | jar_full | fixed_nmae | 1 | 0.0762883 | 0/0/1 |
| tetouan_power | 40% | jar_full | remaining_nmae | 1 | 0.127 | 0/0/1 |
| tetouan_power | 40% | jar_full | rho | 1 | 15.33 | 0/0/1 |
| tetouan_power | 40% | jar_full | max_group_loss | 1 | 0.187871 | 0/0/1 |
| tetouan_power | 40% | asts_jar | fixed_nmae | 1 | -0.012978 | 1/0/0 |
| tetouan_power | 40% | asts_jar | remaining_nmae | 1 | -0.021605 | 1/0/0 |
| tetouan_power | 40% | asts_jar | rho | 1 | -1.80805 | 1/0/0 |
| tetouan_power | 40% | asts_jar | max_group_loss | 1 | -0.0340988 | 1/0/0 |
| tetouan_power | 40% | asts_jar_planned | fixed_nmae | 1 | -0.00527535 | 1/0/0 |
| tetouan_power | 40% | asts_jar_planned | remaining_nmae | 1 | -0.00878209 | 1/0/0 |
| tetouan_power | 40% | asts_jar_planned | rho | 1 | -0.930995 | 1/0/0 |
| tetouan_power | 40% | asts_jar_planned | max_group_loss | 1 | -0.00560802 | 1/0/0 |

## 购买本身与重建更新的贡献

逐次购买的精确分解：初始 NMAE − 最终 NMAE = 新购位置的旧误差移除量 + 仍未购位置的误差改善量。两项使用同一个全表分母，并沿轨迹求和。前者是实测值回填直接消除的误差，后者可为负，表示重建更新损害了尚未购买部分。它们描述当前解码器下的实际轨迹；不能单独证明过拟合或因果机制。

| 数据集 | 预算 | 策略 | 初始 NMAE | 直接消除 | 未购部分改善 | 总改善 | 直接消除差值 vs Random | 未购改善差值 vs Random |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| har | 40% | random | 0.285408 | 0.0431122 | 0.223512 | 0.266625 | — | — |
| har | 40% | jar_full | 0.285408 | 0.04646 | 0.216887 | 0.263347 | 0.0033478 | -0.00662509 |
| har | 40% | asts_jar | 0.285408 | 0.0446888 | 0.222934 | 0.267623 | 0.00157659 | -0.000577879 |
| har | 40% | asts_jar_planned | 0.285408 | 0.0418146 | 0.224976 | 0.26679 | -0.00129764 | 0.00146315 |
| metro_traffic | 40% | random | 0.350778 | 0.0940204 | 0.171655 | 0.265675 | — | — |
| metro_traffic | 40% | jar_full | 0.350778 | 0.0805207 | 0.177161 | 0.257682 | -0.0134997 | 0.00550668 |
| metro_traffic | 40% | asts_jar | 0.350778 | 0.146438 | 0.134966 | 0.281403 | 0.0524173 | -0.0366888 |
| metro_traffic | 40% | asts_jar_planned | 0.350778 | 0.0868542 | 0.163904 | 0.250758 | -0.00716623 | -0.00775029 |
| movement_rss | 40% | random | 0.698029 | 0.202336 | 0.239914 | 0.44225 | — | — |
| movement_rss | 40% | jar_full | 0.698029 | 0.194877 | 0.245973 | 0.44085 | -0.0074592 | 0.00605891 |
| movement_rss | 40% | asts_jar | 0.698029 | 0.172387 | 0.172879 | 0.345265 | -0.0299498 | -0.0670349 |
| movement_rss | 40% | asts_jar_planned | 0.698029 | 0.199065 | 0.242337 | 0.441402 | -0.00327146 | 0.00242291 |
| occupancy_detection | 40% | random | 0.225489 | 0.031849 | 0.178272 | 0.210121 | — | — |
| occupancy_detection | 40% | jar_full | 0.225489 | 0.0321715 | 0.147815 | 0.179987 | 0.000322494 | -0.030457 |
| occupancy_detection | 40% | asts_jar | 0.225489 | 0.0418007 | 0.168777 | 0.210578 | 0.00995171 | -0.00949486 |
| occupancy_detection | 40% | asts_jar_planned | 0.225489 | 0.0459091 | 0.163461 | 0.20937 | 0.0140601 | -0.0148108 |
| room_occupancy | 40% | random | 0.620692 | 0.0709864 | 0.529961 | 0.600947 | — | — |
| room_occupancy | 40% | jar_full | 0.620692 | 0.120243 | 0.448163 | 0.568406 | 0.0492568 | -0.0817982 |
| room_occupancy | 40% | asts_jar | 0.620692 | 0.0911185 | 0.50707 | 0.598189 | 0.0201321 | -0.0228905 |
| room_occupancy | 40% | asts_jar_planned | 0.620692 | 0.0919336 | 0.502302 | 0.594235 | 0.0209472 | -0.0276592 |
| seoul_bike | 40% | random | 0.699911 | 0.151411 | 0.419169 | 0.57058 | — | — |
| seoul_bike | 40% | jar_full | 0.699911 | 0.233242 | 0.195872 | 0.429113 | 0.0818304 | -0.223297 |
| seoul_bike | 40% | asts_jar | 0.699911 | 0.196436 | 0.378057 | 0.574494 | 0.045025 | -0.0411113 |
| seoul_bike | 40% | asts_jar_planned | 0.699911 | 0.17014 | 0.391232 | 0.561372 | 0.0187291 | -0.0279372 |
| tetouan_power | 40% | random | 0.570442 | 0.113762 | 0.358783 | 0.472546 | — | — |
| tetouan_power | 40% | jar_full | 0.570442 | 0.167191 | 0.229066 | 0.396258 | 0.0534288 | -0.129717 |
| tetouan_power | 40% | asts_jar | 0.570442 | 0.182265 | 0.303258 | 0.485524 | 0.068503 | -0.055525 |
| tetouan_power | 40% | asts_jar_planned | 0.570442 | 0.143047 | 0.334774 | 0.477821 | 0.0292845 | -0.0240091 |

## 缺失模式与覆盖

列覆盖差是各列已购比例的最大值减最小值；空间 HHI 是按归一化坐标划为 4×4 格后，各格已购单元占比的平方和（空集为零）。它们用于描述购买是否集中，没有普适的最佳值。按组覆盖比例保存在 source_means.csv/summary.json。

| 数据集 | 预算 | 策略 | 已购条目比例 | 已购单元比例 | 列覆盖差 | 空间 HHI |
|---|---:|---|---:|---:|---:|---:|
| har | 40% | random | 0.398438 | 0.398438 | 0 | 0.252595 |
| har | 40% | jar_full | 0.398438 | 0.398438 | 0 | 0.281815 |
| har | 40% | asts_jar | 0.398438 | 0.398438 | 0 | 0.254902 |
| har | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0 | 0.251057 |
| metro_traffic | 40% | random | 0.4 | 0.4 | 0.0654762 | 0.0706491 |
| metro_traffic | 40% | jar_full | 0.4 | 0.4 | 0.22619 | 0.0768672 |
| metro_traffic | 40% | asts_jar | 0.4 | 0.4 | 0.434524 | 0.101757 |
| metro_traffic | 40% | asts_jar_planned | 0.4 | 0.4 | 0.0654762 | 0.0793296 |
| movement_rss | 40% | random | 0.4 | 0.4 | 0 | 0.289256 |
| movement_rss | 40% | jar_full | 0.4 | 0.4 | 0 | 0.285124 |
| movement_rss | 40% | asts_jar | 0.4 | 0.4 | 0 | 0.466942 |
| movement_rss | 40% | asts_jar_planned | 0.4 | 0.4 | 0 | 0.285124 |
| occupancy_detection | 40% | random | 0.398438 | 0.398438 | 0.0703125 | 0.0663687 |
| occupancy_detection | 40% | jar_full | 0.398438 | 0.398438 | 0.46875 | 0.101836 |
| occupancy_detection | 40% | asts_jar | 0.398438 | 0.398438 | 0.1875 | 0.0643983 |
| occupancy_detection | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0.0859375 | 0.0728085 |
| room_occupancy | 40% | random | 0.4 | 0.4 | 0.1875 | 0.0679796 |
| room_occupancy | 40% | jar_full | 0.4 | 0.4 | 1 | 0.103353 |
| room_occupancy | 40% | asts_jar | 0.4 | 0.4 | 0.6875 | 0.0665148 |
| room_occupancy | 40% | asts_jar_planned | 0.4 | 0.4 | 0.53125 | 0.0801866 |
| seoul_bike | 40% | random | 0.399471 | 0.399471 | 0.125 | 0.0644106 |
| seoul_bike | 40% | jar_full | 0.399471 | 0.399471 | 0.636905 | 0.095714 |
| seoul_bike | 40% | asts_jar | 0.399471 | 0.399471 | 0.571429 | 0.0662964 |
| seoul_bike | 40% | asts_jar_planned | 0.399471 | 0.399471 | 0.107143 | 0.0677108 |
| tetouan_power | 40% | random | 0.399306 | 0.399306 | 0.131944 | 0.0642344 |
| tetouan_power | 40% | jar_full | 0.399306 | 0.399306 | 0.465278 | 0.0839036 |
| tetouan_power | 40% | asts_jar | 0.399306 | 0.399306 | 0.25 | 0.0643573 |
| tetouan_power | 40% | asts_jar_planned | 0.399306 | 0.399306 | 0.166667 | 0.0730813 |

## 缺失、失败与面板排除

排除的源记录-预算组合：0。完整主表条件于这些结果可用；故障原因和原始已完成证据保留，不能据此挑选有利源记录。

| 数据集 | 源记录 | 预算 | 不完整策略×种子 / 计划 |
|---|---|---:|---:|

| 数据集 | 源记录 | 种子 | 预算 | 策略 | 状态 | 原因 |
|---|---|---:|---:|---|---|---|
