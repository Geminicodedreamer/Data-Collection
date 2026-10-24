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
| har | 40% | random | 2/2 | 2 | 4 | 0.241412 | 0.401308 | 7.22998 | 0.50776 | 51 |
| har | 40% | jar_full | 2/2 | 2 | 4 | 0.258856 | 0.430305 | 6.29937 | 0.523274 | 51 |
| har | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.265065 | 0.440627 | 6.68371 | 0.590055 | 51 |
| har | 40% | asts_jar | 2/2 | 2 | 4 | 0.228202 | 0.379348 | 7.52918 | 0.540894 | 51 |
| har | 40% | asts_jar_planned | 2/2 | 2 | 4 | 0.238803 | 0.396971 | 6.77182 | 0.565476 | 51 |
| har | 40% | asts_jar_feedback | 2/2 | 2 | 4 | 0.222256 | 0.369465 | 7.38484 | 0.526585 | 51 |
| har | 40% | asts_jar_feedback_planned | 2/2 | 2 | 4 | 0.24056 | 0.399892 | 7.73963 | 0.546394 | 51 |
| har | 40% | asts_jar_feedback_complementary | 2/2 | 2 | 4 | 0.227415 | 0.37804 | 6.51252 | 0.510161 | 51 |
| metro_traffic | 40% | random | 2/2 | 2 | 4 | 0.110587 | 0.184311 | 1646.17 | 0.267301 | 329 |
| metro_traffic | 40% | jar_full | 2/2 | 2 | 4 | 0.110901 | 0.184835 | 3143.79 | 0.321833 | 329 |
| metro_traffic | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.106523 | 0.177538 | 3803.12 | 0.299525 | 329 |
| metro_traffic | 40% | asts_jar | 2/2 | 2 | 4 | 0.0808098 | 0.134683 | 2108.06 | 0.140532 | 329 |
| metro_traffic | 40% | asts_jar_planned | 2/2 | 2 | 4 | 0.0995577 | 0.16593 | 1866.71 | 0.242855 | 329 |
| metro_traffic | 40% | asts_jar_feedback | 2/2 | 2 | 4 | 0.051387 | 0.0856449 | 3688.54 | 0.101185 | 329 |
| metro_traffic | 40% | asts_jar_feedback_planned | 2/2 | 2 | 4 | 0.0873194 | 0.145532 | 2677.27 | 0.169238 | 329 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 2/2 | 2 | 4 | 0.0949849 | 0.158308 | 3197.11 | 0.246924 | 329 |
| movement_rss | 40% | random | 2/2 | 1 | 4 | 0.256788 | 0.421739 | 2.27561 | 0.371083 | 17.5 |
| movement_rss | 40% | jar_full | 2/2 | 1 | 4 | 0.25111 | 0.412545 | 1.835 | 0.34864 | 17.5 |
| movement_rss | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.243839 | 0.400279 | 1.81165 | 0.329939 | 17.5 |
| movement_rss | 40% | asts_jar | 2/2 | 1 | 4 | 0.299222 | 0.492888 | 2.73764 | 0.486967 | 17.5 |
| movement_rss | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.242243 | 0.398003 | 1.94204 | 0.326576 | 17.5 |
| movement_rss | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.289526 | 0.476748 | 2.59537 | 0.462619 | 17.5 |
| movement_rss | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.248275 | 0.407835 | 1.90734 | 0.344944 | 17.5 |
| movement_rss | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.253562 | 0.416308 | 1.84555 | 0.338125 | 17.5 |
| occupancy_detection | 40% | random | 2/2 | 1 | 4 | 0.0257666 | 0.0428328 | 4.51987 | 0.0482847 | 204 |
| occupancy_detection | 40% | jar_full | 2/2 | 1 | 4 | 0.0271671 | 0.0451609 | 4.24918 | 0.0465211 | 204 |
| occupancy_detection | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.0263743 | 0.0438431 | 4.7259 | 0.0416873 | 204 |
| occupancy_detection | 40% | asts_jar | 2/2 | 1 | 4 | 0.0226531 | 0.0376571 | 4.21866 | 0.0401708 | 204 |
| occupancy_detection | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.0240053 | 0.0399049 | 4.7655 | 0.0394857 | 204 |
| occupancy_detection | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.0231194 | 0.0384323 | 6.01443 | 0.0450718 | 204 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.0236158 | 0.0392575 | 4.40109 | 0.0392173 | 204 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.024748 | 0.0411395 | 4.38397 | 0.0430285 | 204 |
| room_occupancy | 40% | random | 2/2 | 1 | 4 | 0.0378448 | 0.0630746 | 42754.5 | 0.0605775 | 120 |
| room_occupancy | 40% | jar_full | 2/2 | 1 | 4 | 0.130299 | 0.217164 | 5540.57 | 0.383602 | 120 |
| room_occupancy | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.12775 | 0.212917 | 6470.54 | 0.403784 | 120 |
| room_occupancy | 40% | asts_jar | 2/2 | 1 | 4 | 0.0392188 | 0.0653647 | 28191.5 | 0.0631795 | 120 |
| room_occupancy | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.0385535 | 0.0642559 | 37971.6 | 0.0625701 | 120 |
| room_occupancy | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.0365785 | 0.0609642 | 29634 | 0.0649911 | 120 |
| room_occupancy | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.0382248 | 0.0637079 | 33592.5 | 0.0569098 | 120 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.0371907 | 0.0619845 | 29637.9 | 0.0647844 | 120 |
| seoul_bike | 40% | random | 2/2 | 2 | 4 | 0.147806 | 0.246126 | 2.09899 | 0.242953 | 604 |
| seoul_bike | 40% | jar_full | 2/2 | 2 | 4 | 0.208624 | 0.347401 | 3.33785 | 0.361473 | 604 |
| seoul_bike | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.206122 | 0.343233 | 2.77287 | 0.441136 | 604 |
| seoul_bike | 40% | asts_jar | 2/2 | 2 | 4 | 0.13579 | 0.226117 | 2.6799 | 0.185966 | 604 |
| seoul_bike | 40% | asts_jar_planned | 2/2 | 2 | 4 | 0.150414 | 0.250469 | 2.31491 | 0.242433 | 604 |
| seoul_bike | 40% | asts_jar_feedback | 2/2 | 2 | 4 | 0.278327 | 0.46347 | 5.66363 | 0.463739 | 604 |
| seoul_bike | 40% | asts_jar_feedback_planned | 2/2 | 2 | 4 | 0.162013 | 0.269783 | 2.10189 | 0.272104 | 604 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 2/2 | 2 | 4 | 0.170816 | 0.284443 | 2.29103 | 0.276637 | 604 |
| tetouan_power | 40% | random | 2/2 | 1 | 4 | 0.0774501 | 0.128934 | 6.43688 | 0.112881 | 460 |
| tetouan_power | 40% | jar_full | 2/2 | 1 | 4 | 0.114365 | 0.190388 | 10.4132 | 0.22156 | 460 |
| tetouan_power | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.129604 | 0.215756 | 10.2581 | 0.233162 | 460 |
| tetouan_power | 40% | asts_jar | 2/2 | 1 | 4 | 0.0697249 | 0.116074 | 5.30569 | 0.0906091 | 460 |
| tetouan_power | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.0810592 | 0.134942 | 5.90564 | 0.126272 | 460 |
| tetouan_power | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.0905636 | 0.150765 | 7.35665 | 0.119042 | 460 |
| tetouan_power | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.0904175 | 0.150522 | 6.95039 | 0.154436 | 460 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.0842567 | 0.140265 | 7.00152 | 0.131814 | 460 |

