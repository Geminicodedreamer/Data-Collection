# JAR 选点价值：控制变量诊断

本报告检验选点是否有效，不预设 JAR 优于 Random。所有指标来自未参与决策的离线真值；未运行、失败和不完整配对不填补为零。

记录任务 28/28；记录轨迹 504/504；缺失轨迹 0；状态计数 `{"completed": 504}`。
证据核验状态：`verified`。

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
| har | 20% | random | 2/2 | 2 | 4 | 0.353986 | 0.439905 | 9.55865 | 0.71409 | 25 |
| har | 20% | jar_full | 2/2 | 2 | 4 | 0.368193 | 0.45756 | 7.92964 | 0.627822 | 25 |
| har | 20% | jar_myopic | 2/2 | 2 | 4 | 0.382046 | 0.474775 | 8.07963 | 0.698296 | 25 |
| har | 20% | jar_global | 2/2 | 2 | 4 | 0.360093 | 0.447494 | 11.5486 | 0.697568 | 25 |
| har | 20% | jar_global_myopic | 2/2 | 2 | 4 | 0.354869 | 0.441002 | 11.2245 | 0.689377 | 25 |
| har | 20% | jar_variance | 2/2 | 2 | 4 | 0.374766 | 0.465728 | 8.30988 | 0.712574 | 25 |
| har | 20% | jar_no_impact | 2/2 | 2 | 4 | 0.353605 | 0.439431 | 8.19528 | 0.684757 | 25 |
| har | 20% | world_error_rho | 2/2 | 2 | 4 | 0.383778 | 0.476928 | 8.94287 | 0.69356 | 25 |
| har | 20% | world_error_global | 2/2 | 2 | 4 | 0.378544 | 0.470424 | 13.5798 | 0.797611 | 25 |
| har | 40% | random | 2/2 | 2 | 4 | 0.242661 | 0.403385 | 7.28519 | 0.512389 | 51 |
| har | 40% | jar_full | 2/2 | 2 | 4 | 0.247343 | 0.411167 | 5.7739 | 0.477068 | 51 |
| har | 40% | jar_myopic | 2/2 | 2 | 4 | 0.255996 | 0.425552 | 5.77853 | 0.478855 | 51 |
| har | 40% | jar_global | 2/2 | 2 | 4 | 0.25826 | 0.429315 | 11.6162 | 0.544389 | 51 |
| har | 40% | jar_global_myopic | 2/2 | 2 | 4 | 0.25871 | 0.430063 | 9.76512 | 0.548413 | 51 |
| har | 40% | jar_variance | 2/2 | 2 | 4 | 0.243208 | 0.404293 | 5.62745 | 0.47714 | 51 |
| har | 40% | jar_no_impact | 2/2 | 2 | 4 | 0.244498 | 0.406438 | 5.98302 | 0.472181 | 51 |
| har | 40% | world_error_rho | 2/2 | 2 | 4 | 0.282567 | 0.469722 | 6.93366 | 0.512672 | 51 |
| har | 40% | world_error_global | 2/2 | 2 | 4 | 0.262516 | 0.43639 | 12.7841 | 0.578666 | 51 |
| metro_traffic | 20% | random | 2/2 | 2 | 4 | 0.181432 | 0.22679 | 12528.9 | 0.444744 | 164.5 |
| metro_traffic | 20% | jar_full | 2/2 | 2 | 4 | 0.237691 | 0.297114 | 2548.99 | 0.58045 | 164.5 |
| metro_traffic | 20% | jar_myopic | 2/2 | 2 | 4 | 0.193293 | 0.241616 | 12626.6 | 0.512854 | 164.5 |
| metro_traffic | 20% | jar_global | 2/2 | 2 | 4 | 0.172116 | 0.215145 | 19228.1 | 0.403419 | 164.5 |
| metro_traffic | 20% | jar_global_myopic | 2/2 | 2 | 4 | 0.181775 | 0.227219 | 18371 | 0.431138 | 164.5 |
| metro_traffic | 20% | jar_variance | 2/2 | 2 | 4 | 0.241148 | 0.301435 | 9689.51 | 0.620949 | 164.5 |
| metro_traffic | 20% | jar_no_impact | 2/2 | 2 | 4 | 0.206206 | 0.257757 | 11293.6 | 0.538136 | 164.5 |
| metro_traffic | 20% | world_error_rho | 2/2 | 2 | 4 | 0.237691 | 0.297114 | 2548.99 | 0.58045 | 164.5 |
| metro_traffic | 20% | world_error_global | 2/2 | 2 | 4 | 0.180248 | 0.22531 | 16201.4 | 0.419503 | 164.5 |
| metro_traffic | 40% | random | 2/2 | 2 | 4 | 0.11668 | 0.194467 | 10058.7 | 0.271677 | 329 |
| metro_traffic | 40% | jar_full | 2/2 | 2 | 4 | 0.128864 | 0.214773 | 15211 | 0.354259 | 329 |
| metro_traffic | 40% | jar_myopic | 2/2 | 2 | 4 | 0.116695 | 0.194491 | 18611.6 | 0.288312 | 329 |
| metro_traffic | 40% | jar_global | 2/2 | 2 | 4 | 0.0952635 | 0.158772 | 19787 | 0.246806 | 329 |
| metro_traffic | 40% | jar_global_myopic | 2/2 | 2 | 4 | 0.104099 | 0.173499 | 18374.5 | 0.295369 | 329 |
| metro_traffic | 40% | jar_variance | 2/2 | 2 | 4 | 0.0876747 | 0.146125 | 17036.7 | 0.273384 | 329 |
| metro_traffic | 40% | jar_no_impact | 2/2 | 2 | 4 | 0.102782 | 0.171303 | 18873.6 | 0.285099 | 329 |
| metro_traffic | 40% | world_error_rho | 2/2 | 2 | 4 | 0.141945 | 0.236575 | 9276.43 | 0.395464 | 329 |
| metro_traffic | 40% | world_error_global | 2/2 | 2 | 4 | 0.106236 | 0.17706 | 19301 | 0.285122 | 329 |
| movement_rss | 20% | random | 2/2 | 1 | 4 | 0.35783 | 0.440795 | 3.1165 | 0.52527 | 8.5 |
| movement_rss | 20% | jar_full | 2/2 | 1 | 4 | 0.343497 | 0.423329 | 2.50056 | 0.463114 | 8.5 |
| movement_rss | 20% | jar_myopic | 2/2 | 1 | 4 | 0.348863 | 0.42954 | 2.70962 | 0.448718 | 8.5 |
| movement_rss | 20% | jar_global | 2/2 | 1 | 4 | 0.346987 | 0.427691 | 2.59767 | 0.475578 | 8.5 |
| movement_rss | 20% | jar_global_myopic | 2/2 | 1 | 4 | 0.365913 | 0.450673 | 2.81175 | 0.533699 | 8.5 |
| movement_rss | 20% | jar_variance | 2/2 | 1 | 4 | 0.342644 | 0.422463 | 2.62459 | 0.457763 | 8.5 |
| movement_rss | 20% | jar_no_impact | 2/2 | 1 | 4 | 0.348751 | 0.429751 | 2.66579 | 0.452564 | 8.5 |
| movement_rss | 20% | world_error_rho | 2/2 | 1 | 4 | 0.354608 | 0.437099 | 2.82081 | 0.520096 | 8.5 |
| movement_rss | 20% | world_error_global | 2/2 | 1 | 4 | 0.351223 | 0.432687 | 2.87703 | 0.493602 | 8.5 |
| movement_rss | 40% | random | 2/2 | 1 | 4 | 0.259388 | 0.426033 | 2.29294 | 0.375597 | 17.5 |
| movement_rss | 40% | jar_full | 2/2 | 1 | 4 | 0.250952 | 0.41245 | 1.95356 | 0.346687 | 17.5 |
| movement_rss | 40% | jar_myopic | 2/2 | 1 | 4 | 0.259482 | 0.426693 | 2.07668 | 0.370002 | 17.5 |
| movement_rss | 40% | jar_global | 2/2 | 1 | 4 | 0.257195 | 0.422372 | 2.21653 | 0.389688 | 17.5 |
| movement_rss | 40% | jar_global_myopic | 2/2 | 1 | 4 | 0.253782 | 0.416818 | 2.00465 | 0.360784 | 17.5 |
| movement_rss | 40% | jar_variance | 2/2 | 1 | 4 | 0.257235 | 0.422512 | 1.7589 | 0.33306 | 17.5 |
| movement_rss | 40% | jar_no_impact | 2/2 | 1 | 4 | 0.251884 | 0.413837 | 1.92931 | 0.35964 | 17.5 |
| movement_rss | 40% | world_error_rho | 2/2 | 1 | 4 | 0.245082 | 0.402992 | 1.75243 | 0.339273 | 17.5 |
| movement_rss | 40% | world_error_global | 2/2 | 1 | 4 | 0.25132 | 0.412923 | 1.90546 | 0.366339 | 17.5 |
| occupancy_detection | 20% | random | 2/2 | 1 | 4 | 0.040448 | 0.0505107 | 6.708 | 0.0687744 | 102 |
| occupancy_detection | 20% | jar_full | 2/2 | 1 | 4 | 0.0541171 | 0.0675803 | 8.87046 | 0.0897979 | 102 |
| occupancy_detection | 20% | jar_myopic | 2/2 | 1 | 4 | 0.0707372 | 0.0883352 | 9.56763 | 0.151103 | 102 |
| occupancy_detection | 20% | jar_global | 2/2 | 1 | 4 | 0.0497034 | 0.0620687 | 10.868 | 0.0966587 | 102 |
| occupancy_detection | 20% | jar_global_myopic | 2/2 | 1 | 4 | 0.0522091 | 0.0651977 | 9.0673 | 0.100488 | 102 |
| occupancy_detection | 20% | jar_variance | 2/2 | 1 | 4 | 0.482708 | 0.602796 | 98.3336 | 1.01174 | 102 |
| occupancy_detection | 20% | jar_no_impact | 2/2 | 1 | 4 | 0.0600637 | 0.0750063 | 10.5051 | 0.11296 | 102 |
| occupancy_detection | 20% | world_error_rho | 2/2 | 1 | 4 | 0.0707372 | 0.0883352 | 9.56763 | 0.151103 | 102 |
| occupancy_detection | 20% | world_error_global | 2/2 | 1 | 4 | 0.0698456 | 0.0872219 | 10.1996 | 0.164676 | 102 |
| occupancy_detection | 40% | random | 2/2 | 1 | 4 | 0.0260212 | 0.043256 | 4.54684 | 0.0482447 | 204 |
| occupancy_detection | 40% | jar_full | 2/2 | 1 | 4 | 0.0499698 | 0.0830668 | 8.71903 | 0.110554 | 204 |
| occupancy_detection | 40% | jar_myopic | 2/2 | 1 | 4 | 0.0371577 | 0.0617687 | 6.2313 | 0.087338 | 204 |
| occupancy_detection | 40% | jar_global | 2/2 | 1 | 4 | 0.0314059 | 0.0522072 | 7.30503 | 0.0574923 | 204 |
| occupancy_detection | 40% | jar_global_myopic | 2/2 | 1 | 4 | 0.0308923 | 0.0513535 | 6.09445 | 0.0583654 | 204 |
| occupancy_detection | 40% | jar_variance | 2/2 | 1 | 4 | 0.0708139 | 0.117717 | 13.5045 | 0.133748 | 204 |
| occupancy_detection | 40% | jar_no_impact | 2/2 | 1 | 4 | 0.0476461 | 0.0792039 | 7.88991 | 0.11937 | 204 |
| occupancy_detection | 40% | world_error_rho | 2/2 | 1 | 4 | 0.0421444 | 0.0700582 | 7.28608 | 0.0987711 | 204 |
| occupancy_detection | 40% | world_error_global | 2/2 | 1 | 4 | 0.0415844 | 0.0691274 | 6.02778 | 0.0680022 | 204 |
| room_occupancy | 20% | random | 2/2 | 1 | 4 | 0.0819896 | 0.102487 | 130450 | 0.140623 | 60 |
| room_occupancy | 20% | jar_full | 2/2 | 1 | 4 | 0.127282 | 0.159103 | 130961 | 0.263998 | 60 |
| room_occupancy | 20% | jar_myopic | 2/2 | 1 | 4 | 0.135887 | 0.169859 | 118745 | 0.315734 | 60 |
| room_occupancy | 20% | jar_global | 2/2 | 1 | 4 | 0.10336 | 0.129199 | 95197.8 | 0.227945 | 60 |
| room_occupancy | 20% | jar_global_myopic | 2/2 | 1 | 4 | 0.103069 | 0.128836 | 86462.2 | 0.227952 | 60 |
| room_occupancy | 20% | jar_variance | 2/2 | 1 | 4 | 0.146917 | 0.183646 | 73434.5 | 0.387023 | 60 |
| room_occupancy | 20% | jar_no_impact | 2/2 | 1 | 4 | 0.109211 | 0.136514 | 56933.1 | 0.278299 | 60 |
| room_occupancy | 20% | world_error_rho | 2/2 | 1 | 4 | 0.131884 | 0.164855 | 121805 | 0.268389 | 60 |
| room_occupancy | 20% | world_error_global | 2/2 | 1 | 4 | 0.113423 | 0.141778 | 60827.9 | 0.298179 | 60 |
| room_occupancy | 40% | random | 2/2 | 1 | 4 | 0.0353445 | 0.0589074 | 41845.7 | 0.0588261 | 120 |
| room_occupancy | 40% | jar_full | 2/2 | 1 | 4 | 0.132965 | 0.221608 | 3716.91 | 0.405023 | 120 |
| room_occupancy | 40% | jar_myopic | 2/2 | 1 | 4 | 0.11431 | 0.190516 | 6333.16 | 0.355001 | 120 |
| room_occupancy | 40% | jar_global | 2/2 | 1 | 4 | 0.0731515 | 0.121919 | 65298.6 | 0.176824 | 120 |
| room_occupancy | 40% | jar_global_myopic | 2/2 | 1 | 4 | 0.0411805 | 0.0686341 | 40944.7 | 0.0694661 | 120 |
| room_occupancy | 40% | jar_variance | 2/2 | 1 | 4 | 0.127979 | 0.213299 | 54430.3 | 0.394642 | 120 |
| room_occupancy | 40% | jar_no_impact | 2/2 | 1 | 4 | 0.0674583 | 0.11243 | 20182 | 0.176832 | 120 |
| room_occupancy | 40% | world_error_rho | 2/2 | 1 | 4 | 0.0989913 | 0.164985 | 8290.84 | 0.264463 | 120 |
| room_occupancy | 40% | world_error_global | 2/2 | 1 | 4 | 0.0991638 | 0.165273 | 30638.7 | 0.306507 | 120 |
| seoul_bike | 20% | random | 2/2 | 2 | 4 | 0.2054 | 0.256666 | 2.70613 | 0.360604 | 302 |
| seoul_bike | 20% | jar_full | 2/2 | 2 | 4 | 0.682363 | 0.852672 | 8.12097 | 1.11569 | 302 |
| seoul_bike | 20% | jar_myopic | 2/2 | 2 | 4 | 0.682363 | 0.852672 | 8.12097 | 1.11569 | 302 |
| seoul_bike | 20% | jar_global | 2/2 | 2 | 4 | 0.294605 | 0.368134 | 4.31357 | 0.572567 | 302 |
| seoul_bike | 20% | jar_global_myopic | 2/2 | 2 | 4 | 0.290456 | 0.362951 | 4.90757 | 0.509445 | 302 |
| seoul_bike | 20% | jar_variance | 2/2 | 2 | 4 | 0.304661 | 0.3807 | 4.61796 | 0.532608 | 302 |
| seoul_bike | 20% | jar_no_impact | 2/2 | 2 | 4 | 0.233262 | 0.291481 | 3.12196 | 0.373203 | 302 |
| seoul_bike | 20% | world_error_rho | 2/2 | 2 | 4 | 0.616765 | 0.770702 | 7.19251 | 0.927633 | 302 |
| seoul_bike | 20% | world_error_global | 2/2 | 2 | 4 | 0.289131 | 0.361294 | 5.17127 | 0.498518 | 302 |
| seoul_bike | 40% | random | 2/2 | 2 | 4 | 0.138262 | 0.230234 | 1.92312 | 0.230714 | 604 |
| seoul_bike | 40% | jar_full | 2/2 | 2 | 4 | 0.204145 | 0.339942 | 2.72216 | 0.422795 | 604 |
| seoul_bike | 40% | jar_myopic | 2/2 | 2 | 4 | 0.308583 | 0.513851 | 4.3723 | 0.783174 | 604 |
| seoul_bike | 40% | jar_global | 2/2 | 2 | 4 | 0.180673 | 0.300857 | 3.28106 | 0.435608 | 604 |
| seoul_bike | 40% | jar_global_myopic | 2/2 | 2 | 4 | 0.172372 | 0.287033 | 3.08759 | 0.393847 | 604 |
| seoul_bike | 40% | jar_variance | 2/2 | 2 | 4 | 0.178965 | 0.298012 | 2.76774 | 0.422663 | 604 |
| seoul_bike | 40% | jar_no_impact | 2/2 | 2 | 4 | 0.140716 | 0.234319 | 1.68966 | 0.262958 | 604 |
| seoul_bike | 40% | world_error_rho | 2/2 | 2 | 4 | 0.25134 | 0.418531 | 3.73095 | 0.663201 | 604 |
| seoul_bike | 40% | world_error_global | 2/2 | 2 | 4 | 0.172026 | 0.286458 | 3.2779 | 0.388044 | 604 |
| tetouan_power | 20% | random | 2/2 | 1 | 4 | 0.1298 | 0.16218 | 10.8733 | 0.189549 | 230 |
| tetouan_power | 20% | jar_full | 2/2 | 1 | 4 | 0.501819 | 0.627001 | 63.5375 | 1.28813 | 230 |
| tetouan_power | 20% | jar_myopic | 2/2 | 1 | 4 | 0.305109 | 0.38122 | 48.8825 | 0.708946 | 230 |
| tetouan_power | 20% | jar_global | 2/2 | 1 | 4 | 0.223032 | 0.278668 | 30.8162 | 0.499237 | 230 |
| tetouan_power | 20% | jar_global_myopic | 2/2 | 1 | 4 | 0.233134 | 0.291291 | 33.787 | 0.506745 | 230 |
| tetouan_power | 20% | jar_variance | 2/2 | 1 | 4 | 0.448363 | 0.560211 | 42.5637 | 0.851213 | 230 |
| tetouan_power | 20% | jar_no_impact | 2/2 | 1 | 4 | 0.317917 | 0.397224 | 30.2307 | 0.50518 | 230 |
| tetouan_power | 20% | world_error_rho | 2/2 | 1 | 4 | 0.489458 | 0.611557 | 58.0114 | 1.26886 | 230 |
| tetouan_power | 20% | world_error_global | 2/2 | 1 | 4 | 0.350352 | 0.43775 | 50.3938 | 0.799312 | 230 |
| tetouan_power | 40% | random | 2/2 | 1 | 4 | 0.0840795 | 0.139971 | 7.30346 | 0.123108 | 460 |
| tetouan_power | 40% | jar_full | 2/2 | 1 | 4 | 0.150922 | 0.251245 | 15.1193 | 0.298418 | 460 |
| tetouan_power | 40% | jar_myopic | 2/2 | 1 | 4 | 0.135295 | 0.225231 | 13.9579 | 0.238788 | 460 |
| tetouan_power | 40% | jar_global | 2/2 | 1 | 4 | 0.128518 | 0.213948 | 14.5017 | 0.235605 | 460 |
| tetouan_power | 40% | jar_global_myopic | 2/2 | 1 | 4 | 0.189079 | 0.314767 | 26.3592 | 0.403184 | 460 |
| tetouan_power | 40% | jar_variance | 2/2 | 1 | 4 | 0.194915 | 0.324482 | 18.0482 | 0.320569 | 460 |
| tetouan_power | 40% | jar_no_impact | 2/2 | 1 | 4 | 0.152761 | 0.254307 | 15.0064 | 0.27514 | 460 |
| tetouan_power | 40% | world_error_rho | 2/2 | 1 | 4 | 0.270031 | 0.449532 | 23.1696 | 0.514505 | 460 |
| tetouan_power | 40% | world_error_global | 2/2 | 1 | 4 | 0.178401 | 0.296992 | 18.9564 | 0.394196 | 460 |

