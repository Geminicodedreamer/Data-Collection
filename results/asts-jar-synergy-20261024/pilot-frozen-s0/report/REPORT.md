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
| har | 40% | random | 2/2 | 2 | 4 | 0.242661 | 0.403385 | 7.28519 | 0.512389 | 51 |
| har | 40% | jar_full | 2/2 | 2 | 4 | 0.247343 | 0.411167 | 5.7739 | 0.477068 | 51 |
| har | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.238379 | 0.396267 | 5.93736 | 0.508985 | 51 |
| har | 40% | asts_jar | 2/2 | 2 | 4 | 0.229625 | 0.381714 | 7.59845 | 0.548188 | 51 |
| har | 40% | asts_jar_planned | 2/2 | 2 | 4 | 0.240397 | 0.399621 | 6.84026 | 0.57338 | 51 |
| har | 40% | asts_jar_feedback | 2/2 | 2 | 4 | 0.223114 | 0.370891 | 7.45425 | 0.53085 | 51 |
| har | 40% | asts_jar_feedback_planned | 2/2 | 2 | 4 | 0.242014 | 0.402309 | 7.83036 | 0.553455 | 51 |
| har | 40% | asts_jar_feedback_complementary | 2/2 | 2 | 4 | 0.22312 | 0.370901 | 5.69598 | 0.469006 | 51 |
| metro_traffic | 40% | random | 2/2 | 2 | 4 | 0.11668 | 0.194467 | 10058.7 | 0.271677 | 329 |
| metro_traffic | 40% | jar_full | 2/2 | 2 | 4 | 0.128864 | 0.214773 | 15211 | 0.354259 | 329 |
| metro_traffic | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.227563 | 0.379272 | 6.20576 | 0.501151 | 329 |
| metro_traffic | 40% | asts_jar | 2/2 | 2 | 4 | 0.0883528 | 0.147255 | 13693 | 0.14388 | 329 |
| metro_traffic | 40% | asts_jar_planned | 2/2 | 2 | 4 | 0.104743 | 0.174572 | 11702.1 | 0.229912 | 329 |
| metro_traffic | 40% | asts_jar_feedback | 2/2 | 2 | 4 | 0.0624072 | 0.104012 | 19703.4 | 0.120745 | 329 |
| metro_traffic | 40% | asts_jar_feedback_planned | 2/2 | 2 | 4 | 0.117016 | 0.195027 | 12606.4 | 0.257561 | 329 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 2/2 | 2 | 4 | 0.121653 | 0.202754 | 13746.1 | 0.353621 | 329 |
| movement_rss | 40% | random | 2/2 | 1 | 4 | 0.259388 | 0.426033 | 2.29294 | 0.375597 | 17.5 |
| movement_rss | 40% | jar_full | 2/2 | 1 | 4 | 0.250952 | 0.41245 | 1.95356 | 0.346687 | 17.5 |
| movement_rss | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.244208 | 0.401226 | 1.87595 | 0.329523 | 17.5 |
| movement_rss | 40% | asts_jar | 2/2 | 1 | 4 | 0.297479 | 0.490033 | 2.71288 | 0.482414 | 17.5 |
| movement_rss | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.245077 | 0.402756 | 1.90498 | 0.34584 | 17.5 |
| movement_rss | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.287112 | 0.472781 | 2.55799 | 0.456691 | 17.5 |
| movement_rss | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.245869 | 0.403973 | 1.83492 | 0.332677 | 17.5 |
| movement_rss | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.247465 | 0.406454 | 1.88484 | 0.325236 | 17.5 |
| occupancy_detection | 40% | random | 2/2 | 1 | 4 | 0.0260212 | 0.043256 | 4.54684 | 0.0482447 | 204 |
| occupancy_detection | 40% | jar_full | 2/2 | 1 | 4 | 0.0499698 | 0.0830668 | 8.71903 | 0.110554 | 204 |
| occupancy_detection | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.0304238 | 0.0505746 | 5.0428 | 0.0517972 | 204 |
| occupancy_detection | 40% | asts_jar | 2/2 | 1 | 4 | 0.0232452 | 0.0386413 | 4.25095 | 0.040771 | 204 |
| occupancy_detection | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.0240714 | 0.0400149 | 4.64148 | 0.0427474 | 204 |
| occupancy_detection | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.0241788 | 0.0401933 | 6.21755 | 0.0463992 | 204 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.0242839 | 0.040368 | 4.36113 | 0.0378994 | 204 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.0244577 | 0.040657 | 4.51509 | 0.0392696 | 204 |
| room_occupancy | 40% | random | 2/2 | 1 | 4 | 0.0353445 | 0.0589074 | 41845.7 | 0.0588261 | 120 |
| room_occupancy | 40% | jar_full | 2/2 | 1 | 4 | 0.132965 | 0.221608 | 3716.91 | 0.405023 | 120 |
| room_occupancy | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.133323 | 0.222205 | 18133.2 | 0.412574 | 120 |
| room_occupancy | 40% | asts_jar | 2/2 | 1 | 4 | 0.0364314 | 0.060719 | 32871.1 | 0.0566043 | 120 |
| room_occupancy | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.0385715 | 0.0642858 | 44855.4 | 0.0616246 | 120 |
| room_occupancy | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.0361896 | 0.060316 | 36950.8 | 0.064476 | 120 |
| room_occupancy | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.0332436 | 0.055406 | 30052.7 | 0.0541713 | 120 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.036123 | 0.060205 | 30454.8 | 0.0605359 | 120 |
| seoul_bike | 40% | random | 2/2 | 2 | 4 | 0.148145 | 0.24669 | 2.14382 | 0.244589 | 604 |
| seoul_bike | 40% | jar_full | 2/2 | 2 | 4 | 0.292552 | 0.487156 | 4.0554 | 0.709052 | 604 |
| seoul_bike | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.161978 | 0.269726 | 2.2295 | 0.299102 | 604 |
| seoul_bike | 40% | asts_jar | 2/2 | 2 | 4 | 0.136779 | 0.227765 | 2.67616 | 0.185737 | 604 |
| seoul_bike | 40% | asts_jar_planned | 2/2 | 2 | 4 | 0.14945 | 0.248865 | 2.32869 | 0.241362 | 604 |
| seoul_bike | 40% | asts_jar_feedback | 2/2 | 2 | 4 | 0.271256 | 0.451694 | 5.5855 | 0.457342 | 604 |
| seoul_bike | 40% | asts_jar_feedback_planned | 2/2 | 2 | 4 | 0.160346 | 0.267008 | 2.18009 | 0.265101 | 604 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 2/2 | 2 | 4 | 0.173418 | 0.288775 | 2.3405 | 0.276492 | 604 |
| tetouan_power | 40% | random | 2/2 | 1 | 4 | 0.0840795 | 0.139971 | 7.30346 | 0.123108 | 460 |
| tetouan_power | 40% | jar_full | 2/2 | 1 | 4 | 0.150922 | 0.251245 | 15.1193 | 0.298418 | 460 |
| tetouan_power | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.120242 | 0.200172 | 11.1563 | 0.19252 | 460 |
| tetouan_power | 40% | asts_jar | 2/2 | 1 | 4 | 0.0753695 | 0.125471 | 5.98555 | 0.1001 | 460 |
| tetouan_power | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.0860896 | 0.143317 | 6.35934 | 0.131536 | 460 |
| tetouan_power | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.0974472 | 0.162224 | 9.04131 | 0.149257 | 460 |
| tetouan_power | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.0915603 | 0.152424 | 7.14798 | 0.157275 | 460 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.0934325 | 0.155541 | 8.71955 | 0.156456 | 460 |