## 相对 Random 的配对差值

差值 = 策略 − Random；负误差差值表示策略更好。胜/平/负按源记录内选择种子平均后判断，不是按单个选择种子计票。数值平局容差为 1e-10 + 1e-8 × 两个值绝对值的较大者。

| 数据集 | 预算 | 策略 | 指标 | 配对源数 | 平均差值 | 胜/平/负 |
|---|---:|---|---|---:|---:|---:|
| har | 40% | jar_full | fixed_nmae | 2 | 0.0174435 | 0/0/2 |
| har | 40% | jar_full | remaining_nmae | 2 | 0.0289969 | 0/0/2 |
| har | 40% | jar_full | rho | 2 | -0.930613 | 1/0/1 |
| har | 40% | jar_full | max_group_loss | 2 | 0.0155133 | 0/0/2 |
| har | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0236528 | 0/0/2 |
| har | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0393189 | 0/0/2 |
| har | 40% | jar_full_complementary | rho | 2 | -0.546267 | 1/0/1 |
| har | 40% | jar_full_complementary | max_group_loss | 2 | 0.0822948 | 0/0/2 |
| har | 40% | asts_jar | fixed_nmae | 2 | -0.0132103 | 2/0/0 |
| har | 40% | asts_jar | remaining_nmae | 2 | -0.02196 | 2/0/0 |
| har | 40% | asts_jar | rho | 2 | 0.299201 | 0/0/2 |
| har | 40% | asts_jar | max_group_loss | 2 | 0.0331338 | 1/0/1 |
| har | 40% | asts_jar_planned | fixed_nmae | 2 | -0.00260941 | 1/0/1 |
| har | 40% | asts_jar_planned | remaining_nmae | 2 | -0.00433772 | 1/0/1 |
| har | 40% | asts_jar_planned | rho | 2 | -0.45816 | 1/0/1 |
| har | 40% | asts_jar_planned | max_group_loss | 2 | 0.0577157 | 0/0/2 |
| har | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.019156 | 2/0/0 |
| har | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.0318437 | 2/0/0 |
| har | 40% | asts_jar_feedback | rho | 2 | 0.154864 | 1/0/1 |
| har | 40% | asts_jar_feedback | max_group_loss | 2 | 0.0188247 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.000852097 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.00141647 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | rho | 2 | 0.509647 | 0/0/2 |
| har | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.0386341 | 0/0/2 |
| har | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.0139971 | 1/0/1 |
| har | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.023268 | 1/0/1 |
| har | 40% | asts_jar_feedback_complementary | rho | 2 | -0.717462 | 1/0/1 |
| har | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.00240027 | 0/0/2 |
| metro_traffic | 40% | jar_full | fixed_nmae | 2 | 0.00031448 | 1/0/1 |
| metro_traffic | 40% | jar_full | remaining_nmae | 2 | 0.000524133 | 1/0/1 |
| metro_traffic | 40% | jar_full | rho | 2 | 1497.62 | 0/0/2 |
| metro_traffic | 40% | jar_full | max_group_loss | 2 | 0.0545321 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | fixed_nmae | 2 | -0.00406394 | 2/0/0 |
| metro_traffic | 40% | jar_full_complementary | remaining_nmae | 2 | -0.00677323 | 2/0/0 |
| metro_traffic | 40% | jar_full_complementary | rho | 2 | 2156.94 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | max_group_loss | 2 | 0.0322236 | 0/0/2 |
| metro_traffic | 40% | asts_jar | fixed_nmae | 2 | -0.0297768 | 2/0/0 |
| metro_traffic | 40% | asts_jar | remaining_nmae | 2 | -0.049628 | 2/0/0 |
| metro_traffic | 40% | asts_jar | rho | 2 | 461.882 | 0/0/2 |
| metro_traffic | 40% | asts_jar | max_group_loss | 2 | -0.126769 | 2/0/0 |
| metro_traffic | 40% | asts_jar_planned | fixed_nmae | 2 | -0.0110288 | 1/0/1 |
| metro_traffic | 40% | asts_jar_planned | remaining_nmae | 2 | -0.0183814 | 1/0/1 |
| metro_traffic | 40% | asts_jar_planned | rho | 2 | 220.533 | 0/0/2 |
| metro_traffic | 40% | asts_jar_planned | max_group_loss | 2 | -0.0244464 | 1/0/1 |
| metro_traffic | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.0591996 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.0986661 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback | rho | 2 | 2042.36 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback | max_group_loss | 2 | -0.166117 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.0232672 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.0387787 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | rho | 2 | 1031.1 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.0980637 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.0156017 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.0260029 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback_complementary | rho | 2 | 1550.94 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | -0.0203779 | 2/0/0 |
| movement_rss | 40% | jar_full | fixed_nmae | 2 | -0.00567801 | 2/0/0 |
| movement_rss | 40% | jar_full | remaining_nmae | 2 | -0.00919408 | 2/0/0 |
| movement_rss | 40% | jar_full | rho | 2 | -0.440612 | 2/0/0 |
| movement_rss | 40% | jar_full | max_group_loss | 2 | -0.0224429 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | fixed_nmae | 2 | -0.0129492 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | remaining_nmae | 2 | -0.0214606 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | rho | 2 | -0.463955 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | max_group_loss | 2 | -0.0411438 | 2/0/0 |
| movement_rss | 40% | asts_jar | fixed_nmae | 2 | 0.0424337 | 1/0/1 |
| movement_rss | 40% | asts_jar | remaining_nmae | 2 | 0.0711481 | 1/0/1 |
| movement_rss | 40% | asts_jar | rho | 2 | 0.462031 | 1/0/1 |
| movement_rss | 40% | asts_jar | max_group_loss | 2 | 0.115884 | 1/0/1 |
| movement_rss | 40% | asts_jar_planned | fixed_nmae | 2 | -0.0145452 | 2/0/0 |
| movement_rss | 40% | asts_jar_planned | remaining_nmae | 2 | -0.0237363 | 2/0/0 |
| movement_rss | 40% | asts_jar_planned | rho | 2 | -0.333565 | 2/0/0 |
| movement_rss | 40% | asts_jar_planned | max_group_loss | 2 | -0.044507 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.0327375 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.0550083 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | rho | 2 | 0.319757 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | max_group_loss | 2 | 0.0915361 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.00851253 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.0139044 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | rho | 2 | -0.368273 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.0261389 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.00322604 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.00543111 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback_complementary | rho | 2 | -0.430059 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | -0.0329585 | 2/0/0 |
| occupancy_detection | 40% | jar_full | fixed_nmae | 2 | 0.00140051 | 1/0/1 |
| occupancy_detection | 40% | jar_full | remaining_nmae | 2 | 0.00232812 | 1/0/1 |
| occupancy_detection | 40% | jar_full | rho | 2 | -0.270686 | 1/0/1 |
| occupancy_detection | 40% | jar_full | max_group_loss | 2 | -0.00176361 | 2/0/0 |
| occupancy_detection | 40% | jar_full_complementary | fixed_nmae | 2 | 0.000607746 | 1/0/1 |
| occupancy_detection | 40% | jar_full_complementary | remaining_nmae | 2 | 0.00101028 | 1/0/1 |
| occupancy_detection | 40% | jar_full_complementary | rho | 2 | 0.206025 | 1/0/1 |
| occupancy_detection | 40% | jar_full_complementary | max_group_loss | 2 | -0.0065974 | 2/0/0 |
| occupancy_detection | 40% | asts_jar | fixed_nmae | 2 | -0.00311349 | 2/0/0 |
| occupancy_detection | 40% | asts_jar | remaining_nmae | 2 | -0.00517567 | 2/0/0 |
| occupancy_detection | 40% | asts_jar | rho | 2 | -0.301211 | 1/0/1 |
| occupancy_detection | 40% | asts_jar | max_group_loss | 2 | -0.00811394 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | fixed_nmae | 2 | -0.0017613 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | remaining_nmae | 2 | -0.00292788 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | rho | 2 | 0.245634 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | max_group_loss | 2 | -0.00879903 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.00264719 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.00440052 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | rho | 2 | 1.49456 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | max_group_loss | 2 | -0.00321293 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.00215078 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.00357533 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | rho | 2 | -0.118779 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.00906745 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.0010186 | 2/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.00169326 | 2/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | rho | 2 | -0.135903 | 2/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | -0.00525622 | 2/0/0 |
| room_occupancy | 40% | jar_full | fixed_nmae | 2 | 0.0924538 | 0/0/2 |
| room_occupancy | 40% | jar_full | remaining_nmae | 2 | 0.15409 | 0/0/2 |
| room_occupancy | 40% | jar_full | rho | 2 | -37214 | 2/0/0 |
| room_occupancy | 40% | jar_full | max_group_loss | 2 | 0.323024 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0899054 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | remaining_nmae | 2 | 0.149842 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | rho | 2 | -36284 | 2/0/0 |
| room_occupancy | 40% | jar_full_complementary | max_group_loss | 2 | 0.343206 | 0/0/2 |
| room_occupancy | 40% | asts_jar | fixed_nmae | 2 | 0.00137407 | 0/0/2 |
| room_occupancy | 40% | asts_jar | remaining_nmae | 2 | 0.00229012 | 0/0/2 |
| room_occupancy | 40% | asts_jar | rho | 2 | -14563.1 | 2/0/0 |
| room_occupancy | 40% | asts_jar | max_group_loss | 2 | 0.002602 | 0/0/2 |
| room_occupancy | 40% | asts_jar_planned | fixed_nmae | 2 | 0.00070877 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | remaining_nmae | 2 | 0.00118128 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | rho | 2 | -4782.97 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | max_group_loss | 2 | 0.00199256 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.00126622 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.00211037 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback | rho | 2 | -13120.5 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback | max_group_loss | 2 | 0.00441358 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | 0.000380011 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | 0.000633352 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback_planned | rho | 2 | -9162.02 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.00366779 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.000654037 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.00109006 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | rho | 2 | -13116.6 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.0042069 | 0/0/2 |
| seoul_bike | 40% | jar_full | fixed_nmae | 2 | 0.0608186 | 0/0/2 |
| seoul_bike | 40% | jar_full | remaining_nmae | 2 | 0.101275 | 0/0/2 |
| seoul_bike | 40% | jar_full | rho | 2 | 1.23886 | 0/0/2 |
| seoul_bike | 40% | jar_full | max_group_loss | 2 | 0.11852 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | fixed_nmae | 2 | 0.058316 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0971078 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | rho | 2 | 0.673884 | 1/0/1 |
| seoul_bike | 40% | jar_full_complementary | max_group_loss | 2 | 0.198183 | 0/0/2 |
| seoul_bike | 40% | asts_jar | fixed_nmae | 2 | -0.0120157 | 2/0/0 |
| seoul_bike | 40% | asts_jar | remaining_nmae | 2 | -0.0200086 | 2/0/0 |
| seoul_bike | 40% | asts_jar | rho | 2 | 0.580912 | 0/0/2 |
| seoul_bike | 40% | asts_jar | max_group_loss | 2 | -0.0569864 | 2/0/0 |
| seoul_bike | 40% | asts_jar_planned | fixed_nmae | 2 | 0.00260838 | 1/0/1 |
| seoul_bike | 40% | asts_jar_planned | remaining_nmae | 2 | 0.00434346 | 1/0/1 |
| seoul_bike | 40% | asts_jar_planned | rho | 2 | 0.215925 | 0/0/2 |
| seoul_bike | 40% | asts_jar_planned | max_group_loss | 2 | -0.000519425 | 1/0/1 |
| seoul_bike | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.130521 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.217344 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | rho | 2 | 3.56464 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | max_group_loss | 2 | 0.220786 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | 0.0142071 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | 0.0236576 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_planned | rho | 2 | 0.00289826 | 1/0/1 |
| seoul_bike | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.0291518 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | 0.0230106 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | 0.0383172 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | rho | 2 | 0.192045 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.0336843 | 0/0/2 |
| tetouan_power | 40% | jar_full | fixed_nmae | 2 | 0.0369149 | 0/0/2 |
| tetouan_power | 40% | jar_full | remaining_nmae | 2 | 0.0614538 | 0/0/2 |
| tetouan_power | 40% | jar_full | rho | 2 | 3.97635 | 0/0/2 |
| tetouan_power | 40% | jar_full | max_group_loss | 2 | 0.108678 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0521534 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0868219 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | rho | 2 | 3.82127 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | max_group_loss | 2 | 0.120281 | 0/0/2 |
| tetouan_power | 40% | asts_jar | fixed_nmae | 2 | -0.00772517 | 2/0/0 |
| tetouan_power | 40% | asts_jar | remaining_nmae | 2 | -0.0128604 | 2/0/0 |
| tetouan_power | 40% | asts_jar | rho | 2 | -1.13118 | 2/0/0 |
| tetouan_power | 40% | asts_jar | max_group_loss | 2 | -0.0222722 | 2/0/0 |
| tetouan_power | 40% | asts_jar_planned | fixed_nmae | 2 | 0.00360906 | 0/0/2 |
| tetouan_power | 40% | asts_jar_planned | remaining_nmae | 2 | 0.00600814 | 0/0/2 |
| tetouan_power | 40% | asts_jar_planned | rho | 2 | -0.531233 | 2/0/0 |
| tetouan_power | 40% | asts_jar_planned | max_group_loss | 2 | 0.0133912 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.0131135 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.0218305 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | rho | 2 | 0.919772 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | max_group_loss | 2 | 0.00616083 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | 0.0129674 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | 0.0215874 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback_planned | rho | 2 | 0.513516 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.041555 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | 0.00680654 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | 0.0113311 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback_complementary | rho | 2 | 0.564641 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.0189322 | 1/0/1 |

