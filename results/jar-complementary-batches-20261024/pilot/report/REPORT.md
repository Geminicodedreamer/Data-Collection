# JAR 选点价值：控制变量诊断

本报告检验选点是否有效，不预设 JAR 优于 Random。所有指标来自未参与决策的离线真值；未运行、失败和不完整配对不填补为零。

记录任务 28/28；记录轨迹 168/168；缺失轨迹 0；状态计数 `{"completed": 168}`。
证据核验状态：`verified`。

## 比较条件

同一个源记录、选择种子和预算下，所有策略使用同一冻结解码器、初始观测、初始重建、任务和最终实付费用。一个源记录在某预算下只有所有预注册种子、所有策略均完成才进入主表。先在源记录内平均选择种子，再在数据集内等权平均源记录。源记录可能共享同一独立对象；选择种子不是独立训练种子。这里只报告描述统计，不计算置信区间、不作显著性判断、不计算跨数据集 rho 均值。

预算分别从相同初始状态运行；不同预算的轨迹不要求嵌套。预测世界按当前已购值重新条件化；这轮关闭候选兼容性拒绝与在线质量停止，与旧版端到端试验的运行协议不同。

| 策略 | 优化量 | 根风险估计 |
|---|---|---|
| random | uniform | — |
| jar_full | worst_group | learned_sigma |
| jar_full_complementary | worst_group | learned_sigma |

global_ratio 是全局损失除以全局阈值；global_nmae 使用原始全局归一化绝对误差。同一任务的固定预算排序可能相同，但数值尺度与多步规划中的费用项不同，不能混称为同一干预。

## 完整配对的精度与组风险

NMAE、未购部分 NMAE、rho 和原始最差组损失越低越好。rho 使用原有组阈值；极小阈值会放大 rho，不能把 rho 下降自动解释为最差组的原始误差下降。