## 相对 Random 的配对差值

差值 = 策略 − Random；负误差差值表示策略更好。胜/平/负按源记录内选择种子平均后判断，不是按单个选择种子计票。数值平局容差为 1e-10 + 1e-8 × 两个值绝对值的较大者。

| 数据集 | 预算 | 策略 | 指标 | 配对源数 | 平均差值 | 胜/平/负 |
|---|---:|---|---|---:|---:|---:|
| har | 40% | jar_full | fixed_nmae | 2 | 0.0046817 | 0/0/2 |
| har | 40% | jar_full | remaining_nmae | 2 | 0.00778257 | 0/0/2 |
| har | 40% | jar_full | rho | 2 | -1.51129 | 1/0/1 |
| har | 40% | jar_full | max_group_loss | 2 | -0.0353204 | 1/0/1 |
| har | 40% | jar_full_complementary | fixed_nmae | 2 | -0.00428189 | 1/0/1 |
| har | 40% | jar_full_complementary | remaining_nmae | 2 | -0.00711795 | 1/0/1 |
| har | 40% | jar_full_complementary | rho | 2 | -1.34783 | 2/0/0 |
| har | 40% | jar_full_complementary | max_group_loss | 2 | -0.00340387 | 1/0/1 |
| har | 40% | asts_jar | fixed_nmae | 2 | -0.0130364 | 2/0/0 |
| har | 40% | asts_jar | remaining_nmae | 2 | -0.0216709 | 2/0/0 |
| har | 40% | asts_jar | rho | 2 | 0.313261 | 1/0/1 |
| har | 40% | asts_jar | max_group_loss | 2 | 0.0357994 | 1/0/1 |
| har | 40% | asts_jar_planned | fixed_nmae | 2 | -0.0022641 | 1/0/1 |
| har | 40% | asts_jar_planned | remaining_nmae | 2 | -0.00376369 | 1/0/1 |
| har | 40% | asts_jar_planned | rho | 2 | -0.444935 | 2/0/0 |
| har | 40% | asts_jar_planned | max_group_loss | 2 | 0.0609919 | 0/0/2 |
| har | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.019547 | 2/0/0 |
| har | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.0324937 | 2/0/0 |
| har | 40% | asts_jar_feedback | rho | 2 | 0.169058 | 1/0/1 |
| har | 40% | asts_jar_feedback | max_group_loss | 2 | 0.0184612 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.000647238 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.00107593 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | rho | 2 | 0.545167 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.0410661 | 0/0/2 |
| har | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.019541 | 1/0/1 |
| har | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.0324838 | 1/0/1 |
| har | 40% | asts_jar_feedback_complementary | rho | 2 | -1.58922 | 2/0/0 |
| har | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | -0.0433826 | 1/0/1 |
| metro_traffic | 40% | jar_full | fixed_nmae | 2 | 0.0121836 | 1/0/1 |
| metro_traffic | 40% | jar_full | remaining_nmae | 2 | 0.020306 | 1/0/1 |
| metro_traffic | 40% | jar_full | rho | 2 | 5152.36 | 0/0/2 |
| metro_traffic | 40% | jar_full | max_group_loss | 2 | 0.0825814 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | fixed_nmae | 2 | 0.110883 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | remaining_nmae | 2 | 0.184805 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | rho | 2 | -10052.5 | 2/0/0 |
| metro_traffic | 40% | jar_full_complementary | max_group_loss | 2 | 0.229473 | 0/0/2 |
| metro_traffic | 40% | asts_jar | fixed_nmae | 2 | -0.0283274 | 2/0/0 |
| metro_traffic | 40% | asts_jar | remaining_nmae | 2 | -0.0472123 | 2/0/0 |
| metro_traffic | 40% | asts_jar | rho | 2 | 3634.36 | 0/0/2 |
| metro_traffic | 40% | asts_jar | max_group_loss | 2 | -0.127797 | 2/0/0 |
| metro_traffic | 40% | asts_jar_planned | fixed_nmae | 2 | -0.0119369 | 1/0/1 |
| metro_traffic | 40% | asts_jar_planned | remaining_nmae | 2 | -0.0198949 | 1/0/1 |
| metro_traffic | 40% | asts_jar_planned | rho | 2 | 1643.47 | 0/0/2 |
| metro_traffic | 40% | asts_jar_planned | max_group_loss | 2 | -0.0417656 | 1/0/1 |
| metro_traffic | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.054273 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.090455 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback | rho | 2 | 9644.77 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback | max_group_loss | 2 | -0.150932 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | 0.000335826 | 1/0/1 |
| metro_traffic | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | 0.00055971 | 1/0/1 |
| metro_traffic | 40% | asts_jar_feedback_planned | rho | 2 | 2547.7 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.0141165 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | 0.00497253 | 1/0/1 |
| metro_traffic | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | 0.00828756 | 1/0/1 |
| metro_traffic | 40% | asts_jar_feedback_complementary | rho | 2 | 3687.39 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.0819441 | 0/0/2 |
| movement_rss | 40% | jar_full | fixed_nmae | 2 | -0.00843611 | 1/0/1 |
| movement_rss | 40% | jar_full | remaining_nmae | 2 | -0.0135829 | 1/0/1 |
| movement_rss | 40% | jar_full | rho | 2 | -0.339383 | 2/0/0 |
| movement_rss | 40% | jar_full | max_group_loss | 2 | -0.0289101 | 1/0/1 |
| movement_rss | 40% | jar_full_complementary | fixed_nmae | 2 | -0.0151799 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | remaining_nmae | 2 | -0.0248077 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | rho | 2 | -0.416992 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | max_group_loss | 2 | -0.0460736 | 2/0/0 |
| movement_rss | 40% | asts_jar | fixed_nmae | 2 | 0.0380914 | 1/0/1 |
| movement_rss | 40% | asts_jar | remaining_nmae | 2 | 0.0639991 | 1/0/1 |
| movement_rss | 40% | asts_jar | rho | 2 | 0.419936 | 1/0/1 |
| movement_rss | 40% | asts_jar | max_group_loss | 2 | 0.106817 | 1/0/1 |
| movement_rss | 40% | asts_jar_planned | fixed_nmae | 2 | -0.0143109 | 2/0/0 |
| movement_rss | 40% | asts_jar_planned | remaining_nmae | 2 | -0.0232771 | 2/0/0 |
| movement_rss | 40% | asts_jar_planned | rho | 2 | -0.387968 | 1/0/1 |
| movement_rss | 40% | asts_jar_planned | max_group_loss | 2 | -0.0297571 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.0277243 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.0467475 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | rho | 2 | 0.265041 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | max_group_loss | 2 | 0.0810944 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.0135194 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.02206 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | rho | 2 | -0.458024 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.0429198 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.0119232 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.0195798 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | rho | 2 | -0.4081 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | -0.0503606 | 2/0/0 |
| occupancy_detection | 40% | jar_full | fixed_nmae | 2 | 0.0239487 | 0/0/2 |
| occupancy_detection | 40% | jar_full | remaining_nmae | 2 | 0.0398108 | 0/0/2 |
| occupancy_detection | 40% | jar_full | rho | 2 | 4.17219 | 0/0/2 |
| occupancy_detection | 40% | jar_full | max_group_loss | 2 | 0.062309 | 0/0/2 |
| occupancy_detection | 40% | jar_full_complementary | fixed_nmae | 2 | 0.00440262 | 1/0/1 |
| occupancy_detection | 40% | jar_full_complementary | remaining_nmae | 2 | 0.00731863 | 1/0/1 |
| occupancy_detection | 40% | jar_full_complementary | rho | 2 | 0.495961 | 1/0/1 |
| occupancy_detection | 40% | jar_full_complementary | max_group_loss | 2 | 0.00355254 | 1/0/1 |
| occupancy_detection | 40% | asts_jar | fixed_nmae | 2 | -0.00277601 | 2/0/0 |
| occupancy_detection | 40% | asts_jar | remaining_nmae | 2 | -0.00461467 | 2/0/0 |
| occupancy_detection | 40% | asts_jar | rho | 2 | -0.295888 | 1/0/1 |
| occupancy_detection | 40% | asts_jar | max_group_loss | 2 | -0.0074737 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | fixed_nmae | 2 | -0.00194975 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | remaining_nmae | 2 | -0.00324115 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | rho | 2 | 0.0946397 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | max_group_loss | 2 | -0.00549729 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.00184242 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.00306273 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | rho | 2 | 1.67072 | 0/0/2 |
| occupancy_detection | 40% | asts_jar_feedback | max_group_loss | 2 | -0.00184549 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.0017373 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.00288798 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | rho | 2 | -0.185704 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.0103452 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.00156348 | 2/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.00259903 | 2/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | rho | 2 | -0.0317497 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | -0.00897502 | 2/0/0 |
| room_occupancy | 40% | jar_full | fixed_nmae | 2 | 0.0976204 | 0/0/2 |
| room_occupancy | 40% | jar_full | remaining_nmae | 2 | 0.162701 | 0/0/2 |
| room_occupancy | 40% | jar_full | rho | 2 | -38128.8 | 2/0/0 |
| room_occupancy | 40% | jar_full | max_group_loss | 2 | 0.346197 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0979785 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | remaining_nmae | 2 | 0.163297 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | rho | 2 | -23712.5 | 2/0/0 |
| room_occupancy | 40% | jar_full_complementary | max_group_loss | 2 | 0.353748 | 0/0/2 |
| room_occupancy | 40% | asts_jar | fixed_nmae | 2 | 0.00108692 | 1/0/1 |
| room_occupancy | 40% | asts_jar | remaining_nmae | 2 | 0.00181154 | 1/0/1 |
| room_occupancy | 40% | asts_jar | rho | 2 | -8974.62 | 1/0/1 |
| room_occupancy | 40% | asts_jar | max_group_loss | 2 | -0.00222178 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | fixed_nmae | 2 | 0.00322703 | 0/0/2 |
| room_occupancy | 40% | asts_jar_planned | remaining_nmae | 2 | 0.00537838 | 0/0/2 |
| room_occupancy | 40% | asts_jar_planned | rho | 2 | 3009.71 | 0/0/2 |
| room_occupancy | 40% | asts_jar_planned | max_group_loss | 2 | 0.00279859 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.000845113 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.00140852 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback | rho | 2 | -4894.9 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback | max_group_loss | 2 | 0.00564999 | 0/0/2 |
| room_occupancy | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.00210086 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.00350144 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback_planned | rho | 2 | -11793 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.00465477 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | 0.000778506 | 0/0/2 |
| room_occupancy | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | 0.00129751 | 0/0/2 |
| room_occupancy | 40% | asts_jar_feedback_complementary | rho | 2 | -11390.9 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.00170986 | 1/0/1 |
| seoul_bike | 40% | jar_full | fixed_nmae | 2 | 0.144407 | 0/0/2 |
| seoul_bike | 40% | jar_full | remaining_nmae | 2 | 0.240466 | 0/0/2 |
| seoul_bike | 40% | jar_full | rho | 2 | 1.91158 | 0/0/2 |
| seoul_bike | 40% | jar_full | max_group_loss | 2 | 0.464463 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0138338 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0230361 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | rho | 2 | 0.0856723 | 1/0/1 |
| seoul_bike | 40% | jar_full_complementary | max_group_loss | 2 | 0.0545138 | 0/0/2 |
| seoul_bike | 40% | asts_jar | fixed_nmae | 2 | -0.011365 | 2/0/0 |
| seoul_bike | 40% | asts_jar | remaining_nmae | 2 | -0.018925 | 2/0/0 |
| seoul_bike | 40% | asts_jar | rho | 2 | 0.532334 | 0/0/2 |
| seoul_bike | 40% | asts_jar | max_group_loss | 2 | -0.0588518 | 2/0/0 |
| seoul_bike | 40% | asts_jar_planned | fixed_nmae | 2 | 0.00130598 | 1/0/1 |
| seoul_bike | 40% | asts_jar_planned | remaining_nmae | 2 | 0.00217472 | 1/0/1 |
| seoul_bike | 40% | asts_jar_planned | rho | 2 | 0.184866 | 0/0/2 |
| seoul_bike | 40% | asts_jar_planned | max_group_loss | 2 | -0.00322675 | 1/0/1 |
| seoul_bike | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.123111 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.205004 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | rho | 2 | 3.44168 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | max_group_loss | 2 | 0.212754 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | 0.0122015 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | 0.0203179 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_planned | rho | 2 | 0.036269 | 1/0/1 |
| seoul_bike | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.0205126 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | 0.0252735 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | 0.0420855 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | rho | 2 | 0.196675 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.0319035 | 0/0/2 |
| tetouan_power | 40% | jar_full | fixed_nmae | 2 | 0.0668421 | 0/0/2 |
| tetouan_power | 40% | jar_full | remaining_nmae | 2 | 0.111275 | 0/0/2 |
| tetouan_power | 40% | jar_full | rho | 2 | 7.81581 | 0/0/2 |
| tetouan_power | 40% | jar_full | max_group_loss | 2 | 0.17531 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0361626 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0602013 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | rho | 2 | 3.85289 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | max_group_loss | 2 | 0.069412 | 0/0/2 |
| tetouan_power | 40% | asts_jar | fixed_nmae | 2 | -0.00871005 | 2/0/0 |
| tetouan_power | 40% | asts_jar | remaining_nmae | 2 | -0.0145 | 2/0/0 |
| tetouan_power | 40% | asts_jar | rho | 2 | -1.31791 | 2/0/0 |
| tetouan_power | 40% | asts_jar | max_group_loss | 2 | -0.0230073 | 2/0/0 |
| tetouan_power | 40% | asts_jar_planned | fixed_nmae | 2 | 0.00201005 | 0/0/2 |
| tetouan_power | 40% | asts_jar_planned | remaining_nmae | 2 | 0.00334621 | 0/0/2 |
| tetouan_power | 40% | asts_jar_planned | rho | 2 | -0.944116 | 2/0/0 |
| tetouan_power | 40% | asts_jar_planned | max_group_loss | 2 | 0.00842857 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.0133676 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.0222536 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | rho | 2 | 1.73785 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | max_group_loss | 2 | 0.026149 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | 0.0074808 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | 0.0124536 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | rho | 2 | -0.155481 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.0341674 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | 0.00935294 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | 0.0155702 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback_complementary | rho | 2 | 1.4161 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.0333485 | 0/0/2 |