## 相对 Random 的配对差值

差值 = 策略 − Random；负误差差值表示策略更好。胜/平/负按源记录内选择种子平均后判断，不是按单个选择种子计票。数值平局容差为 1e-10 + 1e-8 × 两个值绝对值的较大者。

| 数据集 | 预算 | 策略 | 指标 | 配对源数 | 平均差值 | 胜/平/负 |
|---|---:|---|---|---:|---:|---:|
| har | 20% | jar_full | fixed_nmae | 2 | 0.014207 | 1/0/1 |
| har | 20% | jar_full | remaining_nmae | 2 | 0.0176553 | 1/0/1 |
| har | 20% | jar_full | rho | 2 | -1.62901 | 1/0/1 |
| har | 20% | jar_full | max_group_loss | 2 | -0.0862674 | 1/0/1 |
| har | 20% | jar_myopic | fixed_nmae | 2 | 0.0280599 | 0/0/2 |
| har | 20% | jar_myopic | remaining_nmae | 2 | 0.0348706 | 0/0/2 |
| har | 20% | jar_myopic | rho | 2 | -1.47902 | 1/0/1 |
| har | 20% | jar_myopic | max_group_loss | 2 | -0.0157937 | 1/0/1 |
| har | 20% | jar_global | fixed_nmae | 2 | 0.00610714 | 1/0/1 |
| har | 20% | jar_global | remaining_nmae | 2 | 0.00758945 | 1/0/1 |
| har | 20% | jar_global | rho | 2 | 1.99 | 0/0/2 |
| har | 20% | jar_global | max_group_loss | 2 | -0.0165215 | 1/0/1 |
| har | 20% | jar_global_myopic | fixed_nmae | 2 | 0.000882751 | 1/0/1 |
| har | 20% | jar_global_myopic | remaining_nmae | 2 | 0.00109701 | 1/0/1 |
| har | 20% | jar_global_myopic | rho | 2 | 1.66584 | 0/0/2 |
| har | 20% | jar_global_myopic | max_group_loss | 2 | -0.024713 | 1/0/1 |
| har | 20% | jar_variance | fixed_nmae | 2 | 0.0207797 | 0/0/2 |
| har | 20% | jar_variance | remaining_nmae | 2 | 0.0258233 | 0/0/2 |
| har | 20% | jar_variance | rho | 2 | -1.24877 | 1/0/1 |
| har | 20% | jar_variance | max_group_loss | 2 | -0.00151564 | 1/0/1 |
| har | 20% | jar_no_impact | fixed_nmae | 2 | -0.000381047 | 1/0/1 |
| har | 20% | jar_no_impact | remaining_nmae | 2 | -0.000473534 | 1/0/1 |
| har | 20% | jar_no_impact | rho | 2 | -1.36337 | 1/0/1 |
| har | 20% | jar_no_impact | max_group_loss | 2 | -0.0293328 | 1/0/1 |
| har | 20% | world_error_rho | fixed_nmae | 2 | 0.0297918 | 0/0/2 |
| har | 20% | world_error_rho | remaining_nmae | 2 | 0.0370229 | 0/0/2 |
| har | 20% | world_error_rho | rho | 2 | -0.615778 | 1/0/1 |
| har | 20% | world_error_rho | max_group_loss | 2 | -0.0205297 | 1/0/1 |
| har | 20% | world_error_global | fixed_nmae | 2 | 0.0245584 | 0/0/2 |
| har | 20% | world_error_global | remaining_nmae | 2 | 0.0305191 | 0/0/2 |
| har | 20% | world_error_global | rho | 2 | 4.02119 | 0/0/2 |
| har | 20% | world_error_global | max_group_loss | 2 | 0.083521 | 0/0/2 |
| har | 40% | jar_full | fixed_nmae | 2 | 0.0046817 | 0/0/2 |
| har | 40% | jar_full | remaining_nmae | 2 | 0.00778257 | 0/0/2 |
| har | 40% | jar_full | rho | 2 | -1.51129 | 1/0/1 |
| har | 40% | jar_full | max_group_loss | 2 | -0.0353204 | 1/0/1 |
| har | 40% | jar_myopic | fixed_nmae | 2 | 0.0133347 | 0/0/2 |
| har | 40% | jar_myopic | remaining_nmae | 2 | 0.0221668 | 0/0/2 |
| har | 40% | jar_myopic | rho | 2 | -1.50666 | 1/0/1 |
| har | 40% | jar_myopic | max_group_loss | 2 | -0.0335332 | 1/0/1 |
| har | 40% | jar_global | fixed_nmae | 2 | 0.0155984 | 0/0/2 |
| har | 40% | jar_global | remaining_nmae | 2 | 0.0259297 | 0/0/2 |
| har | 40% | jar_global | rho | 2 | 4.33104 | 0/0/2 |
| har | 40% | jar_global | max_group_loss | 2 | 0.0320009 | 0/0/2 |
| har | 40% | jar_global_myopic | fixed_nmae | 2 | 0.0160485 | 0/0/2 |
| har | 40% | jar_global_myopic | remaining_nmae | 2 | 0.026678 | 0/0/2 |
| har | 40% | jar_global_myopic | rho | 2 | 2.47993 | 0/0/2 |
| har | 40% | jar_global_myopic | max_group_loss | 2 | 0.0360247 | 0/0/2 |
| har | 40% | jar_variance | fixed_nmae | 2 | 0.000546597 | 1/0/1 |
| har | 40% | jar_variance | remaining_nmae | 2 | 0.000908629 | 1/0/1 |
| har | 40% | jar_variance | rho | 2 | -1.65774 | 1/0/1 |
| har | 40% | jar_variance | max_group_loss | 2 | -0.0352488 | 1/0/1 |
| har | 40% | jar_no_impact | fixed_nmae | 2 | 0.00183679 | 0/0/2 |
| har | 40% | jar_no_impact | remaining_nmae | 2 | 0.00305336 | 0/0/2 |
| har | 40% | jar_no_impact | rho | 2 | -1.30217 | 2/0/0 |
| har | 40% | jar_no_impact | max_group_loss | 2 | -0.0402079 | 1/0/1 |
| har | 40% | world_error_rho | fixed_nmae | 2 | 0.0399058 | 0/0/2 |
| har | 40% | world_error_rho | remaining_nmae | 2 | 0.066337 | 0/0/2 |
| har | 40% | world_error_rho | rho | 2 | -0.35153 | 1/0/1 |
| har | 40% | world_error_rho | max_group_loss | 2 | 0.000283609 | 1/0/1 |
| har | 40% | world_error_global | fixed_nmae | 2 | 0.0198548 | 0/0/2 |
| har | 40% | world_error_global | remaining_nmae | 2 | 0.0330053 | 0/0/2 |
| har | 40% | world_error_global | rho | 2 | 5.49892 | 0/0/2 |
| har | 40% | world_error_global | max_group_loss | 2 | 0.0662774 | 0/0/2 |
| metro_traffic | 20% | jar_full | fixed_nmae | 2 | 0.0562593 | 0/0/2 |
| metro_traffic | 20% | jar_full | remaining_nmae | 2 | 0.0703241 | 0/0/2 |
| metro_traffic | 20% | jar_full | rho | 2 | -9979.9 | 2/0/0 |
| metro_traffic | 20% | jar_full | max_group_loss | 2 | 0.135706 | 0/0/2 |
| metro_traffic | 20% | jar_myopic | fixed_nmae | 2 | 0.0118608 | 1/0/1 |
| metro_traffic | 20% | jar_myopic | remaining_nmae | 2 | 0.014826 | 1/0/1 |
| metro_traffic | 20% | jar_myopic | rho | 2 | 97.6968 | 1/0/1 |
| metro_traffic | 20% | jar_myopic | max_group_loss | 2 | 0.0681103 | 1/0/1 |
| metro_traffic | 20% | jar_global | fixed_nmae | 2 | -0.0093157 | 1/0/1 |
| metro_traffic | 20% | jar_global | remaining_nmae | 2 | -0.0116446 | 1/0/1 |
| metro_traffic | 20% | jar_global | rho | 2 | 6699.21 | 0/0/2 |
| metro_traffic | 20% | jar_global | max_group_loss | 2 | -0.0413256 | 1/0/1 |
| metro_traffic | 20% | jar_global_myopic | fixed_nmae | 2 | 0.000343551 | 1/0/1 |
| metro_traffic | 20% | jar_global_myopic | remaining_nmae | 2 | 0.000429439 | 1/0/1 |
| metro_traffic | 20% | jar_global_myopic | rho | 2 | 5842.13 | 0/0/2 |
| metro_traffic | 20% | jar_global_myopic | max_group_loss | 2 | -0.0136058 | 1/0/1 |
| metro_traffic | 20% | jar_variance | fixed_nmae | 2 | 0.0597166 | 0/0/2 |
| metro_traffic | 20% | jar_variance | remaining_nmae | 2 | 0.0746457 | 0/0/2 |
| metro_traffic | 20% | jar_variance | rho | 2 | -2839.37 | 2/0/0 |
| metro_traffic | 20% | jar_variance | max_group_loss | 2 | 0.176205 | 0/0/2 |
| metro_traffic | 20% | jar_no_impact | fixed_nmae | 2 | 0.0247739 | 0/0/2 |
| metro_traffic | 20% | jar_no_impact | remaining_nmae | 2 | 0.0309674 | 0/0/2 |
| metro_traffic | 20% | jar_no_impact | rho | 2 | -1235.31 | 1/0/1 |
| metro_traffic | 20% | jar_no_impact | max_group_loss | 2 | 0.0933921 | 0/0/2 |
| metro_traffic | 20% | world_error_rho | fixed_nmae | 2 | 0.0562593 | 0/0/2 |
| metro_traffic | 20% | world_error_rho | remaining_nmae | 2 | 0.0703241 | 0/0/2 |
| metro_traffic | 20% | world_error_rho | rho | 2 | -9979.9 | 2/0/0 |
| metro_traffic | 20% | world_error_rho | max_group_loss | 2 | 0.135706 | 0/0/2 |
| metro_traffic | 20% | world_error_global | fixed_nmae | 2 | -0.00118412 | 2/0/0 |
| metro_traffic | 20% | world_error_global | remaining_nmae | 2 | -0.00148015 | 2/0/0 |
| metro_traffic | 20% | world_error_global | rho | 2 | 3672.49 | 1/0/1 |
| metro_traffic | 20% | world_error_global | max_group_loss | 2 | -0.0252411 | 1/0/1 |
| metro_traffic | 40% | jar_full | fixed_nmae | 2 | 0.0121836 | 1/0/1 |
| metro_traffic | 40% | jar_full | remaining_nmae | 2 | 0.020306 | 1/0/1 |
| metro_traffic | 40% | jar_full | rho | 2 | 5152.36 | 0/0/2 |
| metro_traffic | 40% | jar_full | max_group_loss | 2 | 0.0825814 | 0/0/2 |
| metro_traffic | 40% | jar_myopic | fixed_nmae | 2 | 1.46831e-05 | 1/0/1 |
| metro_traffic | 40% | jar_myopic | remaining_nmae | 2 | 2.44718e-05 | 1/0/1 |
| metro_traffic | 40% | jar_myopic | rho | 2 | 8552.96 | 0/0/2 |
| metro_traffic | 40% | jar_myopic | max_group_loss | 2 | 0.016635 | 0/0/2 |
| metro_traffic | 40% | jar_global | fixed_nmae | 2 | -0.0214167 | 1/0/1 |
| metro_traffic | 40% | jar_global | remaining_nmae | 2 | -0.0356944 | 1/0/1 |
| metro_traffic | 40% | jar_global | rho | 2 | 9728.33 | 0/0/2 |
| metro_traffic | 40% | jar_global | max_group_loss | 2 | -0.0248709 | 1/0/1 |
| metro_traffic | 40% | jar_global_myopic | fixed_nmae | 2 | -0.012581 | 1/0/1 |
| metro_traffic | 40% | jar_global_myopic | remaining_nmae | 2 | -0.0209683 | 1/0/1 |
| metro_traffic | 40% | jar_global_myopic | rho | 2 | 8315.79 | 0/0/2 |
| metro_traffic | 40% | jar_global_myopic | max_group_loss | 2 | 0.0236919 | 1/0/1 |
| metro_traffic | 40% | jar_variance | fixed_nmae | 2 | -0.0290054 | 2/0/0 |
| metro_traffic | 40% | jar_variance | remaining_nmae | 2 | -0.0483424 | 2/0/0 |
| metro_traffic | 40% | jar_variance | rho | 2 | 6978.02 | 0/0/2 |
| metro_traffic | 40% | jar_variance | max_group_loss | 2 | 0.00170646 | 1/0/1 |
| metro_traffic | 40% | jar_no_impact | fixed_nmae | 2 | -0.0138984 | 2/0/0 |
| metro_traffic | 40% | jar_no_impact | remaining_nmae | 2 | -0.023164 | 2/0/0 |
| metro_traffic | 40% | jar_no_impact | rho | 2 | 8814.97 | 0/0/2 |
| metro_traffic | 40% | jar_no_impact | max_group_loss | 2 | 0.0134222 | 1/0/1 |
| metro_traffic | 40% | world_error_rho | fixed_nmae | 2 | 0.0252648 | 0/0/2 |
| metro_traffic | 40% | world_error_rho | remaining_nmae | 2 | 0.042108 | 0/0/2 |
| metro_traffic | 40% | world_error_rho | rho | 2 | -782.227 | 2/0/0 |
| metro_traffic | 40% | world_error_rho | max_group_loss | 2 | 0.123787 | 0/0/2 |
| metro_traffic | 40% | world_error_global | fixed_nmae | 2 | -0.0104443 | 1/0/1 |
| metro_traffic | 40% | world_error_global | remaining_nmae | 2 | -0.0174071 | 1/0/1 |
| metro_traffic | 40% | world_error_global | rho | 2 | 9242.32 | 0/0/2 |
| metro_traffic | 40% | world_error_global | max_group_loss | 2 | 0.0134444 | 1/0/1 |
| movement_rss | 20% | jar_full | fixed_nmae | 2 | -0.014333 | 2/0/0 |
| movement_rss | 20% | jar_full | remaining_nmae | 2 | -0.0174653 | 2/0/0 |
| movement_rss | 20% | jar_full | rho | 2 | -0.615944 | 2/0/0 |
| movement_rss | 20% | jar_full | max_group_loss | 2 | -0.0621562 | 2/0/0 |
| movement_rss | 20% | jar_myopic | fixed_nmae | 2 | -0.00896731 | 1/0/1 |
| movement_rss | 20% | jar_myopic | remaining_nmae | 2 | -0.0112544 | 1/0/1 |
| movement_rss | 20% | jar_myopic | rho | 2 | -0.406876 | 2/0/0 |
| movement_rss | 20% | jar_myopic | max_group_loss | 2 | -0.0765519 | 2/0/0 |
| movement_rss | 20% | jar_global | fixed_nmae | 2 | -0.0108435 | 1/0/1 |
| movement_rss | 20% | jar_global | remaining_nmae | 2 | -0.0131033 | 1/0/1 |
| movement_rss | 20% | jar_global | rho | 2 | -0.518832 | 2/0/0 |
| movement_rss | 20% | jar_global | max_group_loss | 2 | -0.0496919 | 1/0/1 |
| movement_rss | 20% | jar_global_myopic | fixed_nmae | 2 | 0.00808301 | 0/0/2 |
| movement_rss | 20% | jar_global_myopic | remaining_nmae | 2 | 0.00987883 | 0/0/2 |
| movement_rss | 20% | jar_global_myopic | rho | 2 | -0.304748 | 2/0/0 |
| movement_rss | 20% | jar_global_myopic | max_group_loss | 2 | 0.00842887 | 0/0/2 |
| movement_rss | 20% | jar_variance | fixed_nmae | 2 | -0.0151866 | 1/0/1 |
| movement_rss | 20% | jar_variance | remaining_nmae | 2 | -0.0183313 | 1/0/1 |
| movement_rss | 20% | jar_variance | rho | 2 | -0.491912 | 2/0/0 |
| movement_rss | 20% | jar_variance | max_group_loss | 2 | -0.0675068 | 1/0/1 |
| movement_rss | 20% | jar_no_impact | fixed_nmae | 2 | -0.00907928 | 2/0/0 |
| movement_rss | 20% | jar_no_impact | remaining_nmae | 2 | -0.0110436 | 2/0/0 |
| movement_rss | 20% | jar_no_impact | rho | 2 | -0.450709 | 2/0/0 |
| movement_rss | 20% | jar_no_impact | max_group_loss | 2 | -0.0727063 | 2/0/0 |
| movement_rss | 20% | world_error_rho | fixed_nmae | 2 | -0.00322186 | 1/0/1 |
| movement_rss | 20% | world_error_rho | remaining_nmae | 2 | -0.00369569 | 1/0/1 |
| movement_rss | 20% | world_error_rho | rho | 2 | -0.295691 | 2/0/0 |
| movement_rss | 20% | world_error_rho | max_group_loss | 2 | -0.00517432 | 1/0/1 |
| movement_rss | 20% | world_error_global | fixed_nmae | 2 | -0.00660688 | 2/0/0 |
| movement_rss | 20% | world_error_global | remaining_nmae | 2 | -0.0081076 | 2/0/0 |
| movement_rss | 20% | world_error_global | rho | 2 | -0.239466 | 2/0/0 |
| movement_rss | 20% | world_error_global | max_group_loss | 2 | -0.0316679 | 2/0/0 |
| movement_rss | 40% | jar_full | fixed_nmae | 2 | -0.00843611 | 1/0/1 |
| movement_rss | 40% | jar_full | remaining_nmae | 2 | -0.0135829 | 1/0/1 |
| movement_rss | 40% | jar_full | rho | 2 | -0.339383 | 2/0/0 |
| movement_rss | 40% | jar_full | max_group_loss | 2 | -0.0289101 | 1/0/1 |
| movement_rss | 40% | jar_myopic | fixed_nmae | 2 | 9.42934e-05 | 1/0/1 |
| movement_rss | 40% | jar_myopic | remaining_nmae | 2 | 0.000659342 | 1/0/1 |
| movement_rss | 40% | jar_myopic | rho | 2 | -0.216265 | 2/0/0 |
| movement_rss | 40% | jar_myopic | max_group_loss | 2 | -0.00559491 | 1/0/1 |
| movement_rss | 40% | jar_global | fixed_nmae | 2 | -0.00219265 | 1/0/1 |
| movement_rss | 40% | jar_global | remaining_nmae | 2 | -0.00366142 | 1/0/1 |
| movement_rss | 40% | jar_global | rho | 2 | -0.0764183 | 1/0/1 |
| movement_rss | 40% | jar_global | max_group_loss | 2 | 0.0140915 | 1/0/1 |
| movement_rss | 40% | jar_global_myopic | fixed_nmae | 2 | -0.00560587 | 2/0/0 |
| movement_rss | 40% | jar_global_myopic | remaining_nmae | 2 | -0.00921538 | 2/0/0 |
| movement_rss | 40% | jar_global_myopic | rho | 2 | -0.288292 | 2/0/0 |
| movement_rss | 40% | jar_global_myopic | max_group_loss | 2 | -0.0148126 | 1/0/1 |
| movement_rss | 40% | jar_variance | fixed_nmae | 2 | -0.00215345 | 2/0/0 |
| movement_rss | 40% | jar_variance | remaining_nmae | 2 | -0.00352143 | 2/0/0 |
| movement_rss | 40% | jar_variance | rho | 2 | -0.534047 | 2/0/0 |
| movement_rss | 40% | jar_variance | max_group_loss | 2 | -0.0425374 | 2/0/0 |
| movement_rss | 40% | jar_no_impact | fixed_nmae | 2 | -0.00750404 | 2/0/0 |
| movement_rss | 40% | jar_no_impact | remaining_nmae | 2 | -0.0121965 | 2/0/0 |
| movement_rss | 40% | jar_no_impact | rho | 2 | -0.363632 | 2/0/0 |
| movement_rss | 40% | jar_no_impact | max_group_loss | 2 | -0.0159569 | 1/0/1 |
| movement_rss | 40% | world_error_rho | fixed_nmae | 2 | -0.014306 | 1/0/1 |
| movement_rss | 40% | world_error_rho | remaining_nmae | 2 | -0.0230413 | 1/0/1 |
| movement_rss | 40% | world_error_rho | rho | 2 | -0.540513 | 2/0/0 |
| movement_rss | 40% | world_error_rho | max_group_loss | 2 | -0.0363239 | 1/0/1 |
| movement_rss | 40% | world_error_global | fixed_nmae | 2 | -0.00806776 | 2/0/0 |
| movement_rss | 40% | world_error_global | remaining_nmae | 2 | -0.0131101 | 2/0/0 |
| movement_rss | 40% | world_error_global | rho | 2 | -0.387479 | 2/0/0 |
| movement_rss | 40% | world_error_global | max_group_loss | 2 | -0.00925833 | 2/0/0 |
| occupancy_detection | 20% | jar_full | fixed_nmae | 2 | 0.0136691 | 0/0/2 |
| occupancy_detection | 20% | jar_full | remaining_nmae | 2 | 0.0170697 | 0/0/2 |
| occupancy_detection | 20% | jar_full | rho | 2 | 2.16245 | 0/0/2 |
| occupancy_detection | 20% | jar_full | max_group_loss | 2 | 0.0210235 | 0/0/2 |
| occupancy_detection | 20% | jar_myopic | fixed_nmae | 2 | 0.0302892 | 0/0/2 |
| occupancy_detection | 20% | jar_myopic | remaining_nmae | 2 | 0.0378246 | 0/0/2 |
| occupancy_detection | 20% | jar_myopic | rho | 2 | 2.85962 | 0/0/2 |
| occupancy_detection | 20% | jar_myopic | max_group_loss | 2 | 0.0823288 | 0/0/2 |
| occupancy_detection | 20% | jar_global | fixed_nmae | 2 | 0.00925544 | 0/0/2 |
| occupancy_detection | 20% | jar_global | remaining_nmae | 2 | 0.011558 | 0/0/2 |
| occupancy_detection | 20% | jar_global | rho | 2 | 4.16004 | 0/0/2 |
| occupancy_detection | 20% | jar_global | max_group_loss | 2 | 0.0278843 | 0/0/2 |
| occupancy_detection | 20% | jar_global_myopic | fixed_nmae | 2 | 0.0117611 | 0/0/2 |
| occupancy_detection | 20% | jar_global_myopic | remaining_nmae | 2 | 0.014687 | 0/0/2 |
| occupancy_detection | 20% | jar_global_myopic | rho | 2 | 2.3593 | 0/0/2 |
| occupancy_detection | 20% | jar_global_myopic | max_group_loss | 2 | 0.0317132 | 0/0/2 |
| occupancy_detection | 20% | jar_variance | fixed_nmae | 2 | 0.44226 | 0/0/2 |
| occupancy_detection | 20% | jar_variance | remaining_nmae | 2 | 0.552285 | 0/0/2 |
| occupancy_detection | 20% | jar_variance | rho | 2 | 91.6256 | 0/0/2 |
| occupancy_detection | 20% | jar_variance | max_group_loss | 2 | 0.942966 | 0/0/2 |
| occupancy_detection | 20% | jar_no_impact | fixed_nmae | 2 | 0.0196157 | 0/0/2 |
| occupancy_detection | 20% | jar_no_impact | remaining_nmae | 2 | 0.0244957 | 0/0/2 |
| occupancy_detection | 20% | jar_no_impact | rho | 2 | 3.79714 | 0/0/2 |
| occupancy_detection | 20% | jar_no_impact | max_group_loss | 2 | 0.0441853 | 0/0/2 |
| occupancy_detection | 20% | world_error_rho | fixed_nmae | 2 | 0.0302892 | 0/0/2 |
| occupancy_detection | 20% | world_error_rho | remaining_nmae | 2 | 0.0378246 | 0/0/2 |
| occupancy_detection | 20% | world_error_rho | rho | 2 | 2.85962 | 0/0/2 |
| occupancy_detection | 20% | world_error_rho | max_group_loss | 2 | 0.0823288 | 0/0/2 |
| occupancy_detection | 20% | world_error_global | fixed_nmae | 2 | 0.0293976 | 0/0/2 |
| occupancy_detection | 20% | world_error_global | remaining_nmae | 2 | 0.0367112 | 0/0/2 |
| occupancy_detection | 20% | world_error_global | rho | 2 | 3.4916 | 0/0/2 |
| occupancy_detection | 20% | world_error_global | max_group_loss | 2 | 0.0959013 | 0/0/2 |
| occupancy_detection | 40% | jar_full | fixed_nmae | 2 | 0.0239487 | 0/0/2 |
| occupancy_detection | 40% | jar_full | remaining_nmae | 2 | 0.0398108 | 0/0/2 |
| occupancy_detection | 40% | jar_full | rho | 2 | 4.17219 | 0/0/2 |
| occupancy_detection | 40% | jar_full | max_group_loss | 2 | 0.062309 | 0/0/2 |
| occupancy_detection | 40% | jar_myopic | fixed_nmae | 2 | 0.0111365 | 1/0/1 |
| occupancy_detection | 40% | jar_myopic | remaining_nmae | 2 | 0.0185127 | 1/0/1 |
| occupancy_detection | 40% | jar_myopic | rho | 2 | 1.68447 | 0/0/2 |
| occupancy_detection | 40% | jar_myopic | max_group_loss | 2 | 0.0390934 | 1/0/1 |
| occupancy_detection | 40% | jar_global | fixed_nmae | 2 | 0.00538468 | 0/0/2 |
| occupancy_detection | 40% | jar_global | remaining_nmae | 2 | 0.00895115 | 0/0/2 |
| occupancy_detection | 40% | jar_global | rho | 2 | 2.75819 | 0/0/2 |
| occupancy_detection | 40% | jar_global | max_group_loss | 2 | 0.00924768 | 0/0/2 |
| occupancy_detection | 40% | jar_global_myopic | fixed_nmae | 2 | 0.00487113 | 0/0/2 |
| occupancy_detection | 40% | jar_global_myopic | remaining_nmae | 2 | 0.00809747 | 0/0/2 |
| occupancy_detection | 40% | jar_global_myopic | rho | 2 | 1.54761 | 0/0/2 |
| occupancy_detection | 40% | jar_global_myopic | max_group_loss | 2 | 0.0101208 | 0/0/2 |
| occupancy_detection | 40% | jar_variance | fixed_nmae | 2 | 0.0447927 | 0/0/2 |
| occupancy_detection | 40% | jar_variance | remaining_nmae | 2 | 0.0744606 | 0/0/2 |
| occupancy_detection | 40% | jar_variance | rho | 2 | 8.95769 | 0/0/2 |
| occupancy_detection | 40% | jar_variance | max_group_loss | 2 | 0.0855035 | 0/0/2 |
| occupancy_detection | 40% | jar_no_impact | fixed_nmae | 2 | 0.0216249 | 0/0/2 |
| occupancy_detection | 40% | jar_no_impact | remaining_nmae | 2 | 0.0359479 | 0/0/2 |
| occupancy_detection | 40% | jar_no_impact | rho | 2 | 3.34307 | 0/0/2 |
| occupancy_detection | 40% | jar_no_impact | max_group_loss | 2 | 0.0711251 | 0/0/2 |
| occupancy_detection | 40% | world_error_rho | fixed_nmae | 2 | 0.0161232 | 0/0/2 |
| occupancy_detection | 40% | world_error_rho | remaining_nmae | 2 | 0.0268022 | 0/0/2 |
| occupancy_detection | 40% | world_error_rho | rho | 2 | 2.73924 | 0/0/2 |
| occupancy_detection | 40% | world_error_rho | max_group_loss | 2 | 0.0505264 | 0/0/2 |
| occupancy_detection | 40% | world_error_global | fixed_nmae | 2 | 0.0155632 | 0/0/2 |
| occupancy_detection | 40% | world_error_global | remaining_nmae | 2 | 0.0258714 | 0/0/2 |
| occupancy_detection | 40% | world_error_global | rho | 2 | 1.48095 | 1/0/1 |
| occupancy_detection | 40% | world_error_global | max_group_loss | 2 | 0.0197575 | 1/0/1 |
| room_occupancy | 20% | jar_full | fixed_nmae | 2 | 0.0452928 | 0/0/2 |
| room_occupancy | 20% | jar_full | remaining_nmae | 2 | 0.056616 | 0/0/2 |
| room_occupancy | 20% | jar_full | rho | 2 | 510.7 | 1/0/1 |
| room_occupancy | 20% | jar_full | max_group_loss | 2 | 0.123375 | 0/0/2 |
| room_occupancy | 20% | jar_myopic | fixed_nmae | 2 | 0.0538976 | 0/0/2 |
| room_occupancy | 20% | jar_myopic | remaining_nmae | 2 | 0.067372 | 0/0/2 |
| room_occupancy | 20% | jar_myopic | rho | 2 | -11705.7 | 1/0/1 |
| room_occupancy | 20% | jar_myopic | max_group_loss | 2 | 0.175111 | 0/0/2 |
| room_occupancy | 20% | jar_global | fixed_nmae | 2 | 0.0213699 | 0/0/2 |
| room_occupancy | 20% | jar_global | remaining_nmae | 2 | 0.0267124 | 0/0/2 |
| room_occupancy | 20% | jar_global | rho | 2 | -35252.6 | 1/0/1 |
| room_occupancy | 20% | jar_global | max_group_loss | 2 | 0.0873225 | 0/0/2 |
| room_occupancy | 20% | jar_global_myopic | fixed_nmae | 2 | 0.0210791 | 0/0/2 |
| room_occupancy | 20% | jar_global_myopic | remaining_nmae | 2 | 0.0263489 | 0/0/2 |
| room_occupancy | 20% | jar_global_myopic | rho | 2 | -43988.2 | 1/0/1 |
| room_occupancy | 20% | jar_global_myopic | max_group_loss | 2 | 0.0873296 | 0/0/2 |
| room_occupancy | 20% | jar_variance | fixed_nmae | 2 | 0.0649273 | 0/0/2 |
| room_occupancy | 20% | jar_variance | remaining_nmae | 2 | 0.0811591 | 0/0/2 |
| room_occupancy | 20% | jar_variance | rho | 2 | -57015.8 | 2/0/0 |
| room_occupancy | 20% | jar_variance | max_group_loss | 2 | 0.2464 | 0/0/2 |
| room_occupancy | 20% | jar_no_impact | fixed_nmae | 2 | 0.0272213 | 0/0/2 |
| room_occupancy | 20% | jar_no_impact | remaining_nmae | 2 | 0.0340266 | 0/0/2 |
| room_occupancy | 20% | jar_no_impact | rho | 2 | -73517.2 | 2/0/0 |
| room_occupancy | 20% | jar_no_impact | max_group_loss | 2 | 0.137677 | 0/0/2 |
| room_occupancy | 20% | world_error_rho | fixed_nmae | 2 | 0.0498944 | 0/0/2 |
| room_occupancy | 20% | world_error_rho | remaining_nmae | 2 | 0.062368 | 0/0/2 |
| room_occupancy | 20% | world_error_rho | rho | 2 | -8645.35 | 1/0/1 |
| room_occupancy | 20% | world_error_rho | max_group_loss | 2 | 0.127767 | 0/0/2 |
| room_occupancy | 20% | world_error_global | fixed_nmae | 2 | 0.0314329 | 0/0/2 |
| room_occupancy | 20% | world_error_global | remaining_nmae | 2 | 0.0392911 | 0/0/2 |
| room_occupancy | 20% | world_error_global | rho | 2 | -69622.4 | 1/0/1 |
| room_occupancy | 20% | world_error_global | max_group_loss | 2 | 0.157556 | 0/0/2 |
| room_occupancy | 40% | jar_full | fixed_nmae | 2 | 0.0976204 | 0/0/2 |
| room_occupancy | 40% | jar_full | remaining_nmae | 2 | 0.162701 | 0/0/2 |
| room_occupancy | 40% | jar_full | rho | 2 | -38128.8 | 2/0/0 |
| room_occupancy | 40% | jar_full | max_group_loss | 2 | 0.346197 | 0/0/2 |
| room_occupancy | 40% | jar_myopic | fixed_nmae | 2 | 0.0789654 | 0/0/2 |
| room_occupancy | 40% | jar_myopic | remaining_nmae | 2 | 0.131609 | 0/0/2 |
| room_occupancy | 40% | jar_myopic | rho | 2 | -35512.5 | 2/0/0 |
| room_occupancy | 40% | jar_myopic | max_group_loss | 2 | 0.296175 | 0/0/2 |
| room_occupancy | 40% | jar_global | fixed_nmae | 2 | 0.037807 | 0/0/2 |
| room_occupancy | 40% | jar_global | remaining_nmae | 2 | 0.0630117 | 0/0/2 |
| room_occupancy | 40% | jar_global | rho | 2 | 23452.9 | 1/0/1 |
| room_occupancy | 40% | jar_global | max_group_loss | 2 | 0.117998 | 0/0/2 |
| room_occupancy | 40% | jar_global_myopic | fixed_nmae | 2 | 0.00583602 | 0/0/2 |
| room_occupancy | 40% | jar_global_myopic | remaining_nmae | 2 | 0.00972669 | 0/0/2 |
| room_occupancy | 40% | jar_global_myopic | rho | 2 | -901.045 | 1/0/1 |
| room_occupancy | 40% | jar_global_myopic | max_group_loss | 2 | 0.0106401 | 0/0/2 |
| room_occupancy | 40% | jar_variance | fixed_nmae | 2 | 0.0926346 | 0/0/2 |
| room_occupancy | 40% | jar_variance | remaining_nmae | 2 | 0.154391 | 0/0/2 |
| room_occupancy | 40% | jar_variance | rho | 2 | 12584.6 | 0/0/2 |
| room_occupancy | 40% | jar_variance | max_group_loss | 2 | 0.335816 | 0/0/2 |
| room_occupancy | 40% | jar_no_impact | fixed_nmae | 2 | 0.0321138 | 0/0/2 |
| room_occupancy | 40% | jar_no_impact | remaining_nmae | 2 | 0.053523 | 0/0/2 |
| room_occupancy | 40% | jar_no_impact | rho | 2 | -21663.7 | 2/0/0 |
| room_occupancy | 40% | jar_no_impact | max_group_loss | 2 | 0.118006 | 0/0/2 |
| room_occupancy | 40% | world_error_rho | fixed_nmae | 2 | 0.0636468 | 0/0/2 |
| room_occupancy | 40% | world_error_rho | remaining_nmae | 2 | 0.106078 | 0/0/2 |
| room_occupancy | 40% | world_error_rho | rho | 2 | -33554.9 | 2/0/0 |
| room_occupancy | 40% | world_error_rho | max_group_loss | 2 | 0.205637 | 0/0/2 |
| room_occupancy | 40% | world_error_global | fixed_nmae | 2 | 0.0638194 | 0/0/2 |
| room_occupancy | 40% | world_error_global | remaining_nmae | 2 | 0.106366 | 0/0/2 |
| room_occupancy | 40% | world_error_global | rho | 2 | -11207 | 2/0/0 |
| room_occupancy | 40% | world_error_global | max_group_loss | 2 | 0.247681 | 0/0/2 |
| seoul_bike | 20% | jar_full | fixed_nmae | 2 | 0.476963 | 0/0/2 |
| seoul_bike | 20% | jar_full | remaining_nmae | 2 | 0.596007 | 0/0/2 |
| seoul_bike | 20% | jar_full | rho | 2 | 5.41484 | 0/0/2 |
| seoul_bike | 20% | jar_full | max_group_loss | 2 | 0.755083 | 0/0/2 |
| seoul_bike | 20% | jar_myopic | fixed_nmae | 2 | 0.476963 | 0/0/2 |
| seoul_bike | 20% | jar_myopic | remaining_nmae | 2 | 0.596007 | 0/0/2 |
| seoul_bike | 20% | jar_myopic | rho | 2 | 5.41484 | 0/0/2 |
| seoul_bike | 20% | jar_myopic | max_group_loss | 2 | 0.755083 | 0/0/2 |
| seoul_bike | 20% | jar_global | fixed_nmae | 2 | 0.0892043 | 0/0/2 |
| seoul_bike | 20% | jar_global | remaining_nmae | 2 | 0.111469 | 0/0/2 |
| seoul_bike | 20% | jar_global | rho | 2 | 1.60745 | 1/0/1 |
| seoul_bike | 20% | jar_global | max_group_loss | 2 | 0.211963 | 0/0/2 |
| seoul_bike | 20% | jar_global_myopic | fixed_nmae | 2 | 0.085056 | 0/0/2 |
| seoul_bike | 20% | jar_global_myopic | remaining_nmae | 2 | 0.106285 | 0/0/2 |
| seoul_bike | 20% | jar_global_myopic | rho | 2 | 2.20145 | 0/0/2 |
| seoul_bike | 20% | jar_global_myopic | max_group_loss | 2 | 0.148841 | 0/0/2 |
| seoul_bike | 20% | jar_variance | fixed_nmae | 2 | 0.0992606 | 0/0/2 |
| seoul_bike | 20% | jar_variance | remaining_nmae | 2 | 0.124035 | 0/0/2 |
| seoul_bike | 20% | jar_variance | rho | 2 | 1.91183 | 1/0/1 |
| seoul_bike | 20% | jar_variance | max_group_loss | 2 | 0.172004 | 0/0/2 |
| seoul_bike | 20% | jar_no_impact | fixed_nmae | 2 | 0.0278611 | 0/0/2 |
| seoul_bike | 20% | jar_no_impact | remaining_nmae | 2 | 0.0348149 | 0/0/2 |
| seoul_bike | 20% | jar_no_impact | rho | 2 | 0.415835 | 1/0/1 |
| seoul_bike | 20% | jar_no_impact | max_group_loss | 2 | 0.0125985 | 1/0/1 |
| seoul_bike | 20% | world_error_rho | fixed_nmae | 2 | 0.411365 | 0/0/2 |
| seoul_bike | 20% | world_error_rho | remaining_nmae | 2 | 0.514036 | 0/0/2 |
| seoul_bike | 20% | world_error_rho | rho | 2 | 4.48638 | 0/0/2 |
| seoul_bike | 20% | world_error_rho | max_group_loss | 2 | 0.567029 | 0/0/2 |
| seoul_bike | 20% | world_error_global | fixed_nmae | 2 | 0.0837307 | 0/0/2 |
| seoul_bike | 20% | world_error_global | remaining_nmae | 2 | 0.104629 | 0/0/2 |
| seoul_bike | 20% | world_error_global | rho | 2 | 2.46514 | 0/0/2 |
| seoul_bike | 20% | world_error_global | max_group_loss | 2 | 0.137914 | 0/0/2 |
| seoul_bike | 40% | jar_full | fixed_nmae | 2 | 0.0658827 | 0/0/2 |
| seoul_bike | 40% | jar_full | remaining_nmae | 2 | 0.109708 | 0/0/2 |
| seoul_bike | 40% | jar_full | rho | 2 | 0.799042 | 0/0/2 |
| seoul_bike | 40% | jar_full | max_group_loss | 2 | 0.192081 | 0/0/2 |
| seoul_bike | 40% | jar_myopic | fixed_nmae | 2 | 0.17032 | 0/0/2 |
| seoul_bike | 40% | jar_myopic | remaining_nmae | 2 | 0.283617 | 0/0/2 |
| seoul_bike | 40% | jar_myopic | rho | 2 | 2.44919 | 0/0/2 |
| seoul_bike | 40% | jar_myopic | max_group_loss | 2 | 0.552461 | 0/0/2 |
| seoul_bike | 40% | jar_global | fixed_nmae | 2 | 0.0424111 | 0/0/2 |
| seoul_bike | 40% | jar_global | remaining_nmae | 2 | 0.0706229 | 0/0/2 |
| seoul_bike | 40% | jar_global | rho | 2 | 1.35794 | 0/0/2 |
| seoul_bike | 40% | jar_global | max_group_loss | 2 | 0.204895 | 0/0/2 |
| seoul_bike | 40% | jar_global_myopic | fixed_nmae | 2 | 0.0341095 | 0/0/2 |
| seoul_bike | 40% | jar_global_myopic | remaining_nmae | 2 | 0.056799 | 0/0/2 |
| seoul_bike | 40% | jar_global_myopic | rho | 2 | 1.16447 | 0/0/2 |
| seoul_bike | 40% | jar_global_myopic | max_group_loss | 2 | 0.163133 | 0/0/2 |
| seoul_bike | 40% | jar_variance | fixed_nmae | 2 | 0.0407028 | 0/0/2 |
| seoul_bike | 40% | jar_variance | remaining_nmae | 2 | 0.0677782 | 0/0/2 |
| seoul_bike | 40% | jar_variance | rho | 2 | 0.84462 | 0/0/2 |
| seoul_bike | 40% | jar_variance | max_group_loss | 2 | 0.191949 | 0/0/2 |
| seoul_bike | 40% | jar_no_impact | fixed_nmae | 2 | 0.00245344 | 1/0/1 |
| seoul_bike | 40% | jar_no_impact | remaining_nmae | 2 | 0.00408547 | 1/0/1 |
| seoul_bike | 40% | jar_no_impact | rho | 2 | -0.23346 | 1/0/1 |
| seoul_bike | 40% | jar_no_impact | max_group_loss | 2 | 0.0322445 | 0/0/2 |
| seoul_bike | 40% | world_error_rho | fixed_nmae | 2 | 0.113078 | 0/0/2 |
| seoul_bike | 40% | world_error_rho | remaining_nmae | 2 | 0.188297 | 0/0/2 |
| seoul_bike | 40% | world_error_rho | rho | 2 | 1.80783 | 0/0/2 |
| seoul_bike | 40% | world_error_rho | max_group_loss | 2 | 0.432488 | 0/0/2 |
| seoul_bike | 40% | world_error_global | fixed_nmae | 2 | 0.033764 | 0/0/2 |
| seoul_bike | 40% | world_error_global | remaining_nmae | 2 | 0.0562237 | 0/0/2 |
| seoul_bike | 40% | world_error_global | rho | 2 | 1.35479 | 0/0/2 |
| seoul_bike | 40% | world_error_global | max_group_loss | 2 | 0.15733 | 0/0/2 |
| tetouan_power | 20% | jar_full | fixed_nmae | 2 | 0.372018 | 0/0/2 |
| tetouan_power | 20% | jar_full | remaining_nmae | 2 | 0.464821 | 0/0/2 |
| tetouan_power | 20% | jar_full | rho | 2 | 52.6642 | 0/0/2 |
| tetouan_power | 20% | jar_full | max_group_loss | 2 | 1.09858 | 0/0/2 |
| tetouan_power | 20% | jar_myopic | fixed_nmae | 2 | 0.175309 | 0/0/2 |
| tetouan_power | 20% | jar_myopic | remaining_nmae | 2 | 0.219041 | 0/0/2 |
| tetouan_power | 20% | jar_myopic | rho | 2 | 38.0092 | 0/0/2 |
| tetouan_power | 20% | jar_myopic | max_group_loss | 2 | 0.519397 | 0/0/2 |
| tetouan_power | 20% | jar_global | fixed_nmae | 2 | 0.0932315 | 0/0/2 |
| tetouan_power | 20% | jar_global | remaining_nmae | 2 | 0.116489 | 0/0/2 |
| tetouan_power | 20% | jar_global | rho | 2 | 19.9429 | 0/0/2 |
| tetouan_power | 20% | jar_global | max_group_loss | 2 | 0.309688 | 0/0/2 |
| tetouan_power | 20% | jar_global_myopic | fixed_nmae | 2 | 0.103334 | 0/0/2 |
| tetouan_power | 20% | jar_global_myopic | remaining_nmae | 2 | 0.129111 | 0/0/2 |
| tetouan_power | 20% | jar_global_myopic | rho | 2 | 22.9137 | 0/0/2 |
| tetouan_power | 20% | jar_global_myopic | max_group_loss | 2 | 0.317196 | 0/0/2 |
| tetouan_power | 20% | jar_variance | fixed_nmae | 2 | 0.318563 | 0/0/2 |
| tetouan_power | 20% | jar_variance | remaining_nmae | 2 | 0.398031 | 0/0/2 |
| tetouan_power | 20% | jar_variance | rho | 2 | 31.6903 | 0/0/2 |
| tetouan_power | 20% | jar_variance | max_group_loss | 2 | 0.661664 | 0/0/2 |
| tetouan_power | 20% | jar_no_impact | fixed_nmae | 2 | 0.188117 | 0/0/2 |
| tetouan_power | 20% | jar_no_impact | remaining_nmae | 2 | 0.235045 | 0/0/2 |
| tetouan_power | 20% | jar_no_impact | rho | 2 | 19.3574 | 0/0/2 |
| tetouan_power | 20% | jar_no_impact | max_group_loss | 2 | 0.315631 | 0/0/2 |
| tetouan_power | 20% | world_error_rho | fixed_nmae | 2 | 0.359658 | 0/0/2 |
| tetouan_power | 20% | world_error_rho | remaining_nmae | 2 | 0.449377 | 0/0/2 |
| tetouan_power | 20% | world_error_rho | rho | 2 | 47.138 | 0/0/2 |
| tetouan_power | 20% | world_error_rho | max_group_loss | 2 | 1.07931 | 0/0/2 |
| tetouan_power | 20% | world_error_global | fixed_nmae | 2 | 0.220552 | 0/0/2 |
| tetouan_power | 20% | world_error_global | remaining_nmae | 2 | 0.27557 | 0/0/2 |
| tetouan_power | 20% | world_error_global | rho | 2 | 39.5205 | 0/0/2 |
| tetouan_power | 20% | world_error_global | max_group_loss | 2 | 0.609763 | 0/0/2 |
| tetouan_power | 40% | jar_full | fixed_nmae | 2 | 0.0668421 | 0/0/2 |
| tetouan_power | 40% | jar_full | remaining_nmae | 2 | 0.111275 | 0/0/2 |
| tetouan_power | 40% | jar_full | rho | 2 | 7.81581 | 0/0/2 |
| tetouan_power | 40% | jar_full | max_group_loss | 2 | 0.17531 | 0/0/2 |
| tetouan_power | 40% | jar_myopic | fixed_nmae | 2 | 0.0512156 | 0/0/2 |
| tetouan_power | 40% | jar_myopic | remaining_nmae | 2 | 0.0852606 | 0/0/2 |
| tetouan_power | 40% | jar_myopic | rho | 2 | 6.65449 | 0/0/2 |
| tetouan_power | 40% | jar_myopic | max_group_loss | 2 | 0.115681 | 0/0/2 |
| tetouan_power | 40% | jar_global | fixed_nmae | 2 | 0.044438 | 0/0/2 |
| tetouan_power | 40% | jar_global | remaining_nmae | 2 | 0.0739777 | 0/0/2 |
| tetouan_power | 40% | jar_global | rho | 2 | 7.19828 | 0/0/2 |
| tetouan_power | 40% | jar_global | max_group_loss | 2 | 0.112497 | 0/0/2 |
| tetouan_power | 40% | jar_global_myopic | fixed_nmae | 2 | 0.104999 | 0/0/2 |
| tetouan_power | 40% | jar_global_myopic | remaining_nmae | 2 | 0.174796 | 0/0/2 |
| tetouan_power | 40% | jar_global_myopic | rho | 2 | 19.0557 | 0/0/2 |
| tetouan_power | 40% | jar_global_myopic | max_group_loss | 2 | 0.280077 | 0/0/2 |
| tetouan_power | 40% | jar_variance | fixed_nmae | 2 | 0.110835 | 0/0/2 |
| tetouan_power | 40% | jar_variance | remaining_nmae | 2 | 0.184511 | 0/0/2 |
| tetouan_power | 40% | jar_variance | rho | 2 | 10.7447 | 0/0/2 |
| tetouan_power | 40% | jar_variance | max_group_loss | 2 | 0.197461 | 0/0/2 |
| tetouan_power | 40% | jar_no_impact | fixed_nmae | 2 | 0.0686811 | 0/0/2 |
| tetouan_power | 40% | jar_no_impact | remaining_nmae | 2 | 0.114336 | 0/0/2 |
| tetouan_power | 40% | jar_no_impact | rho | 2 | 7.70293 | 0/0/2 |
| tetouan_power | 40% | jar_no_impact | max_group_loss | 2 | 0.152032 | 0/0/2 |
| tetouan_power | 40% | world_error_rho | fixed_nmae | 2 | 0.185952 | 0/0/2 |
| tetouan_power | 40% | world_error_rho | remaining_nmae | 2 | 0.309561 | 0/0/2 |
| tetouan_power | 40% | world_error_rho | rho | 2 | 15.8662 | 0/0/2 |
| tetouan_power | 40% | world_error_rho | max_group_loss | 2 | 0.391397 | 0/0/2 |
| tetouan_power | 40% | world_error_global | fixed_nmae | 2 | 0.0943219 | 0/0/2 |
| tetouan_power | 40% | world_error_global | remaining_nmae | 2 | 0.157021 | 0/0/2 |
| tetouan_power | 40% | world_error_global | rho | 2 | 11.6529 | 0/0/2 |
| tetouan_power | 40% | world_error_global | max_group_loss | 2 | 0.271089 | 0/0/2 |