| 数据集 | 预算 | 策略 | 源记录 完成/计划 | 独立对象 | 种子行 | NMAE | 未购 NMAE | rho | 原始最差组损失 | 实付费用 |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| har | 20% | random | 2/2 | 2 | 4 | 0.353986 | 0.439905 | 9.55865 | 0.71409 | 25 |
| har | 20% | jar_full | 2/2 | 2 | 4 | 0.368193 | 0.45756 | 7.92964 | 0.627822 | 25 |
| har | 20% | jar_full_complementary | 2/2 | 2 | 4 | 0.376361 | 0.467711 | 8.84459 | 0.751857 | 25 |
| har | 40% | random | 2/2 | 2 | 4 | 0.242661 | 0.403385 | 7.28519 | 0.512389 | 51 |
| har | 40% | jar_full | 2/2 | 2 | 4 | 0.247343 | 0.411167 | 5.7739 | 0.477068 | 51 |
| har | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.238379 | 0.396267 | 5.93736 | 0.508985 | 51 |
| metro_traffic | 20% | random | 2/2 | 2 | 4 | 0.181432 | 0.22679 | 12528.9 | 0.444744 | 164.5 |
| metro_traffic | 20% | jar_full | 2/2 | 2 | 4 | 0.237691 | 0.297114 | 2548.99 | 0.58045 | 164.5 |
| metro_traffic | 20% | jar_full_complementary | 2/2 | 2 | 4 | 0.518468 | 0.648085 | 536.539 | 1.0005 | 164.5 |
| metro_traffic | 40% | random | 2/2 | 2 | 4 | 0.11668 | 0.194467 | 10058.7 | 0.271677 | 329 |
| metro_traffic | 40% | jar_full | 2/2 | 2 | 4 | 0.128864 | 0.214773 | 15211 | 0.354259 | 329 |
| metro_traffic | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.227563 | 0.379272 | 6.20576 | 0.501151 | 329 |
| movement_rss | 20% | random | 2/2 | 1 | 4 | 0.35783 | 0.440795 | 3.1165 | 0.52527 | 8.5 |
| movement_rss | 20% | jar_full | 2/2 | 1 | 4 | 0.343497 | 0.423329 | 2.50056 | 0.463114 | 8.5 |
| movement_rss | 20% | jar_full_complementary | 2/2 | 1 | 4 | 0.352322 | 0.433676 | 2.49619 | 0.452858 | 8.5 |
| movement_rss | 40% | random | 2/2 | 1 | 4 | 0.259388 | 0.426033 | 2.29294 | 0.375597 | 17.5 |
| movement_rss | 40% | jar_full | 2/2 | 1 | 4 | 0.250952 | 0.41245 | 1.95356 | 0.346687 | 17.5 |
| movement_rss | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.244208 | 0.401226 | 1.87595 | 0.329523 | 17.5 |
| occupancy_detection | 20% | random | 2/2 | 1 | 4 | 0.040448 | 0.0505107 | 6.708 | 0.0687744 | 102 |
| occupancy_detection | 20% | jar_full | 2/2 | 1 | 4 | 0.0541171 | 0.0675803 | 8.87046 | 0.0897979 | 102 |
| occupancy_detection | 20% | jar_full_complementary | 2/2 | 1 | 4 | 0.0627012 | 0.0783001 | 8.35717 | 0.12288 | 102 |
| occupancy_detection | 40% | random | 2/2 | 1 | 4 | 0.0260212 | 0.043256 | 4.54684 | 0.0482447 | 204 |
| occupancy_detection | 40% | jar_full | 2/2 | 1 | 4 | 0.0499698 | 0.0830668 | 8.71903 | 0.110554 | 204 |
| occupancy_detection | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.0304238 | 0.0505746 | 5.0428 | 0.0517972 | 204 |
| room_occupancy | 20% | random | 2/2 | 1 | 4 | 0.0819896 | 0.102487 | 130450 | 0.140623 | 60 |
| room_occupancy | 20% | jar_full | 2/2 | 1 | 4 | 0.127282 | 0.159103 | 130961 | 0.263998 | 60 |
| room_occupancy | 20% | jar_full_complementary | 2/2 | 1 | 4 | 0.139127 | 0.173909 | 74331.7 | 0.383734 | 60 |
| room_occupancy | 40% | random | 2/2 | 1 | 4 | 0.0353445 | 0.0589074 | 41845.7 | 0.0588261 | 120 |
| room_occupancy | 40% | jar_full | 2/2 | 1 | 4 | 0.132965 | 0.221608 | 3716.91 | 0.405023 | 120 |
| room_occupancy | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.133323 | 0.222205 | 18133.2 | 0.412574 | 120 |
| seoul_bike | 20% | random | 2/2 | 2 | 4 | 0.2054 | 0.256666 | 2.70613 | 0.360604 | 302 |
| seoul_bike | 20% | jar_full | 2/2 | 2 | 4 | 0.682363 | 0.852672 | 8.12097 | 1.11569 | 302 |
| seoul_bike | 20% | jar_full_complementary | 2/2 | 2 | 4 | 0.233024 | 0.291184 | 3.09764 | 0.372738 | 302 |
| seoul_bike | 40% | random | 2/2 | 2 | 4 | 0.138262 | 0.230234 | 1.92312 | 0.230714 | 604 |
| seoul_bike | 40% | jar_full | 2/2 | 2 | 4 | 0.204145 | 0.339942 | 2.72216 | 0.422795 | 604 |
| seoul_bike | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.148195 | 0.246774 | 1.99122 | 0.282641 | 604 |
| tetouan_power | 20% | random | 2/2 | 1 | 4 | 0.1298 | 0.16218 | 10.8733 | 0.189549 | 230 |
| tetouan_power | 20% | jar_full | 2/2 | 1 | 4 | 0.501819 | 0.627001 | 63.5375 | 1.28813 | 230 |
| tetouan_power | 20% | jar_full_complementary | 2/2 | 1 | 4 | 0.438429 | 0.547798 | 47.4753 | 1.05183 | 230 |
| tetouan_power | 40% | random | 2/2 | 1 | 4 | 0.0840795 | 0.139971 | 7.30346 | 0.123108 | 460 |
| tetouan_power | 40% | jar_full | 2/2 | 1 | 4 | 0.150922 | 0.251245 | 15.1193 | 0.298418 | 460 |
| tetouan_power | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.120242 | 0.200172 | 11.1563 | 0.19252 | 460 |