## 购买本身与重建更新的贡献

逐次购买的精确分解：初始 NMAE − 最终 NMAE = 新购位置的旧误差移除量 + 仍未购位置的误差改善量。两项使用同一个全表分母，并沿轨迹求和。前者是实测值回填直接消除的误差，后者可为负，表示重建更新损害了尚未购买部分。它们描述当前解码器下的实际轨迹；不能单独证明过拟合或因果机制。

| 数据集 | 预算 | 策略 | 初始 NMAE | 直接消除 | 未购部分改善 | 总改善 | 直接消除差值 vs Random | 未购改善差值 vs Random |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| har | 40% | random | 0.624081 | 0.200878 | 0.180542 | 0.381419 | — | — |
| har | 40% | jar_full | 0.624081 | 0.219817 | 0.156921 | 0.376738 | 0.0189391 | -0.0236208 |
| har | 40% | jar_full_complementary | 0.624081 | 0.225852 | 0.15985 | 0.385701 | 0.0249739 | -0.020692 |
| har | 40% | asts_jar | 0.624081 | 0.209227 | 0.185229 | 0.394456 | 0.00834871 | 0.0046877 |
| har | 40% | asts_jar_planned | 0.624081 | 0.1939 | 0.189783 | 0.383684 | -0.00697778 | 0.00924188 |
| har | 40% | asts_jar_feedback | 0.624081 | 0.203362 | 0.197605 | 0.400966 | 0.0024836 | 0.0170634 |
| har | 40% | asts_jar_feedback_planned | 0.624081 | 0.193788 | 0.188279 | 0.382067 | -0.00708974 | 0.00773698 |
| har | 40% | asts_jar_feedback_complementary | 0.624081 | 0.197639 | 0.203321 | 0.400961 | -0.00323882 | 0.0227799 |
| metro_traffic | 40% | random | 0.532281 | 0.125945 | 0.289655 | 0.4156 | — | — |
| metro_traffic | 40% | jar_full | 0.532281 | 0.191584 | 0.211832 | 0.403417 | 0.0656393 | -0.0778229 |
| metro_traffic | 40% | jar_full_complementary | 0.532281 | 0.0854829 | 0.219235 | 0.304718 | -0.0404622 | -0.0704205 |
| metro_traffic | 40% | asts_jar | 0.532281 | 0.206217 | 0.237711 | 0.443928 | 0.0802719 | -0.0519445 |
| metro_traffic | 40% | asts_jar_planned | 0.532281 | 0.156572 | 0.270966 | 0.427537 | 0.0306267 | -0.0186897 |
| metro_traffic | 40% | asts_jar_feedback | 0.532281 | 0.263582 | 0.206291 | 0.469873 | 0.137637 | -0.0833637 |
| metro_traffic | 40% | asts_jar_feedback_planned | 0.532281 | 0.169023 | 0.246241 | 0.415265 | 0.0430782 | -0.0434141 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 0.532281 | 0.137638 | 0.272989 | 0.410628 | 0.0116932 | -0.0166658 |
| movement_rss | 40% | random | 0.714599 | 0.192004 | 0.263207 | 0.455211 | — | — |
| movement_rss | 40% | jar_full | 0.714599 | 0.212666 | 0.250981 | 0.463647 | 0.020662 | -0.0122259 |
| movement_rss | 40% | jar_full_complementary | 0.714599 | 0.232088 | 0.238303 | 0.470391 | 0.0400846 | -0.0249046 |
| movement_rss | 40% | asts_jar | 0.714599 | 0.204012 | 0.213108 | 0.41712 | 0.012008 | -0.0500994 |
| movement_rss | 40% | asts_jar_planned | 0.714599 | 0.199651 | 0.269871 | 0.469522 | 0.0076469 | 0.006664 |
| movement_rss | 40% | asts_jar_feedback | 0.714599 | 0.21239 | 0.215097 | 0.427487 | 0.0203862 | -0.0481104 |
| movement_rss | 40% | asts_jar_feedback_planned | 0.714599 | 0.199392 | 0.269339 | 0.46873 | 0.00738816 | 0.00613122 |
| movement_rss | 40% | asts_jar_feedback_complementary | 0.714599 | 0.196194 | 0.27094 | 0.467134 | 0.00419056 | 0.00773262 |
| occupancy_detection | 40% | random | 0.805385 | 0.0953392 | 0.684024 | 0.779364 | — | — |
| occupancy_detection | 40% | jar_full | 0.805385 | 0.125456 | 0.629959 | 0.755415 | 0.0301165 | -0.0540651 |
| occupancy_detection | 40% | jar_full_complementary | 0.805385 | 0.101797 | 0.673164 | 0.774961 | 0.006458 | -0.0108606 |
| occupancy_detection | 40% | asts_jar | 0.805385 | 0.116619 | 0.66552 | 0.78214 | 0.0212802 | -0.0185042 |
| occupancy_detection | 40% | asts_jar_planned | 0.805385 | 0.110978 | 0.670335 | 0.781313 | 0.0156391 | -0.0136894 |
| occupancy_detection | 40% | asts_jar_feedback | 0.805385 | 0.162639 | 0.618567 | 0.781206 | 0.0673 | -0.0654575 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 0.805385 | 0.157661 | 0.62344 | 0.781101 | 0.0623217 | -0.0605844 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 0.805385 | 0.111983 | 0.668944 | 0.780927 | 0.0166435 | -0.01508 |
| room_occupancy | 40% | random | 0.663559 | 0.0974627 | 0.530752 | 0.628215 | — | — |
| room_occupancy | 40% | jar_full | 0.663559 | 0.129461 | 0.401134 | 0.530594 | 0.0319978 | -0.129618 |
| room_occupancy | 40% | jar_full_complementary | 0.663559 | 0.0574489 | 0.472787 | 0.530236 | -0.0400138 | -0.0579646 |
| room_occupancy | 40% | asts_jar | 0.663559 | 0.137692 | 0.489435 | 0.627128 | 0.0402298 | -0.0413167 |
| room_occupancy | 40% | asts_jar_planned | 0.663559 | 0.103196 | 0.521792 | 0.624988 | 0.00573304 | -0.00896007 |
| room_occupancy | 40% | asts_jar_feedback | 0.663559 | 0.127044 | 0.500326 | 0.62737 | 0.0295809 | -0.0304261 |
| room_occupancy | 40% | asts_jar_feedback_planned | 0.663559 | 0.115012 | 0.515304 | 0.630316 | 0.0175492 | -0.0154483 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 0.663559 | 0.0740424 | 0.553394 | 0.627436 | -0.0234203 | 0.0226418 |
| seoul_bike | 40% | random | 0.710061 | 0.157723 | 0.404194 | 0.561917 | — | — |
| seoul_bike | 40% | jar_full | 0.710061 | 0.223848 | 0.193662 | 0.41751 | 0.0661252 | -0.210532 |
| seoul_bike | 40% | jar_full_complementary | 0.710061 | 0.185977 | 0.362106 | 0.548083 | 0.0282543 | -0.0420882 |
| seoul_bike | 40% | asts_jar | 0.710061 | 0.218343 | 0.354938 | 0.573282 | 0.0606208 | -0.0492558 |
| seoul_bike | 40% | asts_jar_planned | 0.710061 | 0.17843 | 0.382181 | 0.560611 | 0.020707 | -0.022013 |
| seoul_bike | 40% | asts_jar_feedback | 0.710061 | 0.194632 | 0.244173 | 0.438806 | 0.0369096 | -0.160021 |
| seoul_bike | 40% | asts_jar_feedback_planned | 0.710061 | 0.166196 | 0.383519 | 0.549715 | 0.00847312 | -0.0206746 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 0.710061 | 0.154808 | 0.381835 | 0.536643 | -0.00291494 | -0.0223586 |
| tetouan_power | 40% | random | 0.522301 | 0.107315 | 0.330906 | 0.438221 | — | — |
| tetouan_power | 40% | jar_full | 0.522301 | 0.193667 | 0.177712 | 0.371379 | 0.086352 | -0.153194 |
| tetouan_power | 40% | jar_full_complementary | 0.522301 | 0.187376 | 0.214682 | 0.402059 | 0.0800611 | -0.116224 |
| tetouan_power | 40% | asts_jar | 0.522301 | 0.16534 | 0.281591 | 0.446931 | 0.0580253 | -0.0493152 |
| tetouan_power | 40% | asts_jar_planned | 0.522301 | 0.126161 | 0.31005 | 0.436211 | 0.0188462 | -0.0208563 |
| tetouan_power | 40% | asts_jar_feedback | 0.522301 | 0.174389 | 0.250464 | 0.424854 | 0.067074 | -0.0804416 |
| tetouan_power | 40% | asts_jar_feedback_planned | 0.522301 | 0.139342 | 0.291399 | 0.43074 | 0.0320265 | -0.0395073 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 0.522301 | 0.103742 | 0.325126 | 0.428868 | -0.00357281 | -0.00578014 |