## 购买本身与重建更新的贡献

逐次购买的精确分解：初始 NMAE − 最终 NMAE = 新购位置的旧误差移除量 + 仍未购位置的误差改善量。两项使用同一个全表分母，并沿轨迹求和。前者是实测值回填直接消除的误差，后者可为负，表示重建更新损害了尚未购买部分。它们描述当前解码器下的实际轨迹；不能单独证明过拟合或因果机制。

| 数据集 | 预算 | 策略 | 初始 NMAE | 直接消除 | 未购部分改善 | 总改善 | 直接消除差值 vs Random | 未购改善差值 vs Random |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| har | 20% | random | 0.623879 | 0.120669 | 0.149224 | 0.269893 | — | — |
| har | 20% | jar_full | 0.623879 | 0.13247 | 0.123215 | 0.255686 | 0.0118016 | -0.0260086 |
| har | 20% | jar_myopic | 0.623879 | 0.116202 | 0.125631 | 0.241833 | -0.00446656 | -0.0235933 |
| har | 20% | jar_global | 0.623879 | 0.138943 | 0.124842 | 0.263786 | 0.0182744 | -0.0243816 |
| har | 20% | jar_global_myopic | 0.623879 | 0.139777 | 0.129233 | 0.26901 | 0.0191078 | -0.0199905 |
| har | 20% | jar_variance | 0.623879 | 0.152575 | 0.0965377 | 0.249113 | 0.0319065 | -0.0526861 |
| har | 20% | jar_no_impact | 0.623879 | 0.154564 | 0.11571 | 0.270274 | 0.0338951 | -0.033514 |
| har | 20% | world_error_rho | 0.623879 | 0.124206 | 0.115895 | 0.240101 | 0.0035372 | -0.033329 |
| har | 20% | world_error_global | 0.623879 | 0.123736 | 0.121598 | 0.245334 | 0.0030673 | -0.0276257 |
| har | 40% | random | 0.624081 | 0.200878 | 0.180542 | 0.381419 | — | — |
| har | 40% | jar_full | 0.624081 | 0.219817 | 0.156921 | 0.376738 | 0.0189391 | -0.0236208 |
| har | 40% | jar_myopic | 0.624081 | 0.220413 | 0.147672 | 0.368085 | 0.0195351 | -0.0328698 |
| har | 40% | jar_global | 0.624081 | 0.223137 | 0.142684 | 0.365821 | 0.022259 | -0.0378574 |
| har | 40% | jar_global_myopic | 0.624081 | 0.211305 | 0.154066 | 0.365371 | 0.0104274 | -0.0264759 |
| har | 40% | jar_variance | 0.624081 | 0.259702 | 0.121171 | 0.380873 | 0.0588242 | -0.0593708 |
| har | 40% | jar_no_impact | 0.624081 | 0.257182 | 0.122401 | 0.379583 | 0.056304 | -0.0581408 |
| har | 40% | world_error_rho | 0.624081 | 0.216404 | 0.12511 | 0.341514 | 0.015526 | -0.0554318 |
| har | 40% | world_error_global | 0.624081 | 0.223471 | 0.138094 | 0.361565 | 0.0225929 | -0.0424477 |
| metro_traffic | 20% | random | 0.532436 | 0.0810755 | 0.269929 | 0.351005 | — | — |
| metro_traffic | 20% | jar_full | 0.532436 | 0.0479805 | 0.246765 | 0.294745 | -0.0330951 | -0.0231642 |
| metro_traffic | 20% | jar_myopic | 0.532436 | 0.117769 | 0.221375 | 0.339144 | 0.0366931 | -0.0485539 |
| metro_traffic | 20% | jar_global | 0.532436 | 0.155659 | 0.204661 | 0.36032 | 0.0745835 | -0.0652678 |
| metro_traffic | 20% | jar_global_myopic | 0.532436 | 0.158642 | 0.192019 | 0.350661 | 0.0775661 | -0.0779096 |
| metro_traffic | 20% | jar_variance | 0.532436 | 0.225669 | 0.0656193 | 0.291288 | 0.144593 | -0.20431 |
| metro_traffic | 20% | jar_no_impact | 0.532436 | 0.186456 | 0.139775 | 0.326231 | 0.10538 | -0.130154 |
| metro_traffic | 20% | world_error_rho | 0.532436 | 0.0479805 | 0.246765 | 0.294745 | -0.0330951 | -0.0231642 |
| metro_traffic | 20% | world_error_global | 0.532436 | 0.156795 | 0.195393 | 0.352189 | 0.0757199 | -0.0745357 |
| metro_traffic | 40% | random | 0.532281 | 0.125945 | 0.289655 | 0.4156 | — | — |
| metro_traffic | 40% | jar_full | 0.532281 | 0.191584 | 0.211832 | 0.403417 | 0.0656393 | -0.0778229 |
| metro_traffic | 40% | jar_myopic | 0.532281 | 0.218467 | 0.197118 | 0.415586 | 0.0925221 | -0.0925368 |
| metro_traffic | 40% | jar_global | 0.532281 | 0.238664 | 0.198353 | 0.437017 | 0.112719 | -0.0913024 |
| metro_traffic | 40% | jar_global_myopic | 0.532281 | 0.245533 | 0.182648 | 0.428181 | 0.119588 | -0.107007 |
| metro_traffic | 40% | jar_variance | 0.532281 | 0.339683 | 0.104923 | 0.444606 | 0.213738 | -0.184732 |
| metro_traffic | 40% | jar_no_impact | 0.532281 | 0.255645 | 0.173854 | 0.429499 | 0.129699 | -0.115801 |
| metro_traffic | 40% | world_error_rho | 0.532281 | 0.105495 | 0.284841 | 0.390336 | -0.0204502 | -0.00481465 |
| metro_traffic | 40% | world_error_global | 0.532281 | 0.239525 | 0.18652 | 0.426045 | 0.11358 | -0.103135 |
| movement_rss | 20% | random | 0.714378 | 0.104704 | 0.251844 | 0.356548 | — | — |
| movement_rss | 20% | jar_full | 0.714378 | 0.120118 | 0.250763 | 0.370881 | 0.0154139 | -0.00108085 |
| movement_rss | 20% | jar_myopic | 0.714378 | 0.124722 | 0.240793 | 0.365515 | 0.0200183 | -0.011051 |
| movement_rss | 20% | jar_global | 0.714378 | 0.122422 | 0.244969 | 0.367391 | 0.017718 | -0.00687456 |
| movement_rss | 20% | jar_global_myopic | 0.714378 | 0.133675 | 0.21479 | 0.348465 | 0.028971 | -0.037054 |
| movement_rss | 20% | jar_variance | 0.714378 | 0.11267 | 0.259064 | 0.371734 | 0.00796611 | 0.00722048 |
| movement_rss | 20% | jar_no_impact | 0.714378 | 0.143682 | 0.221945 | 0.365627 | 0.0389783 | -0.0298991 |
| movement_rss | 20% | world_error_rho | 0.714378 | 0.129672 | 0.230098 | 0.35977 | 0.0249677 | -0.0217459 |
| movement_rss | 20% | world_error_global | 0.714378 | 0.137387 | 0.225768 | 0.363155 | 0.0326828 | -0.0260759 |
| movement_rss | 40% | random | 0.714599 | 0.192004 | 0.263207 | 0.455211 | — | — |
| movement_rss | 40% | jar_full | 0.714599 | 0.212666 | 0.250981 | 0.463647 | 0.020662 | -0.0122259 |
| movement_rss | 40% | jar_myopic | 0.714599 | 0.200984 | 0.254132 | 0.455117 | 0.00898067 | -0.00907496 |
| movement_rss | 40% | jar_global | 0.714599 | 0.215624 | 0.24178 | 0.457404 | 0.0236203 | -0.0214276 |
| movement_rss | 40% | jar_global_myopic | 0.714599 | 0.218468 | 0.242349 | 0.460817 | 0.0264643 | -0.0208585 |
| movement_rss | 40% | jar_variance | 0.714599 | 0.214674 | 0.24269 | 0.457365 | 0.0226705 | -0.020517 |
| movement_rss | 40% | jar_no_impact | 0.714599 | 0.244052 | 0.218663 | 0.462715 | 0.0520482 | -0.0445441 |
| movement_rss | 40% | world_error_rho | 0.714599 | 0.234247 | 0.23527 | 0.469517 | 0.0422429 | -0.0279369 |
| movement_rss | 40% | world_error_global | 0.714599 | 0.249307 | 0.213972 | 0.463279 | 0.0573028 | -0.049235 |
| occupancy_detection | 20% | random | 0.80341 | 0.0851086 | 0.677854 | 0.762962 | — | — |
| occupancy_detection | 20% | jar_full | 0.80341 | 0.143017 | 0.606276 | 0.749293 | 0.0579083 | -0.0715774 |
| occupancy_detection | 20% | jar_myopic | 0.80341 | 0.080754 | 0.651919 | 0.732673 | -0.00435456 | -0.0259346 |
| occupancy_detection | 20% | jar_global | 0.80341 | 0.171728 | 0.581978 | 0.753707 | 0.0866198 | -0.0958752 |
| occupancy_detection | 20% | jar_global_myopic | 0.80341 | 0.0842391 | 0.666962 | 0.751201 | -0.000869451 | -0.0108916 |
| occupancy_detection | 20% | jar_variance | 0.80341 | 0.200443 | 0.12026 | 0.320703 | 0.115334 | -0.557594 |
| occupancy_detection | 20% | jar_no_impact | 0.80341 | 0.159278 | 0.584068 | 0.743346 | 0.0741697 | -0.0937853 |
| occupancy_detection | 20% | world_error_rho | 0.80341 | 0.080754 | 0.651919 | 0.732673 | -0.00435456 | -0.0259346 |
| occupancy_detection | 20% | world_error_global | 0.80341 | 0.0783727 | 0.655192 | 0.733564 | -0.00673584 | -0.0226618 |
| occupancy_detection | 40% | random | 0.805385 | 0.0953392 | 0.684024 | 0.779364 | — | — |
| occupancy_detection | 40% | jar_full | 0.805385 | 0.125456 | 0.629959 | 0.755415 | 0.0301165 | -0.0540651 |
| occupancy_detection | 40% | jar_myopic | 0.805385 | 0.157578 | 0.610649 | 0.768227 | 0.0622384 | -0.0733749 |
| occupancy_detection | 40% | jar_global | 0.805385 | 0.182412 | 0.591567 | 0.773979 | 0.0870726 | -0.0924573 |
| occupancy_detection | 40% | jar_global_myopic | 0.805385 | 0.0980188 | 0.676474 | 0.774492 | 0.00267956 | -0.00755069 |
| occupancy_detection | 40% | jar_variance | 0.805385 | 0.322897 | 0.411673 | 0.734571 | 0.227558 | -0.272351 |
| occupancy_detection | 40% | jar_no_impact | 0.805385 | 0.182757 | 0.574982 | 0.757739 | 0.0874175 | -0.109042 |
| occupancy_detection | 40% | world_error_rho | 0.805385 | 0.102033 | 0.661207 | 0.76324 | 0.0066937 | -0.0228169 |
| occupancy_detection | 40% | world_error_global | 0.805385 | 0.0971285 | 0.666672 | 0.7638 | 0.00178931 | -0.0173526 |
| room_occupancy | 20% | random | 0.666715 | 0.0787979 | 0.505927 | 0.584725 | — | — |
| room_occupancy | 20% | jar_full | 0.666715 | 0.0892721 | 0.450161 | 0.539433 | 0.0104741 | -0.0557669 |
| room_occupancy | 20% | jar_myopic | 0.666715 | 0.0867812 | 0.444047 | 0.530828 | 0.00798321 | -0.0618808 |
| room_occupancy | 20% | jar_global | 0.666715 | 0.0891008 | 0.474255 | 0.563355 | 0.0103029 | -0.0316728 |
| room_occupancy | 20% | jar_global_myopic | 0.666715 | 0.0873617 | 0.476285 | 0.563646 | 0.00856379 | -0.0296429 |
| room_occupancy | 20% | jar_variance | 0.666715 | 0.112089 | 0.407709 | 0.519798 | 0.0332908 | -0.098218 |
| room_occupancy | 20% | jar_no_impact | 0.666715 | 0.0969796 | 0.460525 | 0.557504 | 0.0181816 | -0.0454029 |
| room_occupancy | 20% | world_error_rho | 0.666715 | 0.102742 | 0.432089 | 0.534831 | 0.0239443 | -0.0738387 |
| room_occupancy | 20% | world_error_global | 0.666715 | 0.0848666 | 0.468426 | 0.553292 | 0.0060687 | -0.0375016 |
| room_occupancy | 40% | random | 0.663559 | 0.0974627 | 0.530752 | 0.628215 | — | — |
| room_occupancy | 40% | jar_full | 0.663559 | 0.129461 | 0.401134 | 0.530594 | 0.0319978 | -0.129618 |
| room_occupancy | 40% | jar_myopic | 0.663559 | 0.123448 | 0.425801 | 0.549249 | 0.0259854 | -0.104951 |
| room_occupancy | 40% | jar_global | 0.663559 | 0.131535 | 0.458873 | 0.590408 | 0.0340718 | -0.0718789 |
| room_occupancy | 40% | jar_global_myopic | 0.663559 | 0.115565 | 0.506814 | 0.622379 | 0.018102 | -0.023938 |
| room_occupancy | 40% | jar_variance | 0.663559 | 0.127499 | 0.408081 | 0.53558 | 0.0300361 | -0.122671 |
| room_occupancy | 40% | jar_no_impact | 0.663559 | 0.136941 | 0.45916 | 0.596101 | 0.0394785 | -0.0715923 |
| room_occupancy | 40% | world_error_rho | 0.663559 | 0.139682 | 0.424886 | 0.564568 | 0.0422193 | -0.105866 |
| room_occupancy | 40% | world_error_global | 0.663559 | 0.0974112 | 0.466984 | 0.564395 | -5.1546e-05 | -0.0637678 |
| seoul_bike | 20% | random | 0.690361 | 0.0971058 | 0.387855 | 0.484961 | — | — |
| seoul_bike | 20% | jar_full | 0.690361 | 0.0959317 | -0.0879338 | 0.00799785 | -0.00117409 | -0.475789 |
| seoul_bike | 20% | jar_myopic | 0.690361 | 0.0959317 | -0.0879338 | 0.00799785 | -0.00117409 | -0.475789 |
| seoul_bike | 20% | jar_global | 0.690361 | 0.140229 | 0.255527 | 0.395757 | 0.0431233 | -0.132328 |
| seoul_bike | 20% | jar_global_myopic | 0.690361 | 0.138329 | 0.261576 | 0.399905 | 0.0412231 | -0.126279 |
| seoul_bike | 20% | jar_variance | 0.690361 | 0.133605 | 0.252095 | 0.3857 | 0.0364991 | -0.13576 |
| seoul_bike | 20% | jar_no_impact | 0.690361 | 0.126029 | 0.331071 | 0.4571 | 0.0289233 | -0.0567844 |
| seoul_bike | 20% | world_error_rho | 0.690361 | 0.0854912 | -0.0118952 | 0.073596 | -0.0116146 | -0.39975 |
| seoul_bike | 20% | world_error_global | 0.690361 | 0.136104 | 0.265126 | 0.40123 | 0.0389985 | -0.122729 |
| seoul_bike | 40% | random | 0.691956 | 0.146825 | 0.40687 | 0.553694 | — | — |
| seoul_bike | 40% | jar_full | 0.691956 | 0.201897 | 0.285914 | 0.487811 | 0.0550725 | -0.120955 |
| seoul_bike | 40% | jar_myopic | 0.691956 | 0.217212 | 0.166162 | 0.383374 | 0.0703871 | -0.240707 |
| seoul_bike | 40% | jar_global | 0.691956 | 0.21518 | 0.296103 | 0.511283 | 0.0683551 | -0.110766 |
| seoul_bike | 40% | jar_global_myopic | 0.691956 | 0.213578 | 0.306007 | 0.519585 | 0.0667531 | -0.100863 |
| seoul_bike | 40% | jar_variance | 0.691956 | 0.211518 | 0.301474 | 0.512991 | 0.0646932 | -0.105396 |
| seoul_bike | 40% | jar_no_impact | 0.691956 | 0.187743 | 0.363498 | 0.551241 | 0.0409179 | -0.0433714 |
| seoul_bike | 40% | world_error_rho | 0.691956 | 0.224376 | 0.21624 | 0.440616 | 0.0775515 | -0.190629 |
| seoul_bike | 40% | world_error_global | 0.691956 | 0.21058 | 0.30935 | 0.51993 | 0.0637557 | -0.0975197 |
| tetouan_power | 20% | random | 0.522534 | 0.0752779 | 0.317456 | 0.392734 | — | — |
| tetouan_power | 20% | jar_full | 0.522534 | 0.0930123 | -0.0722969 | 0.0207154 | 0.0177344 | -0.389753 |
| tetouan_power | 20% | jar_myopic | 0.522534 | 0.0925438 | 0.124881 | 0.217425 | 0.017266 | -0.192575 |
| tetouan_power | 20% | jar_global | 0.522534 | 0.0964187 | 0.203084 | 0.299502 | 0.0211408 | -0.114372 |
| tetouan_power | 20% | jar_global_myopic | 0.522534 | 0.0836069 | 0.205793 | 0.2894 | 0.00832904 | -0.111663 |
| tetouan_power | 20% | jar_variance | 0.522534 | 0.18933 | -0.115159 | 0.0741708 | 0.114052 | -0.432615 |
| tetouan_power | 20% | jar_no_impact | 0.522534 | 0.143134 | 0.0614828 | 0.204617 | 0.0678559 | -0.255973 |
| tetouan_power | 20% | world_error_rho | 0.522534 | 0.126956 | -0.0938793 | 0.0330762 | 0.0516777 | -0.411335 |
| tetouan_power | 20% | world_error_global | 0.522534 | 0.095036 | 0.0771461 | 0.172182 | 0.0197582 | -0.24031 |
| tetouan_power | 40% | random | 0.522301 | 0.107315 | 0.330906 | 0.438221 | — | — |
| tetouan_power | 40% | jar_full | 0.522301 | 0.193667 | 0.177712 | 0.371379 | 0.086352 | -0.153194 |
| tetouan_power | 40% | jar_myopic | 0.522301 | 0.182729 | 0.204277 | 0.387006 | 0.0754137 | -0.126629 |
| tetouan_power | 40% | jar_global | 0.522301 | 0.167246 | 0.226537 | 0.393783 | 0.0599307 | -0.104369 |
| tetouan_power | 40% | jar_global_myopic | 0.522301 | 0.15422 | 0.179002 | 0.333222 | 0.0469046 | -0.151904 |
| tetouan_power | 40% | jar_variance | 0.522301 | 0.30766 | 0.0197258 | 0.327386 | 0.200345 | -0.31118 |
| tetouan_power | 40% | jar_no_impact | 0.522301 | 0.225827 | 0.143713 | 0.36954 | 0.118512 | -0.187194 |
| tetouan_power | 40% | world_error_rho | 0.522301 | 0.20573 | 0.0465395 | 0.25227 | 0.098415 | -0.284367 |
| tetouan_power | 40% | world_error_global | 0.522301 | 0.177905 | 0.165994 | 0.343899 | 0.0705901 | -0.164912 |