## 购买本身与重建更新的贡献

逐次购买的精确分解：初始 NMAE − 最终 NMAE = 新购位置的旧误差移除量 + 仍未购位置的误差改善量。两项使用同一个全表分母，并沿轨迹求和。前者是实测值回填直接消除的误差，后者可为负，表示重建更新损害了尚未购买部分。它们描述当前解码器下的实际轨迹；不能单独证明过拟合或因果机制。

| 数据集 | 预算 | 策略 | 初始 NMAE | 直接消除 | 未购部分改善 | 总改善 | 直接消除差值 vs Random | 未购改善差值 vs Random |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| har | 40% | random | 0.626203 | 0.200369 | 0.184422 | 0.384791 | — | — |
| har | 40% | jar_full | 0.626203 | 0.211535 | 0.155813 | 0.367348 | 0.0111659 | -0.0286094 |
| har | 40% | jar_full_complementary | 0.626203 | 0.212673 | 0.148465 | 0.361138 | 0.0123045 | -0.0359572 |
| har | 40% | asts_jar | 0.626203 | 0.209015 | 0.188986 | 0.398001 | 0.00864631 | 0.004564 |
| har | 40% | asts_jar_planned | 0.626203 | 0.193257 | 0.194143 | 0.3874 | -0.00711177 | 0.00972118 |
| har | 40% | asts_jar_feedback | 0.626203 | 0.202776 | 0.201171 | 0.403947 | 0.00240717 | 0.0167488 |
| har | 40% | asts_jar_feedback_planned | 0.626203 | 0.193412 | 0.192231 | 0.385643 | -0.00695673 | 0.00780883 |
| har | 40% | asts_jar_feedback_complementary | 0.626203 | 0.190811 | 0.207977 | 0.398788 | -0.00955792 | 0.023555 |
| metro_traffic | 40% | random | 0.530107 | 0.123622 | 0.295898 | 0.419521 | — | — |
| metro_traffic | 40% | jar_full | 0.530107 | 0.169575 | 0.249632 | 0.419206 | 0.0459522 | -0.0462667 |
| metro_traffic | 40% | jar_full_complementary | 0.530107 | 0.178543 | 0.245042 | 0.423585 | 0.0549203 | -0.0508563 |
| metro_traffic | 40% | asts_jar | 0.530107 | 0.205156 | 0.244141 | 0.449298 | 0.0815341 | -0.0517573 |
| metro_traffic | 40% | asts_jar_planned | 0.530107 | 0.148054 | 0.282496 | 0.43055 | 0.0244316 | -0.0134028 |
| metro_traffic | 40% | asts_jar_feedback | 0.530107 | 0.262551 | 0.216169 | 0.47872 | 0.138929 | -0.079729 |
| metro_traffic | 40% | asts_jar_feedback_planned | 0.530107 | 0.184776 | 0.258012 | 0.442788 | 0.061154 | -0.0378868 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 0.530107 | 0.149599 | 0.285523 | 0.435122 | 0.0259771 | -0.0103754 |
| movement_rss | 40% | random | 0.720735 | 0.192781 | 0.271167 | 0.463947 | — | — |
| movement_rss | 40% | jar_full | 0.720735 | 0.218605 | 0.251021 | 0.469625 | 0.0258241 | -0.020146 |
| movement_rss | 40% | jar_full_complementary | 0.720735 | 0.225312 | 0.251585 | 0.476897 | 0.032531 | -0.0195818 |
| movement_rss | 40% | asts_jar | 0.720735 | 0.20238 | 0.219134 | 0.421514 | 0.00959876 | -0.0520325 |
| movement_rss | 40% | asts_jar_planned | 0.720735 | 0.197674 | 0.280818 | 0.478493 | 0.00489366 | 0.0096515 |
| movement_rss | 40% | asts_jar_feedback | 0.720735 | 0.211206 | 0.220004 | 0.43121 | 0.0184248 | -0.0511624 |
| movement_rss | 40% | asts_jar_feedback_planned | 0.720735 | 0.198897 | 0.273563 | 0.47246 | 0.00611609 | 0.00239644 |
| movement_rss | 40% | asts_jar_feedback_complementary | 0.720735 | 0.194557 | 0.272616 | 0.467173 | 0.00177659 | 0.00144945 |
| occupancy_detection | 40% | random | 0.776632 | 0.0921521 | 0.658713 | 0.750865 | — | — |
| occupancy_detection | 40% | jar_full | 0.776632 | 0.139953 | 0.609511 | 0.749465 | 0.0478013 | -0.0492018 |
| occupancy_detection | 40% | jar_full_complementary | 0.776632 | 0.100382 | 0.649875 | 0.750257 | 0.00823001 | -0.00883776 |
| occupancy_detection | 40% | asts_jar | 0.776632 | 0.11425 | 0.639729 | 0.753979 | 0.0220976 | -0.0189841 |
| occupancy_detection | 40% | asts_jar_planned | 0.776632 | 0.133467 | 0.619159 | 0.752626 | 0.0413153 | -0.039554 |
| occupancy_detection | 40% | asts_jar_feedback | 0.776632 | 0.161218 | 0.592294 | 0.753512 | 0.0690661 | -0.0664189 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 0.776632 | 0.162736 | 0.59028 | 0.753016 | 0.0705842 | -0.0684334 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 0.776632 | 0.0944081 | 0.657476 | 0.751884 | 0.00225602 | -0.00123742 |
| room_occupancy | 40% | random | 0.553692 | 0.0882315 | 0.427615 | 0.515847 | — | — |
| room_occupancy | 40% | jar_full | 0.553692 | 0.114162 | 0.309231 | 0.423393 | 0.0259308 | -0.118385 |
| room_occupancy | 40% | jar_full_complementary | 0.553692 | 0.0444176 | 0.381524 | 0.425941 | -0.0438139 | -0.0460915 |
| room_occupancy | 40% | asts_jar | 0.553692 | 0.127138 | 0.387335 | 0.514473 | 0.0389063 | -0.0402804 |
| room_occupancy | 40% | asts_jar_planned | 0.553692 | 0.0925045 | 0.422634 | 0.515138 | 0.004273 | -0.00498177 |
| room_occupancy | 40% | asts_jar_feedback | 0.553692 | 0.118836 | 0.398277 | 0.517113 | 0.0306044 | -0.0293382 |
| room_occupancy | 40% | asts_jar_feedback_planned | 0.553692 | 0.103152 | 0.412314 | 0.515467 | 0.014921 | -0.015301 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 0.553692 | 0.0666017 | 0.449899 | 0.516501 | -0.0216297 | 0.0222837 |
| seoul_bike | 40% | random | 0.729184 | 0.160755 | 0.420624 | 0.581378 | — | — |
| seoul_bike | 40% | jar_full | 0.729184 | 0.208501 | 0.312059 | 0.52056 | 0.047746 | -0.108565 |
| seoul_bike | 40% | jar_full_complementary | 0.729184 | 0.188474 | 0.334588 | 0.523062 | 0.0277194 | -0.0860354 |
| seoul_bike | 40% | asts_jar | 0.729184 | 0.221985 | 0.371409 | 0.593394 | 0.0612306 | -0.0492148 |
| seoul_bike | 40% | asts_jar_planned | 0.729184 | 0.181269 | 0.397501 | 0.57877 | 0.0205141 | -0.0231225 |
| seoul_bike | 40% | asts_jar_feedback | 0.729184 | 0.19634 | 0.254517 | 0.450857 | 0.0355851 | -0.166107 |
| seoul_bike | 40% | asts_jar_feedback_planned | 0.729184 | 0.166982 | 0.400189 | 0.567171 | 0.00622707 | -0.0204342 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 0.729184 | 0.156146 | 0.402222 | 0.558368 | -0.00460864 | -0.0184019 |
| tetouan_power | 40% | random | 0.512957 | 0.104299 | 0.331208 | 0.435507 | — | — |
| tetouan_power | 40% | jar_full | 0.512957 | 0.188605 | 0.209987 | 0.398592 | 0.0843062 | -0.121221 |
| tetouan_power | 40% | jar_full_complementary | 0.512957 | 0.184813 | 0.198541 | 0.383354 | 0.0805134 | -0.132667 |
| tetouan_power | 40% | asts_jar | 0.512957 | 0.163053 | 0.28018 | 0.443232 | 0.0587538 | -0.0510287 |
| tetouan_power | 40% | asts_jar_planned | 0.512957 | 0.121456 | 0.310442 | 0.431898 | 0.0171567 | -0.0207658 |
| tetouan_power | 40% | asts_jar_feedback | 0.512957 | 0.172044 | 0.25035 | 0.422394 | 0.0677452 | -0.0808586 |
| tetouan_power | 40% | asts_jar_feedback_planned | 0.512957 | 0.112508 | 0.310032 | 0.42254 | 0.00820852 | -0.0211759 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 0.512957 | 0.11991 | 0.308791 | 0.428701 | 0.0156104 | -0.022417 |