## 相对 Random 的配对差值

差值 = 策略 − Random；负误差差值表示策略更好。胜/平/负按源记录内选择种子平均后判断，不是按单个选择种子计票。数值平局容差为 1e-10 + 1e-8 × 两个值绝对值的较大者。

| 数据集 | 预算 | 策略 | 指标 | 配对源数 | 平均差值 | 胜/平/负 |
|---|---:|---|---|---:|---:|---:|
| har | 20% | jar_full | fixed_nmae | 2 | 0.014207 | 1/0/1 |
| har | 20% | jar_full | remaining_nmae | 2 | 0.0176553 | 1/0/1 |
| har | 20% | jar_full | rho | 2 | -1.62901 | 1/0/1 |
| har | 20% | jar_full | max_group_loss | 2 | -0.0862674 | 1/0/1 |
| har | 20% | jar_full_complementary | fixed_nmae | 2 | 0.0223754 | 0/0/2 |
| har | 20% | jar_full_complementary | remaining_nmae | 2 | 0.0278064 | 0/0/2 |
| har | 20% | jar_full_complementary | rho | 2 | -0.714061 | 1/0/1 |
| har | 20% | jar_full_complementary | max_group_loss | 2 | 0.0377679 | 0/0/2 |
| har | 40% | jar_full | fixed_nmae | 2 | 0.0046817 | 0/0/2 |
| har | 40% | jar_full | remaining_nmae | 2 | 0.00778257 | 0/0/2 |
| har | 40% | jar_full | rho | 2 | -1.51129 | 1/0/1 |
| har | 40% | jar_full | max_group_loss | 2 | -0.0353204 | 1/0/1 |
| har | 40% | jar_full_complementary | fixed_nmae | 2 | -0.00428189 | 1/0/1 |
| har | 40% | jar_full_complementary | remaining_nmae | 2 | -0.00711795 | 1/0/1 |
| har | 40% | jar_full_complementary | rho | 2 | -1.34783 | 2/0/0 |
| har | 40% | jar_full_complementary | max_group_loss | 2 | -0.00340387 | 1/0/1 |
| metro_traffic | 20% | jar_full | fixed_nmae | 2 | 0.0562593 | 0/0/2 |
| metro_traffic | 20% | jar_full | remaining_nmae | 2 | 0.0703241 | 0/0/2 |
| metro_traffic | 20% | jar_full | rho | 2 | -9979.9 | 2/0/0 |
| metro_traffic | 20% | jar_full | max_group_loss | 2 | 0.135706 | 0/0/2 |
| metro_traffic | 20% | jar_full_complementary | fixed_nmae | 2 | 0.337036 | 0/0/2 |
| metro_traffic | 20% | jar_full_complementary | remaining_nmae | 2 | 0.421295 | 0/0/2 |
| metro_traffic | 20% | jar_full_complementary | rho | 2 | -11992.4 | 2/0/0 |
| metro_traffic | 20% | jar_full_complementary | max_group_loss | 2 | 0.55576 | 0/0/2 |
| metro_traffic | 40% | jar_full | fixed_nmae | 2 | 0.0121836 | 1/0/1 |
| metro_traffic | 40% | jar_full | remaining_nmae | 2 | 0.020306 | 1/0/1 |
| metro_traffic | 40% | jar_full | rho | 2 | 5152.36 | 0/0/2 |
| metro_traffic | 40% | jar_full | max_group_loss | 2 | 0.0825814 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | fixed_nmae | 2 | 0.110883 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | remaining_nmae | 2 | 0.184805 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | rho | 2 | -10052.5 | 2/0/0 |
| metro_traffic | 40% | jar_full_complementary | max_group_loss | 2 | 0.229473 | 0/0/2 |
| movement_rss | 20% | jar_full | fixed_nmae | 2 | -0.014333 | 2/0/0 |
| movement_rss | 20% | jar_full | remaining_nmae | 2 | -0.0174653 | 2/0/0 |
| movement_rss | 20% | jar_full | rho | 2 | -0.615944 | 2/0/0 |
| movement_rss | 20% | jar_full | max_group_loss | 2 | -0.0621562 | 2/0/0 |
| movement_rss | 20% | jar_full_complementary | fixed_nmae | 2 | -0.00550778 | 1/0/1 |
| movement_rss | 20% | jar_full_complementary | remaining_nmae | 2 | -0.00711898 | 1/0/1 |
| movement_rss | 20% | jar_full_complementary | rho | 2 | -0.620307 | 2/0/0 |
| movement_rss | 20% | jar_full_complementary | max_group_loss | 2 | -0.0724121 | 2/0/0 |
| movement_rss | 40% | jar_full | fixed_nmae | 2 | -0.00843611 | 1/0/1 |
| movement_rss | 40% | jar_full | remaining_nmae | 2 | -0.0135829 | 1/0/1 |
| movement_rss | 40% | jar_full | rho | 2 | -0.339383 | 2/0/0 |
| movement_rss | 40% | jar_full | max_group_loss | 2 | -0.0289101 | 1/0/1 |
| movement_rss | 40% | jar_full_complementary | fixed_nmae | 2 | -0.0151799 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | remaining_nmae | 2 | -0.0248077 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | rho | 2 | -0.416992 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | max_group_loss | 2 | -0.0460736 | 2/0/0 |
| occupancy_detection | 20% | jar_full | fixed_nmae | 2 | 0.0136691 | 0/0/2 |
| occupancy_detection | 20% | jar_full | remaining_nmae | 2 | 0.0170697 | 0/0/2 |
| occupancy_detection | 20% | jar_full | rho | 2 | 2.16245 | 0/0/2 |
| occupancy_detection | 20% | jar_full | max_group_loss | 2 | 0.0210235 | 0/0/2 |
| occupancy_detection | 20% | jar_full_complementary | fixed_nmae | 2 | 0.0222532 | 0/0/2 |
| occupancy_detection | 20% | jar_full_complementary | remaining_nmae | 2 | 0.0277894 | 0/0/2 |
| occupancy_detection | 20% | jar_full_complementary | rho | 2 | 1.64917 | 1/0/1 |
| occupancy_detection | 20% | jar_full_complementary | max_group_loss | 2 | 0.0541055 | 0/0/2 |
| occupancy_detection | 40% | jar_full | fixed_nmae | 2 | 0.0239487 | 0/0/2 |
| occupancy_detection | 40% | jar_full | remaining_nmae | 2 | 0.0398108 | 0/0/2 |
| occupancy_detection | 40% | jar_full | rho | 2 | 4.17219 | 0/0/2 |
| occupancy_detection | 40% | jar_full | max_group_loss | 2 | 0.062309 | 0/0/2 |
| occupancy_detection | 40% | jar_full_complementary | fixed_nmae | 2 | 0.00440262 | 1/0/1 |
| occupancy_detection | 40% | jar_full_complementary | remaining_nmae | 2 | 0.00731863 | 1/0/1 |
| occupancy_detection | 40% | jar_full_complementary | rho | 2 | 0.495961 | 1/0/1 |
| occupancy_detection | 40% | jar_full_complementary | max_group_loss | 2 | 0.00355254 | 1/0/1 |
| room_occupancy | 20% | jar_full | fixed_nmae | 2 | 0.0452928 | 0/0/2 |
| room_occupancy | 20% | jar_full | remaining_nmae | 2 | 0.056616 | 0/0/2 |
| room_occupancy | 20% | jar_full | rho | 2 | 510.7 | 1/0/1 |
| room_occupancy | 20% | jar_full | max_group_loss | 2 | 0.123375 | 0/0/2 |
| room_occupancy | 20% | jar_full_complementary | fixed_nmae | 2 | 0.0571374 | 0/0/2 |
| room_occupancy | 20% | jar_full_complementary | remaining_nmae | 2 | 0.0714217 | 0/0/2 |
| room_occupancy | 20% | jar_full_complementary | rho | 2 | -56118.6 | 1/0/1 |
| room_occupancy | 20% | jar_full_complementary | max_group_loss | 2 | 0.243112 | 0/0/2 |
| room_occupancy | 40% | jar_full | fixed_nmae | 2 | 0.0976204 | 0/0/2 |
| room_occupancy | 40% | jar_full | remaining_nmae | 2 | 0.162701 | 0/0/2 |
| room_occupancy | 40% | jar_full | rho | 2 | -38128.8 | 2/0/0 |
| room_occupancy | 40% | jar_full | max_group_loss | 2 | 0.346197 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0979785 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | remaining_nmae | 2 | 0.163297 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | rho | 2 | -23712.5 | 2/0/0 |
| room_occupancy | 40% | jar_full_complementary | max_group_loss | 2 | 0.353748 | 0/0/2 |
| seoul_bike | 20% | jar_full | fixed_nmae | 2 | 0.476963 | 0/0/2 |
| seoul_bike | 20% | jar_full | remaining_nmae | 2 | 0.596007 | 0/0/2 |
| seoul_bike | 20% | jar_full | rho | 2 | 5.41484 | 0/0/2 |
| seoul_bike | 20% | jar_full | max_group_loss | 2 | 0.755083 | 0/0/2 |
| seoul_bike | 20% | jar_full_complementary | fixed_nmae | 2 | 0.0276237 | 0/0/2 |
| seoul_bike | 20% | jar_full_complementary | remaining_nmae | 2 | 0.0345182 | 0/0/2 |
| seoul_bike | 20% | jar_full_complementary | rho | 2 | 0.391512 | 0/0/2 |
| seoul_bike | 20% | jar_full_complementary | max_group_loss | 2 | 0.0121337 | 1/0/1 |
| seoul_bike | 40% | jar_full | fixed_nmae | 2 | 0.0658827 | 0/0/2 |
| seoul_bike | 40% | jar_full | remaining_nmae | 2 | 0.109708 | 0/0/2 |
| seoul_bike | 40% | jar_full | rho | 2 | 0.799042 | 0/0/2 |
| seoul_bike | 40% | jar_full | max_group_loss | 2 | 0.192081 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | fixed_nmae | 2 | 0.00993265 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0165398 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | rho | 2 | 0.0681015 | 1/0/1 |
| seoul_bike | 40% | jar_full_complementary | max_group_loss | 2 | 0.0519276 | 0/0/2 |
| tetouan_power | 20% | jar_full | fixed_nmae | 2 | 0.372018 | 0/0/2 |
| tetouan_power | 20% | jar_full | remaining_nmae | 2 | 0.464821 | 0/0/2 |
| tetouan_power | 20% | jar_full | rho | 2 | 52.6642 | 0/0/2 |
| tetouan_power | 20% | jar_full | max_group_loss | 2 | 1.09858 | 0/0/2 |
| tetouan_power | 20% | jar_full_complementary | fixed_nmae | 2 | 0.308629 | 0/0/2 |
| tetouan_power | 20% | jar_full_complementary | remaining_nmae | 2 | 0.385619 | 0/0/2 |
| tetouan_power | 20% | jar_full_complementary | rho | 2 | 36.6019 | 0/0/2 |
| tetouan_power | 20% | jar_full_complementary | max_group_loss | 2 | 0.86228 | 0/0/2 |
| tetouan_power | 40% | jar_full | fixed_nmae | 2 | 0.0668421 | 0/0/2 |
| tetouan_power | 40% | jar_full | remaining_nmae | 2 | 0.111275 | 0/0/2 |
| tetouan_power | 40% | jar_full | rho | 2 | 7.81581 | 0/0/2 |
| tetouan_power | 40% | jar_full | max_group_loss | 2 | 0.17531 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0361626 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0602013 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | rho | 2 | 3.85289 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | max_group_loss | 2 | 0.069412 | 0/0/2 |