## 缺失模式与覆盖

列覆盖差是各列已购比例的最大值减最小值；空间 HHI 是按归一化坐标划为 4×4 格后，各格已购单元占比的平方和（空集为零）。它们用于描述购买是否集中，没有普适的最佳值。按组覆盖比例保存在 source_means.csv/summary.json。

| 数据集 | 预算 | 策略 | 已购条目比例 | 已购单元比例 | 列覆盖差 | 空间 HHI |
|---|---:|---|---:|---:|---:|---:|
| har | 20% | random | 0.195312 | 0.195312 | 0 | 0.272 |
| har | 20% | jar_full | 0.195312 | 0.195312 | 0 | 0.5008 |
| har | 20% | jar_myopic | 0.195312 | 0.195312 | 0 | 0.5008 |
| har | 20% | jar_global | 0.195312 | 0.195312 | 0 | 0.3128 |
| har | 20% | jar_global_myopic | 0.195312 | 0.195312 | 0 | 0.32 |
| har | 20% | jar_variance | 0.195312 | 0.195312 | 0 | 0.3296 |
| har | 20% | jar_no_impact | 0.195312 | 0.195312 | 0 | 0.312 |
| har | 20% | world_error_rho | 0.195312 | 0.195312 | 0 | 0.5008 |
| har | 20% | world_error_global | 0.195312 | 0.195312 | 0 | 0.3608 |
| har | 40% | random | 0.398438 | 0.398438 | 0 | 0.257017 |
| har | 40% | jar_full | 0.398438 | 0.398438 | 0 | 0.290465 |
| har | 40% | jar_myopic | 0.398438 | 0.398438 | 0 | 0.315263 |
| har | 40% | jar_global | 0.398438 | 0.398438 | 0 | 0.289696 |
| har | 40% | jar_global_myopic | 0.398438 | 0.398438 | 0 | 0.268551 |
| har | 40% | jar_variance | 0.398438 | 0.398438 | 0 | 0.282199 |
| har | 40% | jar_no_impact | 0.398438 | 0.398438 | 0 | 0.280469 |
| har | 40% | world_error_rho | 0.398438 | 0.398438 | 0 | 0.283353 |
| har | 40% | world_error_global | 0.398438 | 0.398438 | 0 | 0.296232 |
| metro_traffic | 20% | random | 0.2 | 0.2 | 0.0684952 | 0.0743045 |
| metro_traffic | 20% | jar_full | 0.2 | 0.2 | 0.798611 | 0.179968 |
| metro_traffic | 20% | jar_myopic | 0.2 | 0.2 | 0.507545 | 0.131097 |
| metro_traffic | 20% | jar_global | 0.2 | 0.2 | 0.472873 | 0.150323 |
| metro_traffic | 20% | jar_global_myopic | 0.2 | 0.2 | 0.464911 | 0.15042 |
| metro_traffic | 20% | jar_variance | 0.2 | 0.2 | 0.558917 | 0.139765 |
| metro_traffic | 20% | jar_no_impact | 0.2 | 0.2 | 0.612015 | 0.137062 |
| metro_traffic | 20% | world_error_rho | 0.2 | 0.2 | 0.798611 | 0.179968 |
| metro_traffic | 20% | world_error_global | 0.2 | 0.2 | 0.447068 | 0.151876 |
| metro_traffic | 40% | random | 0.4 | 0.4 | 0.0722269 | 0.0712651 |
| metro_traffic | 40% | jar_full | 0.4 | 0.4 | 0.713452 | 0.098334 |
| metro_traffic | 40% | jar_myopic | 0.4 | 0.4 | 0.833058 | 0.127608 |
| metro_traffic | 40% | jar_global | 0.4 | 0.4 | 0.906468 | 0.155722 |
| metro_traffic | 40% | jar_global_myopic | 0.4 | 0.4 | 0.944268 | 0.154761 |
| metro_traffic | 40% | jar_variance | 0.4 | 0.4 | 0.904345 | 0.138167 |
| metro_traffic | 40% | jar_no_impact | 0.4 | 0.4 | 0.731013 | 0.12373 |
| metro_traffic | 40% | world_error_rho | 0.4 | 0.4 | 0.204933 | 0.0736663 |
| metro_traffic | 40% | world_error_global | 0.4 | 0.4 | 0.916022 | 0.154743 |
| movement_rss | 20% | random | 0.188235 | 0.188235 | 0 | 0.330464 |
| movement_rss | 20% | jar_full | 0.188235 | 0.188235 | 0 | 0.327824 |
| movement_rss | 20% | jar_myopic | 0.188235 | 0.188235 | 0 | 0.352617 |
| movement_rss | 20% | jar_global | 0.188235 | 0.188235 | 0 | 0.37741 |
| movement_rss | 20% | jar_global_myopic | 0.188235 | 0.188235 | 0 | 0.349633 |
| movement_rss | 20% | jar_variance | 0.188235 | 0.188235 | 0 | 0.380395 |
| movement_rss | 20% | jar_no_impact | 0.188235 | 0.188235 | 0 | 0.331956 |
| movement_rss | 20% | world_error_rho | 0.188235 | 0.188235 | 0 | 0.426538 |
| movement_rss | 20% | world_error_global | 0.188235 | 0.188235 | 0 | 0.40668 |
| movement_rss | 40% | random | 0.391176 | 0.391176 | 0 | 0.274384 |
| movement_rss | 40% | jar_full | 0.391176 | 0.391176 | 0 | 0.29345 |
| movement_rss | 40% | jar_myopic | 0.391176 | 0.391176 | 0 | 0.294012 |
| movement_rss | 40% | jar_global | 0.391176 | 0.391176 | 0 | 0.330126 |
| movement_rss | 40% | jar_global_myopic | 0.391176 | 0.391176 | 0 | 0.317069 |
| movement_rss | 40% | jar_variance | 0.391176 | 0.391176 | 0 | 0.269219 |
| movement_rss | 40% | jar_no_impact | 0.391176 | 0.391176 | 0 | 0.321391 |
| movement_rss | 40% | world_error_rho | 0.391176 | 0.391176 | 0 | 0.356704 |
| movement_rss | 40% | world_error_global | 0.391176 | 0.391176 | 0 | 0.348251 |
| occupancy_detection | 20% | random | 0.199219 | 0.199219 | 0.0527344 | 0.0701653 |
| occupancy_detection | 20% | jar_full | 0.199219 | 0.199219 | 0.275391 | 0.133843 |
| occupancy_detection | 20% | jar_myopic | 0.199219 | 0.199219 | 0.166016 | 0.127211 |
| occupancy_detection | 20% | jar_global | 0.199219 | 0.199219 | 0.376953 | 0.117935 |
| occupancy_detection | 20% | jar_global_myopic | 0.199219 | 0.199219 | 0.15625 | 0.0855921 |
| occupancy_detection | 20% | jar_variance | 0.199219 | 0.199219 | 0.40625 | 0.223856 |
| occupancy_detection | 20% | jar_no_impact | 0.199219 | 0.199219 | 0.347656 | 0.114715 |
| occupancy_detection | 20% | world_error_rho | 0.199219 | 0.199219 | 0.166016 | 0.127211 |
| occupancy_detection | 20% | world_error_global | 0.199219 | 0.199219 | 0.189453 | 0.0938581 |
| occupancy_detection | 40% | random | 0.398438 | 0.398438 | 0.0761719 | 0.0651192 |
| occupancy_detection | 40% | jar_full | 0.398438 | 0.398438 | 0.330078 | 0.0980392 |
| occupancy_detection | 40% | jar_myopic | 0.398438 | 0.398438 | 0.318359 | 0.0870338 |
| occupancy_detection | 40% | jar_global | 0.398438 | 0.398438 | 0.326172 | 0.0773621 |
| occupancy_detection | 40% | jar_global_myopic | 0.398438 | 0.398438 | 0.285156 | 0.0775663 |
| occupancy_detection | 40% | jar_variance | 0.398438 | 0.398438 | 0.359375 | 0.120122 |
| occupancy_detection | 40% | jar_no_impact | 0.398438 | 0.398438 | 0.287109 | 0.0859045 |
| occupancy_detection | 40% | world_error_rho | 0.398438 | 0.398438 | 0.347656 | 0.0950115 |
| occupancy_detection | 40% | world_error_global | 0.398438 | 0.398438 | 0.199219 | 0.0804138 |
| room_occupancy | 20% | random | 0.2 | 0.2 | 0.359375 | 0.0779622 |
| room_occupancy | 20% | jar_full | 0.2 | 0.2 | 0.9375 | 0.152995 |
| room_occupancy | 20% | jar_myopic | 0.2 | 0.2 | 0.9375 | 0.123047 |
| room_occupancy | 20% | jar_global | 0.2 | 0.2 | 0.78125 | 0.0901693 |
| room_occupancy | 20% | jar_global_myopic | 0.2 | 0.2 | 0.8125 | 0.0935872 |
| room_occupancy | 20% | jar_variance | 0.2 | 0.2 | 0.984375 | 0.153429 |
| room_occupancy | 20% | jar_no_impact | 0.2 | 0.2 | 0.796875 | 0.119575 |
| room_occupancy | 20% | world_error_rho | 0.2 | 0.2 | 1 | 0.15332 |
| room_occupancy | 20% | world_error_global | 0.2 | 0.2 | 0.953125 | 0.117893 |
| room_occupancy | 40% | random | 0.4 | 0.4 | 0.429688 | 0.0726997 |
| room_occupancy | 40% | jar_full | 0.4 | 0.4 | 1 | 0.100722 |
| room_occupancy | 40% | jar_myopic | 0.4 | 0.4 | 0.976562 | 0.0968153 |
| room_occupancy | 40% | jar_global | 0.4 | 0.4 | 0.9375 | 0.0890435 |
| room_occupancy | 40% | jar_global_myopic | 0.4 | 0.4 | 0.90625 | 0.0831028 |
| room_occupancy | 40% | jar_variance | 0.4 | 0.4 | 0.984375 | 0.130398 |
| room_occupancy | 40% | jar_no_impact | 0.4 | 0.4 | 0.953125 | 0.0924479 |
| room_occupancy | 40% | world_error_rho | 0.4 | 0.4 | 1 | 0.100301 |
| room_occupancy | 40% | world_error_global | 0.4 | 0.4 | 0.984375 | 0.106595 |
| seoul_bike | 20% | random | 0.199735 | 0.199735 | 0.0848214 | 0.0672668 |
| seoul_bike | 20% | jar_full | 0.199735 | 0.199735 | 0.6875 | 0.225001 |
| seoul_bike | 20% | jar_myopic | 0.199735 | 0.199735 | 0.6875 | 0.225001 |
| seoul_bike | 20% | jar_global | 0.199735 | 0.199735 | 0.494048 | 0.103581 |
| seoul_bike | 20% | jar_global_myopic | 0.199735 | 0.199735 | 0.566964 | 0.0966405 |
| seoul_bike | 20% | jar_variance | 0.199735 | 0.199735 | 0.505952 | 0.0999737 |
| seoul_bike | 20% | jar_no_impact | 0.199735 | 0.199735 | 0.245536 | 0.0782203 |
| seoul_bike | 20% | world_error_rho | 0.199735 | 0.199735 | 0.702381 | 0.223609 |
| seoul_bike | 20% | world_error_global | 0.199735 | 0.199735 | 0.592262 | 0.0941296 |
| seoul_bike | 40% | random | 0.399471 | 0.399471 | 0.125 | 0.0660634 |
| seoul_bike | 40% | jar_full | 0.399471 | 0.399471 | 0.644345 | 0.10189 |
| seoul_bike | 40% | jar_myopic | 0.399471 | 0.399471 | 0.89881 | 0.114454 |
| seoul_bike | 40% | jar_global | 0.399471 | 0.399471 | 0.775298 | 0.0824635 |
| seoul_bike | 40% | jar_global_myopic | 0.399471 | 0.399471 | 0.790179 | 0.0847263 |
| seoul_bike | 40% | jar_variance | 0.399471 | 0.399471 | 0.732143 | 0.0817645 |
| seoul_bike | 40% | jar_no_impact | 0.399471 | 0.399471 | 0.340774 | 0.0725804 |
| seoul_bike | 40% | world_error_rho | 0.399471 | 0.399471 | 0.830357 | 0.111148 |
| seoul_bike | 40% | world_error_global | 0.399471 | 0.399471 | 0.821429 | 0.0851744 |
| tetouan_power | 20% | random | 0.199653 | 0.199653 | 0.0798611 | 0.0649244 |
| tetouan_power | 20% | jar_full | 0.199653 | 0.199653 | 0.625 | 0.168516 |
| tetouan_power | 20% | jar_myopic | 0.199653 | 0.199653 | 0.494792 | 0.116578 |
| tetouan_power | 20% | jar_global | 0.199653 | 0.199653 | 0.246528 | 0.0788374 |
| tetouan_power | 20% | jar_global_myopic | 0.199653 | 0.199653 | 0.3125 | 0.088034 |
| tetouan_power | 20% | jar_variance | 0.199653 | 0.199653 | 0.645833 | 0.125066 |
| tetouan_power | 20% | jar_no_impact | 0.199653 | 0.199653 | 0.482639 | 0.110009 |
| tetouan_power | 20% | world_error_rho | 0.199653 | 0.199653 | 0.607639 | 0.1681 |
| tetouan_power | 20% | world_error_global | 0.199653 | 0.199653 | 0.409722 | 0.108866 |
| tetouan_power | 40% | random | 0.399306 | 0.399306 | 0.123264 | 0.0638374 |
| tetouan_power | 40% | jar_full | 0.399306 | 0.399306 | 0.623264 | 0.0933743 |
| tetouan_power | 40% | jar_myopic | 0.399306 | 0.399306 | 0.590278 | 0.0845156 |
| tetouan_power | 40% | jar_global | 0.399306 | 0.399306 | 0.414931 | 0.073483 |
| tetouan_power | 40% | jar_global_myopic | 0.399306 | 0.399306 | 0.579861 | 0.0829679 |
| tetouan_power | 40% | jar_variance | 0.399306 | 0.399306 | 0.767361 | 0.0980671 |
| tetouan_power | 40% | jar_no_impact | 0.399306 | 0.399306 | 0.564236 | 0.0825047 |
| tetouan_power | 40% | world_error_rho | 0.399306 | 0.399306 | 0.805556 | 0.10548 |
| tetouan_power | 40% | world_error_global | 0.399306 | 0.399306 | 0.684028 | 0.0848275 |

## 缺失、失败与面板排除

排除的源记录-预算组合：0。完整主表条件于这些结果可用；故障原因和原始已完成证据保留，不能据此挑选有利源记录。

| 数据集 | 源记录 | 预算 | 不完整策略×种子 / 计划 |
|---|---|---:|---:|

| 数据集 | 源记录 | 种子 | 预算 | 策略 | 状态 | 原因 |
|---|---|---:|---:|---|---|---|