## 缺失模式与覆盖

列覆盖差是各列已购比例的最大值减最小值；空间 HHI 是按归一化坐标划为 4×4 格后，各格已购单元占比的平方和（空集为零）。它们用于描述购买是否集中，没有普适的最佳值。按组覆盖比例保存在 source_means.csv/summary.json。

| 数据集 | 预算 | 策略 | 已购条目比例 | 已购单元比例 | 列覆盖差 | 空间 HHI |
|---|---:|---|---:|---:|---:|---:|
| har | 40% | random | 0.398438 | 0.398438 | 0 | 0.257017 |
| har | 40% | jar_full | 0.398438 | 0.398438 | 0 | 0.285275 |
| har | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0 | 0.282776 |
| har | 40% | asts_jar | 0.398438 | 0.398438 | 0 | 0.254902 |
| har | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0 | 0.255863 |
| har | 40% | asts_jar_feedback | 0.398438 | 0.398438 | 0 | 0.251057 |
| har | 40% | asts_jar_feedback_planned | 0.398438 | 0.398438 | 0 | 0.288351 |
| har | 40% | asts_jar_feedback_complementary | 0.398438 | 0.398438 | 0 | 0.275855 |
| metro_traffic | 40% | random | 0.4 | 0.4 | 0.0722269 | 0.0712651 |
| metro_traffic | 40% | jar_full | 0.4 | 0.4 | 0.64198 | 0.100403 |
| metro_traffic | 40% | jar_full_complementary | 0.4 | 0.4 | 0.607699 | 0.0919641 |
| metro_traffic | 40% | asts_jar | 0.4 | 0.4 | 0.432564 | 0.101214 |
| metro_traffic | 40% | asts_jar_planned | 0.4 | 0.4 | 0.219251 | 0.092169 |
| metro_traffic | 40% | asts_jar_feedback | 0.4 | 0.4 | 1 | 0.192394 |
| metro_traffic | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0.592152 | 0.127874 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0.585593 | 0.123103 |
| movement_rss | 40% | random | 0.391176 | 0.391176 | 0 | 0.274384 |
| movement_rss | 40% | jar_full | 0.391176 | 0.391176 | 0 | 0.321532 |
| movement_rss | 40% | jar_full_complementary | 0.391176 | 0.391176 | 0 | 0.304813 |
| movement_rss | 40% | asts_jar | 0.391176 | 0.391176 | 0 | 0.419862 |
| movement_rss | 40% | asts_jar_planned | 0.391176 | 0.391176 | 0 | 0.28664 |
| movement_rss | 40% | asts_jar_feedback | 0.391176 | 0.391176 | 0 | 0.431696 |
| movement_rss | 40% | asts_jar_feedback_planned | 0.391176 | 0.391176 | 0 | 0.315193 |
| movement_rss | 40% | asts_jar_feedback_complementary | 0.391176 | 0.391176 | 0 | 0.29683 |
| occupancy_detection | 40% | random | 0.398438 | 0.398438 | 0.0761719 | 0.0651192 |
| occupancy_detection | 40% | jar_full | 0.398438 | 0.398438 | 0.173828 | 0.0816513 |
| occupancy_detection | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0.216797 | 0.0732771 |
| occupancy_detection | 40% | asts_jar | 0.398438 | 0.398438 | 0.1875 | 0.0643983 |
| occupancy_detection | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0.160156 | 0.0738298 |
| occupancy_detection | 40% | asts_jar_feedback | 0.398438 | 0.398438 | 0.78125 | 0.101307 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 0.398438 | 0.398438 | 0.226562 | 0.0797049 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 0.398438 | 0.398438 | 0.0800781 | 0.0656358 |
| room_occupancy | 40% | random | 0.4 | 0.4 | 0.429688 | 0.0726997 |
| room_occupancy | 40% | jar_full | 0.4 | 0.4 | 0.992188 | 0.0983073 |
| room_occupancy | 40% | jar_full_complementary | 0.4 | 0.4 | 1 | 0.0950521 |
| room_occupancy | 40% | asts_jar | 0.4 | 0.4 | 0.65625 | 0.0701497 |
| room_occupancy | 40% | asts_jar_planned | 0.4 | 0.4 | 0.585938 | 0.0756836 |
| room_occupancy | 40% | asts_jar_feedback | 0.4 | 0.4 | 0.59375 | 0.0773655 |
| room_occupancy | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0.53125 | 0.0753581 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0.445312 | 0.0738932 |
| seoul_bike | 40% | random | 0.399471 | 0.399471 | 0.129464 | 0.0657441 |
| seoul_bike | 40% | jar_full | 0.399471 | 0.399471 | 0.436012 | 0.0865053 |
| seoul_bike | 40% | jar_full_complementary | 0.399471 | 0.399471 | 0.572917 | 0.0878991 |
| seoul_bike | 40% | asts_jar | 0.399471 | 0.399471 | 0.571429 | 0.0662964 |
| seoul_bike | 40% | asts_jar_planned | 0.399471 | 0.399471 | 0.199405 | 0.0683591 |
| seoul_bike | 40% | asts_jar_feedback | 0.399471 | 0.399471 | 1 | 0.069054 |
| seoul_bike | 40% | asts_jar_feedback_planned | 0.399471 | 0.399471 | 0.254464 | 0.0694131 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 0.399471 | 0.399471 | 0.261905 | 0.0704081 |
| tetouan_power | 40% | random | 0.399306 | 0.399306 | 0.123264 | 0.0638374 |
| tetouan_power | 40% | jar_full | 0.399306 | 0.399306 | 0.623264 | 0.086784 |
| tetouan_power | 40% | jar_full_complementary | 0.399306 | 0.399306 | 0.685764 | 0.0831805 |
| tetouan_power | 40% | asts_jar | 0.399306 | 0.399306 | 0.25 | 0.0643573 |
| tetouan_power | 40% | asts_jar_planned | 0.399306 | 0.399306 | 0.147569 | 0.070052 |
| tetouan_power | 40% | asts_jar_feedback | 0.399306 | 0.399306 | 0.875 | 0.0742344 |
| tetouan_power | 40% | asts_jar_feedback_planned | 0.399306 | 0.399306 | 0.274306 | 0.0729584 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 0.399306 | 0.399306 | 0.348958 | 0.071276 |

## 缺失、失败与面板排除

排除的源记录-预算组合：0。完整主表条件于这些结果可用；故障原因和原始已完成证据保留，不能据此挑选有利源记录。

| 数据集 | 源记录 | 预算 | 不完整策略×种子 / 计划 |
|---|---|---:|---:|

| 数据集 | 源记录 | 种子 | 预算 | 策略 | 状态 | 原因 |
|---|---|---:|---:|---|---|---|