## 缺失模式与覆盖

列覆盖差是各列已购比例的最大值减最小值；空间 HHI 是按归一化坐标划为 4×4 格后，各格已购单元占比的平方和（空集为零）。它们用于描述购买是否集中，没有普适的最佳值。按组覆盖比例保存在 source_means.csv/summary.json。

| 数据集 | 预算 | 策略 | 已购条目比例 | 已购单元比例 | 列覆盖差 | 空间 HHI |
|---|---:|---|---:|---:|---:|---:|
| har | 40% | random | 0.398438 | 0.398438 | 0 | 0.257017 |
| har | 40% | jar_full | 0.398438 | 0.398438 | 0 | 0.290465 |
| har | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0 | 0.284121 |
| har | 40% | asts_jar | 0.398438 | 0.398438 | 0 | 0.254902 |
| har | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0 | 0.255863 |
| har | 40% | asts_jar_feedback | 0.398438 | 0.398438 | 0 | 0.251057 |
| har | 40% | asts_jar_feedback_planned | 0.398438 | 0.398438 | 0 | 0.288351 |
| har | 40% | asts_jar_feedback_complementary | 0.398438 | 0.398438 | 0 | 0.25644 |
| metro_traffic | 40% | random | 0.4 | 0.4 | 0.0722269 | 0.0712651 |
| metro_traffic | 40% | jar_full | 0.4 | 0.4 | 0.713452 | 0.098334 |
| metro_traffic | 40% | jar_full_complementary | 0.4 | 0.4 | 0.962798 | 0.0981918 |
| metro_traffic | 40% | asts_jar | 0.4 | 0.4 | 0.432564 | 0.101214 |
| metro_traffic | 40% | asts_jar_planned | 0.4 | 0.4 | 0.233826 | 0.0985146 |
| metro_traffic | 40% | asts_jar_feedback | 0.4 | 0.4 | 1 | 0.192394 |
| metro_traffic | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0.329034 | 0.115599 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0.540179 | 0.121379 |
| movement_rss | 40% | random | 0.391176 | 0.391176 | 0 | 0.274384 |
| movement_rss | 40% | jar_full | 0.391176 | 0.391176 | 0 | 0.29345 |
| movement_rss | 40% | jar_full_complementary | 0.391176 | 0.391176 | 0 | 0.304673 |
| movement_rss | 40% | asts_jar | 0.391176 | 0.391176 | 0 | 0.419862 |
| movement_rss | 40% | asts_jar_planned | 0.391176 | 0.391176 | 0 | 0.28988 |
| movement_rss | 40% | asts_jar_feedback | 0.391176 | 0.391176 | 0 | 0.431696 |
| movement_rss | 40% | asts_jar_feedback_planned | 0.391176 | 0.391176 | 0 | 0.3004 |
| movement_rss | 40% | asts_jar_feedback_complementary | 0.391176 | 0.391176 | 0 | 0.308053 |
| occupancy_detection | 40% | random | 0.398438 | 0.398438 | 0.0761719 | 0.0651192 |
| occupancy_detection | 40% | jar_full | 0.398438 | 0.398438 | 0.330078 | 0.0980392 |
| occupancy_detection | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0.251953 | 0.0774342 |
| occupancy_detection | 40% | asts_jar | 0.398438 | 0.398438 | 0.1875 | 0.0643983 |
| occupancy_detection | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0.121094 | 0.0774221 |
| occupancy_detection | 40% | asts_jar_feedback | 0.398438 | 0.398438 | 0.78125 | 0.101307 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 0.398438 | 0.398438 | 0.189453 | 0.0758242 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 0.398438 | 0.398438 | 0.240234 | 0.0717993 |
| room_occupancy | 40% | random | 0.4 | 0.4 | 0.429688 | 0.0726997 |
| room_occupancy | 40% | jar_full | 0.4 | 0.4 | 1 | 0.100722 |
| room_occupancy | 40% | jar_full_complementary | 0.4 | 0.4 | 0.9375 | 0.0901693 |
| room_occupancy | 40% | asts_jar | 0.4 | 0.4 | 0.65625 | 0.0701497 |
| room_occupancy | 40% | asts_jar_planned | 0.4 | 0.4 | 0.59375 | 0.0782878 |
| room_occupancy | 40% | asts_jar_feedback | 0.4 | 0.4 | 0.59375 | 0.0773655 |
| room_occupancy | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0.46875 | 0.0753581 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0.445312 | 0.0734592 |
| seoul_bike | 40% | random | 0.399471 | 0.399471 | 0.129464 | 0.0657441 |
| seoul_bike | 40% | jar_full | 0.399471 | 0.399471 | 0.647321 | 0.0983427 |
| seoul_bike | 40% | jar_full_complementary | 0.399471 | 0.399471 | 0.526786 | 0.0768538 |
| seoul_bike | 40% | asts_jar | 0.399471 | 0.399471 | 0.571429 | 0.0662964 |
| seoul_bike | 40% | asts_jar_planned | 0.399471 | 0.399471 | 0.199405 | 0.0683591 |
| seoul_bike | 40% | asts_jar_feedback | 0.399471 | 0.399471 | 1 | 0.069054 |
| seoul_bike | 40% | asts_jar_feedback_planned | 0.399471 | 0.399471 | 0.193452 | 0.0693939 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 0.399471 | 0.399471 | 0.261905 | 0.0704081 |
| tetouan_power | 40% | random | 0.399306 | 0.399306 | 0.123264 | 0.0638374 |
| tetouan_power | 40% | jar_full | 0.399306 | 0.399306 | 0.623264 | 0.0933743 |
| tetouan_power | 40% | jar_full_complementary | 0.399306 | 0.399306 | 0.546875 | 0.0779371 |
| tetouan_power | 40% | asts_jar | 0.399306 | 0.399306 | 0.25 | 0.0643573 |
| tetouan_power | 40% | asts_jar_planned | 0.399306 | 0.399306 | 0.154514 | 0.0694754 |
| tetouan_power | 40% | asts_jar_feedback | 0.399306 | 0.399306 | 0.875 | 0.0742344 |
| tetouan_power | 40% | asts_jar_feedback_planned | 0.399306 | 0.399306 | 0.309028 | 0.0751371 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 0.399306 | 0.399306 | 0.388889 | 0.0758885 |

## 缺失、失败与面板排除

排除的源记录-预算组合：0。完整主表条件于这些结果可用；故障原因和原始已完成证据保留，不能据此挑选有利源记录。

| 数据集 | 源记录 | 预算 | 不完整策略×种子 / 计划 |
|---|---|---:|---:|

| 数据集 | 源记录 | 种子 | 预算 | 策略 | 状态 | 原因 |
|---|---|---:|---:|---|---|---|