## 购买本身与重建更新的贡献

逐次购买的精确分解：初始 NMAE − 最终 NMAE = 新购位置的旧误差移除量 + 仍未购位置的误差改善量。两项使用同一个全表分母，并沿轨迹求和。前者是实测值回填直接消除的误差，后者可为负，表示重建更新损害了尚未购买部分。它们描述当前解码器下的实际轨迹；不能单独证明过拟合或因果机制。

| 数据集 | 预算 | 策略 | 初始 NMAE | 直接消除 | 未购部分改善 | 总改善 | 直接消除差值 vs Random | 未购改善差值 vs Random |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| har | 20% | random | 0.623879 | 0.120669 | 0.149224 | 0.269893 | — | — |
| har | 20% | jar_full | 0.623879 | 0.13247 | 0.123215 | 0.255686 | 0.0118016 | -0.0260086 |
| har | 20% | jar_full_complementary | 0.623879 | 0.113379 | 0.134138 | 0.247517 | -0.00728966 | -0.0150858 |
| har | 40% | random | 0.624081 | 0.200878 | 0.180542 | 0.381419 | — | — |
| har | 40% | jar_full | 0.624081 | 0.219817 | 0.156921 | 0.376738 | 0.0189391 | -0.0236208 |
| har | 40% | jar_full_complementary | 0.624081 | 0.225852 | 0.15985 | 0.385701 | 0.0249739 | -0.020692 |
| metro_traffic | 20% | random | 0.532436 | 0.0810755 | 0.269929 | 0.351005 | — | — |
| metro_traffic | 20% | jar_full | 0.532436 | 0.0479805 | 0.246765 | 0.294745 | -0.0330951 | -0.0231642 |
| metro_traffic | 20% | jar_full_complementary | 0.532436 | 0.00660291 | 0.00736574 | 0.0139686 | -0.0744726 | -0.262563 |
| metro_traffic | 40% | random | 0.532281 | 0.125945 | 0.289655 | 0.4156 | — | — |
| metro_traffic | 40% | jar_full | 0.532281 | 0.191584 | 0.211832 | 0.403417 | 0.0656393 | -0.0778229 |
| metro_traffic | 40% | jar_full_complementary | 0.532281 | 0.0854829 | 0.219235 | 0.304718 | -0.0404622 | -0.0704205 |
| movement_rss | 20% | random | 0.714378 | 0.104704 | 0.251844 | 0.356548 | — | — |
| movement_rss | 20% | jar_full | 0.714378 | 0.120118 | 0.250763 | 0.370881 | 0.0154139 | -0.00108085 |
| movement_rss | 20% | jar_full_complementary | 0.714378 | 0.125517 | 0.236539 | 0.362056 | 0.0208128 | -0.015305 |
| movement_rss | 40% | random | 0.714599 | 0.192004 | 0.263207 | 0.455211 | — | — |
| movement_rss | 40% | jar_full | 0.714599 | 0.212666 | 0.250981 | 0.463647 | 0.020662 | -0.0122259 |
| movement_rss | 40% | jar_full_complementary | 0.714599 | 0.232088 | 0.238303 | 0.470391 | 0.0400846 | -0.0249046 |
| occupancy_detection | 20% | random | 0.80341 | 0.0851086 | 0.677854 | 0.762962 | — | — |
| occupancy_detection | 20% | jar_full | 0.80341 | 0.143017 | 0.606276 | 0.749293 | 0.0579083 | -0.0715774 |
| occupancy_detection | 20% | jar_full_complementary | 0.80341 | 0.0836468 | 0.657062 | 0.740709 | -0.00146176 | -0.0207915 |
| occupancy_detection | 40% | random | 0.805385 | 0.0953392 | 0.684024 | 0.779364 | — | — |
| occupancy_detection | 40% | jar_full | 0.805385 | 0.125456 | 0.629959 | 0.755415 | 0.0301165 | -0.0540651 |
| occupancy_detection | 40% | jar_full_complementary | 0.805385 | 0.101797 | 0.673164 | 0.774961 | 0.006458 | -0.0108606 |
| room_occupancy | 20% | random | 0.666715 | 0.0787979 | 0.505927 | 0.584725 | — | — |
| room_occupancy | 20% | jar_full | 0.666715 | 0.0892721 | 0.450161 | 0.539433 | 0.0104741 | -0.0557669 |
| room_occupancy | 20% | jar_full_complementary | 0.666715 | 0.0481615 | 0.479426 | 0.527588 | -0.0306364 | -0.026501 |
| room_occupancy | 40% | random | 0.663559 | 0.0974627 | 0.530752 | 0.628215 | — | — |
| room_occupancy | 40% | jar_full | 0.663559 | 0.129461 | 0.401134 | 0.530594 | 0.0319978 | -0.129618 |
| room_occupancy | 40% | jar_full_complementary | 0.663559 | 0.0574489 | 0.472787 | 0.530236 | -0.0400138 | -0.0579646 |
| seoul_bike | 20% | random | 0.690361 | 0.0971058 | 0.387855 | 0.484961 | — | — |
| seoul_bike | 20% | jar_full | 0.690361 | 0.0959317 | -0.0879338 | 0.00799785 | -0.00117409 | -0.475789 |
| seoul_bike | 20% | jar_full_complementary | 0.690361 | 0.108743 | 0.348594 | 0.457337 | 0.0116371 | -0.0392608 |
| seoul_bike | 40% | random | 0.691956 | 0.146825 | 0.40687 | 0.553694 | — | — |
| seoul_bike | 40% | jar_full | 0.691956 | 0.201897 | 0.285914 | 0.487811 | 0.0550725 | -0.120955 |
| seoul_bike | 40% | jar_full_complementary | 0.691956 | 0.171584 | 0.372178 | 0.543762 | 0.0247594 | -0.0346921 |
| tetouan_power | 20% | random | 0.522534 | 0.0752779 | 0.317456 | 0.392734 | — | — |
| tetouan_power | 20% | jar_full | 0.522534 | 0.0930123 | -0.0722969 | 0.0207154 | 0.0177344 | -0.389753 |
| tetouan_power | 20% | jar_full_complementary | 0.522534 | 0.105487 | -0.0213818 | 0.0841052 | 0.0302091 | -0.338838 |
| tetouan_power | 40% | random | 0.522301 | 0.107315 | 0.330906 | 0.438221 | — | — |
| tetouan_power | 40% | jar_full | 0.522301 | 0.193667 | 0.177712 | 0.371379 | 0.086352 | -0.153194 |
| tetouan_power | 40% | jar_full_complementary | 0.522301 | 0.187376 | 0.214682 | 0.402059 | 0.0800611 | -0.116224 |

## 缺失模式与覆盖

列覆盖差是各列已购比例的最大值减最小值；空间 HHI 是按归一化坐标划为 4×4 格后，各格已购单元占比的平方和（空集为零）。它们用于描述购买是否集中，没有普适的最佳值。按组覆盖比例保存在 source_means.csv/summary.json。

| 数据集 | 预算 | 策略 | 已购条目比例 | 已购单元比例 | 列覆盖差 | 空间 HHI |
|---|---:|---|---:|---:|---:|---:|
| har | 20% | random | 0.195312 | 0.195312 | 0 | 0.272 |
| har | 20% | jar_full | 0.195312 | 0.195312 | 0 | 0.5008 |
| har | 20% | jar_full_complementary | 0.195312 | 0.195312 | 0 | 0.5008 |
| har | 40% | random | 0.398438 | 0.398438 | 0 | 0.257017 |
| har | 40% | jar_full | 0.398438 | 0.398438 | 0 | 0.290465 |
| har | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0 | 0.284121 |
| metro_traffic | 20% | random | 0.2 | 0.2 | 0.0684952 | 0.0743045 |
| metro_traffic | 20% | jar_full | 0.2 | 0.2 | 0.798611 | 0.179968 |
| metro_traffic | 20% | jar_full_complementary | 0.2 | 0.2 | 0.968199 | 0.23669 |
| metro_traffic | 40% | random | 0.4 | 0.4 | 0.0722269 | 0.0712651 |
| metro_traffic | 40% | jar_full | 0.4 | 0.4 | 0.713452 | 0.098334 |
| metro_traffic | 40% | jar_full_complementary | 0.4 | 0.4 | 0.962798 | 0.0981918 |
| movement_rss | 20% | random | 0.188235 | 0.188235 | 0 | 0.330464 |
| movement_rss | 20% | jar_full | 0.188235 | 0.188235 | 0 | 0.327824 |
| movement_rss | 20% | jar_full_complementary | 0.188235 | 0.188235 | 0 | 0.329316 |
| movement_rss | 40% | random | 0.391176 | 0.391176 | 0 | 0.274384 |
| movement_rss | 40% | jar_full | 0.391176 | 0.391176 | 0 | 0.29345 |
| movement_rss | 40% | jar_full_complementary | 0.391176 | 0.391176 | 0 | 0.304673 |
| occupancy_detection | 20% | random | 0.199219 | 0.199219 | 0.0527344 | 0.0701653 |
| occupancy_detection | 20% | jar_full | 0.199219 | 0.199219 | 0.275391 | 0.133843 |
| occupancy_detection | 20% | jar_full_complementary | 0.199219 | 0.199219 | 0.302734 | 0.121924 |
| occupancy_detection | 40% | random | 0.398438 | 0.398438 | 0.0761719 | 0.0651192 |
| occupancy_detection | 40% | jar_full | 0.398438 | 0.398438 | 0.330078 | 0.0980392 |
| occupancy_detection | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0.251953 | 0.0774342 |
| room_occupancy | 20% | random | 0.2 | 0.2 | 0.359375 | 0.0779622 |
| room_occupancy | 20% | jar_full | 0.2 | 0.2 | 0.9375 | 0.152995 |
| room_occupancy | 20% | jar_full_complementary | 0.2 | 0.2 | 0.640625 | 0.147895 |
| room_occupancy | 40% | random | 0.4 | 0.4 | 0.429688 | 0.0726997 |
| room_occupancy | 40% | jar_full | 0.4 | 0.4 | 1 | 0.100722 |
| room_occupancy | 40% | jar_full_complementary | 0.4 | 0.4 | 0.9375 | 0.0901693 |
| seoul_bike | 20% | random | 0.199735 | 0.199735 | 0.0848214 | 0.0672668 |
| seoul_bike | 20% | jar_full | 0.199735 | 0.199735 | 0.6875 | 0.225001 |
| seoul_bike | 20% | jar_full_complementary | 0.199735 | 0.199735 | 0.497024 | 0.102046 |
| seoul_bike | 40% | random | 0.399471 | 0.399471 | 0.125 | 0.0660634 |
| seoul_bike | 40% | jar_full | 0.399471 | 0.399471 | 0.644345 | 0.10189 |
| seoul_bike | 40% | jar_full_complementary | 0.399471 | 0.399471 | 0.574405 | 0.0760534 |
| tetouan_power | 20% | random | 0.199653 | 0.199653 | 0.0798611 | 0.0649244 |
| tetouan_power | 20% | jar_full | 0.199653 | 0.199653 | 0.625 | 0.168516 |
| tetouan_power | 20% | jar_full_complementary | 0.199653 | 0.199653 | 0.588542 | 0.122297 |
| tetouan_power | 40% | random | 0.399306 | 0.399306 | 0.123264 | 0.0638374 |
| tetouan_power | 40% | jar_full | 0.399306 | 0.399306 | 0.623264 | 0.0933743 |
| tetouan_power | 40% | jar_full_complementary | 0.399306 | 0.399306 | 0.546875 | 0.0779371 |

## 缺失、失败与面板排除

排除的源记录-预算组合：0。完整主表条件于这些结果可用；故障原因和原始已完成证据保留，不能据此挑选有利源记录。

| 数据集 | 源记录 | 预算 | 不完整策略×种子 / 计划 |
|---|---|---:|---:|

| 数据集 | 源记录 | 种子 | 预算 | 策略 | 状态 | 原因 |
|---|---|---:|---:|---|---|---|
