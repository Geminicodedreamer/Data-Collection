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
| har | 40% | random | 2/2 | 2 | 4 | 0.241315 | 0.401147 | 7.22749 | 0.50732 | 51 |
| har | 40% | jar_full | 2/2 | 2 | 4 | 0.251416 | 0.417938 | 5.21201 | 0.456762 | 51 |
| har | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.272466 | 0.452931 | 8.01263 | 0.625741 | 51 |
| har | 40% | asts_jar | 2/2 | 2 | 4 | 0.228185 | 0.37932 | 7.52284 | 0.540478 | 51 |
| har | 40% | asts_jar_planned | 2/2 | 2 | 4 | 0.237765 | 0.395246 | 6.94709 | 0.562647 | 51 |
| har | 40% | asts_jar_feedback | 2/2 | 2 | 4 | 0.222316 | 0.369565 | 7.38718 | 0.52641 | 51 |
| har | 40% | asts_jar_feedback_planned | 2/2 | 2 | 4 | 0.240391 | 0.399612 | 7.74124 | 0.545565 | 51 |
| har | 40% | asts_jar_feedback_complementary | 2/2 | 2 | 4 | 0.227444 | 0.378088 | 6.51531 | 0.509614 | 51 |
| metro_traffic | 40% | random | 2/2 | 2 | 4 | 0.110221 | 0.183702 | 2065.51 | 0.266705 | 329 |
| metro_traffic | 40% | jar_full | 2/2 | 2 | 4 | 0.118524 | 0.197539 | 2431.65 | 0.306351 | 329 |
| metro_traffic | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.115843 | 0.193071 | 3441.7 | 0.294264 | 329 |
| metro_traffic | 40% | asts_jar | 2/2 | 2 | 4 | 0.0809626 | 0.134938 | 3782.33 | 0.140237 | 329 |
| metro_traffic | 40% | asts_jar_planned | 2/2 | 2 | 4 | 0.122049 | 0.203415 | 2698.39 | 0.332222 | 329 |
| metro_traffic | 40% | asts_jar_feedback | 2/2 | 2 | 4 | 0.0516496 | 0.0860826 | 6320.35 | 0.100443 | 329 |
| metro_traffic | 40% | asts_jar_feedback_planned | 2/2 | 2 | 4 | 0.119519 | 0.199198 | 2749.45 | 0.307355 | 329 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 2/2 | 2 | 4 | 0.130855 | 0.218092 | 2804.1 | 0.37279 | 329 |
| movement_rss | 40% | random | 2/2 | 1 | 4 | 0.256866 | 0.421871 | 2.27827 | 0.371926 | 17.5 |
| movement_rss | 40% | jar_full | 2/2 | 1 | 4 | 0.250024 | 0.410874 | 1.9875 | 0.373924 | 17.5 |
| movement_rss | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.254654 | 0.418268 | 2.10683 | 0.383679 | 17.5 |
| movement_rss | 40% | asts_jar | 2/2 | 1 | 4 | 0.297931 | 0.490759 | 2.71527 | 0.482988 | 17.5 |
| movement_rss | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.240575 | 0.395307 | 1.84603 | 0.322678 | 17.5 |
| movement_rss | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.288837 | 0.475597 | 2.5748 | 0.460235 | 17.5 |
| movement_rss | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.2478 | 0.407069 | 1.84968 | 0.334758 | 17.5 |
| movement_rss | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.253539 | 0.416248 | 1.88938 | 0.340327 | 17.5 |
| occupancy_detection | 40% | random | 2/2 | 1 | 4 | 0.0259441 | 0.0431279 | 4.5315 | 0.0480087 | 204 |
| occupancy_detection | 40% | jar_full | 2/2 | 1 | 4 | 0.0308678 | 0.0513127 | 5.23415 | 0.0581898 | 204 |
| occupancy_detection | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.0284728 | 0.0473314 | 4.4088 | 0.0505785 | 204 |
| occupancy_detection | 40% | asts_jar | 2/2 | 1 | 4 | 0.0232251 | 0.038608 | 4.24796 | 0.0399449 | 204 |
| occupancy_detection | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.0232556 | 0.0386586 | 4.49515 | 0.0385378 | 204 |
| occupancy_detection | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.0236116 | 0.0392504 | 6.08255 | 0.0461068 | 204 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.0238046 | 0.0395712 | 4.46416 | 0.0397953 | 204 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.0252713 | 0.0420095 | 4.1836 | 0.0437339 | 204 |
| room_occupancy | 40% | random | 2/2 | 1 | 4 | 0.0373286 | 0.0622143 | 40658.1 | 0.0603097 | 120 |
| room_occupancy | 40% | jar_full | 2/2 | 1 | 4 | 0.13513 | 0.225217 | 3794.3 | 0.400336 | 120 |
| room_occupancy | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.125843 | 0.209738 | 6241.72 | 0.39775 | 120 |
| room_occupancy | 40% | asts_jar | 2/2 | 1 | 4 | 0.0379647 | 0.0632745 | 25033.6 | 0.0607977 | 120 |
| room_occupancy | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.0357031 | 0.0595052 | 29372.7 | 0.0580369 | 120 |
| room_occupancy | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.0355588 | 0.0592647 | 26310.4 | 0.0632907 | 120 |
| room_occupancy | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.0324431 | 0.0540719 | 26671.3 | 0.0534955 | 120 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.0363286 | 0.0605477 | 28103.8 | 0.0636543 | 120 |
| seoul_bike | 40% | random | 2/2 | 2 | 4 | 0.146745 | 0.24436 | 2.10768 | 0.242641 | 604 |
| seoul_bike | 40% | jar_full | 2/2 | 2 | 4 | 0.275182 | 0.458232 | 3.67319 | 0.597907 | 604 |
| seoul_bike | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.165423 | 0.275462 | 2.41911 | 0.299016 | 604 |
| seoul_bike | 40% | asts_jar | 2/2 | 2 | 4 | 0.135765 | 0.226075 | 2.70997 | 0.186981 | 604 |
| seoul_bike | 40% | asts_jar_planned | 2/2 | 2 | 4 | 0.153355 | 0.255367 | 2.2259 | 0.271615 | 604 |
| seoul_bike | 40% | asts_jar_feedback | 2/2 | 2 | 4 | 0.275557 | 0.458858 | 5.50974 | 0.451139 | 604 |
| seoul_bike | 40% | asts_jar_feedback_planned | 2/2 | 2 | 4 | 0.158435 | 0.263825 | 2.03549 | 0.275991 | 604 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 2/2 | 2 | 4 | 0.170708 | 0.284262 | 2.32574 | 0.276615 | 604 |
| tetouan_power | 40% | random | 2/2 | 1 | 4 | 0.0750503 | 0.124939 | 6.13284 | 0.110831 | 460 |
| tetouan_power | 40% | jar_full | 2/2 | 1 | 4 | 0.196006 | 0.326299 | 26.6086 | 0.434335 | 460 |
| tetouan_power | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.124158 | 0.206691 | 8.48128 | 0.217192 | 460 |
| tetouan_power | 40% | asts_jar | 2/2 | 1 | 4 | 0.0664484 | 0.110619 | 4.97932 | 0.0869435 | 460 |
| tetouan_power | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.0766423 | 0.127589 | 5.80146 | 0.119345 | 460 |
| tetouan_power | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.0838361 | 0.139565 | 6.65419 | 0.108836 | 460 |
| tetouan_power | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.0918358 | 0.152883 | 7.4234 | 0.15442 | 460 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.081433 | 0.135565 | 6.65903 | 0.127408 | 460 |

## 相对 Random 的配对差值

差值 = 策略 − Random；负误差差值表示策略更好。胜/平/负按源记录内选择种子平均后判断，不是按单个选择种子计票。数值平局容差为 1e-10 + 1e-8 × 两个值绝对值的较大者。

| 数据集 | 预算 | 策略 | 指标 | 配对源数 | 平均差值 | 胜/平/负 |
|---|---:|---|---|---:|---:|---:|
| har | 40% | jar_full | fixed_nmae | 2 | 0.0101008 | 0/0/2 |
| har | 40% | jar_full | remaining_nmae | 2 | 0.0167909 | 0/0/2 |
| har | 40% | jar_full | rho | 2 | -2.01548 | 1/0/1 |
| har | 40% | jar_full | max_group_loss | 2 | -0.0505581 | 1/0/1 |
| har | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0311514 | 0/0/2 |
| har | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0517841 | 0/0/2 |
| har | 40% | jar_full_complementary | rho | 2 | 0.785142 | 0/0/2 |
| har | 40% | jar_full_complementary | max_group_loss | 2 | 0.118421 | 0/0/2 |
| har | 40% | asts_jar | fixed_nmae | 2 | -0.0131302 | 2/0/0 |
| har | 40% | asts_jar | remaining_nmae | 2 | -0.0218269 | 2/0/0 |
| har | 40% | asts_jar | rho | 2 | 0.295346 | 0/0/2 |
| har | 40% | asts_jar | max_group_loss | 2 | 0.0331576 | 1/0/1 |
| har | 40% | asts_jar_planned | fixed_nmae | 2 | -0.00354969 | 1/0/1 |
| har | 40% | asts_jar_planned | remaining_nmae | 2 | -0.00590079 | 1/0/1 |
| har | 40% | asts_jar_planned | rho | 2 | -0.280397 | 1/0/1 |
| har | 40% | asts_jar_planned | max_group_loss | 2 | 0.0553267 | 0/0/2 |
| har | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.0189986 | 2/0/0 |
| har | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.0315821 | 2/0/0 |
| har | 40% | asts_jar_feedback | rho | 2 | 0.159689 | 1/0/1 |
| har | 40% | asts_jar_feedback | max_group_loss | 2 | 0.01909 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.000923687 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.00153548 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | rho | 2 | 0.513746 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.0382447 | 0/0/2 |
| har | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.0138713 | 1/0/1 |
| har | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.0230588 | 1/0/1 |
| har | 40% | asts_jar_feedback_complementary | rho | 2 | -0.712184 | 1/0/1 |
| har | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.00229363 | 0/0/2 |
| metro_traffic | 40% | jar_full | fixed_nmae | 2 | 0.00830237 | 0/0/2 |
| metro_traffic | 40% | jar_full | remaining_nmae | 2 | 0.0138373 | 0/0/2 |
| metro_traffic | 40% | jar_full | rho | 2 | 366.138 | 1/0/1 |
| metro_traffic | 40% | jar_full | max_group_loss | 2 | 0.0396464 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | fixed_nmae | 2 | 0.00562131 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | remaining_nmae | 2 | 0.00936884 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | rho | 2 | 1376.19 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | max_group_loss | 2 | 0.0275593 | 0/0/2 |
| metro_traffic | 40% | asts_jar | fixed_nmae | 2 | -0.0292586 | 2/0/0 |
| metro_traffic | 40% | asts_jar | remaining_nmae | 2 | -0.0487643 | 2/0/0 |
| metro_traffic | 40% | asts_jar | rho | 2 | 1716.82 | 0/0/2 |
| metro_traffic | 40% | asts_jar | max_group_loss | 2 | -0.126468 | 2/0/0 |
| metro_traffic | 40% | asts_jar_planned | fixed_nmae | 2 | 0.0118278 | 0/0/2 |
| metro_traffic | 40% | asts_jar_planned | remaining_nmae | 2 | 0.0197129 | 0/0/2 |
| metro_traffic | 40% | asts_jar_planned | rho | 2 | 632.874 | 0/0/2 |
| metro_traffic | 40% | asts_jar_planned | max_group_loss | 2 | 0.065517 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.0585716 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.0976194 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback | rho | 2 | 4254.84 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback | max_group_loss | 2 | -0.166262 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | 0.00929745 | 1/0/1 |
| metro_traffic | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | 0.0154958 | 1/0/1 |
| metro_traffic | 40% | asts_jar_feedback_planned | rho | 2 | 683.935 | 1/0/1 |
| metro_traffic | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.0406498 | 1/0/1 |
| metro_traffic | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | 0.0206338 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | 0.0343896 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_complementary | rho | 2 | 738.591 | 1/0/1 |
| metro_traffic | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.106085 | 0/0/2 |
| movement_rss | 40% | jar_full | fixed_nmae | 2 | -0.00684159 | 1/0/1 |
| movement_rss | 40% | jar_full | remaining_nmae | 2 | -0.010997 | 1/0/1 |
| movement_rss | 40% | jar_full | rho | 2 | -0.290769 | 2/0/0 |
| movement_rss | 40% | jar_full | max_group_loss | 2 | 0.00199762 | 1/0/1 |
| movement_rss | 40% | jar_full_complementary | fixed_nmae | 2 | -0.00221219 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | remaining_nmae | 2 | -0.0036023 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | rho | 2 | -0.171442 | 1/0/1 |
| movement_rss | 40% | jar_full_complementary | max_group_loss | 2 | 0.011753 | 1/0/1 |
| movement_rss | 40% | asts_jar | fixed_nmae | 2 | 0.0410653 | 1/0/1 |
| movement_rss | 40% | asts_jar | remaining_nmae | 2 | 0.0688881 | 1/0/1 |
| movement_rss | 40% | asts_jar | rho | 2 | 0.437003 | 1/0/1 |
| movement_rss | 40% | asts_jar | max_group_loss | 2 | 0.111062 | 1/0/1 |
| movement_rss | 40% | asts_jar_planned | fixed_nmae | 2 | -0.0162912 | 2/0/0 |
| movement_rss | 40% | asts_jar_planned | remaining_nmae | 2 | -0.0265638 | 2/0/0 |
| movement_rss | 40% | asts_jar_planned | rho | 2 | -0.432235 | 2/0/0 |
| movement_rss | 40% | asts_jar_planned | max_group_loss | 2 | -0.0492482 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.0319717 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.0537269 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | rho | 2 | 0.296531 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | max_group_loss | 2 | 0.0883086 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.00906545 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.0148012 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | rho | 2 | -0.428591 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.0371686 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.00332681 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.00562298 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback_complementary | rho | 2 | -0.388886 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | -0.0315997 | 2/0/0 |
| occupancy_detection | 40% | jar_full | fixed_nmae | 2 | 0.00492366 | 1/0/1 |
| occupancy_detection | 40% | jar_full | remaining_nmae | 2 | 0.00818478 | 1/0/1 |
| occupancy_detection | 40% | jar_full | rho | 2 | 0.702643 | 1/0/1 |
| occupancy_detection | 40% | jar_full | max_group_loss | 2 | 0.0101811 | 1/0/1 |
| occupancy_detection | 40% | jar_full_complementary | fixed_nmae | 2 | 0.00252868 | 0/0/2 |
| occupancy_detection | 40% | jar_full_complementary | remaining_nmae | 2 | 0.00420353 | 0/0/2 |
| occupancy_detection | 40% | jar_full_complementary | rho | 2 | -0.122703 | 1/0/1 |
| occupancy_detection | 40% | jar_full_complementary | max_group_loss | 2 | 0.00256989 | 1/0/1 |
| occupancy_detection | 40% | asts_jar | fixed_nmae | 2 | -0.00271898 | 2/0/0 |
| occupancy_detection | 40% | asts_jar | remaining_nmae | 2 | -0.00451986 | 2/0/0 |
| occupancy_detection | 40% | asts_jar | rho | 2 | -0.283538 | 1/0/1 |
| occupancy_detection | 40% | asts_jar | max_group_loss | 2 | -0.00806372 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | fixed_nmae | 2 | -0.00268854 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | remaining_nmae | 2 | -0.00446926 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | rho | 2 | -0.0363543 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | max_group_loss | 2 | -0.00947089 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.00233257 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.00387751 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | rho | 2 | 1.55105 | 0/0/2 |
| occupancy_detection | 40% | asts_jar_feedback | max_group_loss | 2 | -0.00190181 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.00213955 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.00355665 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | rho | 2 | -0.0673393 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.0082134 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.00067281 | 2/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.00111844 | 2/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | rho | 2 | -0.347898 | 2/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | -0.00427475 | 2/0/0 |
| room_occupancy | 40% | jar_full | fixed_nmae | 2 | 0.0978016 | 0/0/2 |
| room_occupancy | 40% | jar_full | remaining_nmae | 2 | 0.163003 | 0/0/2 |
| room_occupancy | 40% | jar_full | rho | 2 | -36863.8 | 2/0/0 |
| room_occupancy | 40% | jar_full | max_group_loss | 2 | 0.340027 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0885142 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | remaining_nmae | 2 | 0.147524 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | rho | 2 | -34416.4 | 2/0/0 |
| room_occupancy | 40% | jar_full_complementary | max_group_loss | 2 | 0.337441 | 0/0/2 |
| room_occupancy | 40% | asts_jar | fixed_nmae | 2 | 0.000636107 | 0/0/2 |
| room_occupancy | 40% | asts_jar | remaining_nmae | 2 | 0.00106018 | 0/0/2 |
| room_occupancy | 40% | asts_jar | rho | 2 | -15624.5 | 2/0/0 |
| room_occupancy | 40% | asts_jar | max_group_loss | 2 | 0.000487971 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | fixed_nmae | 2 | -0.00162544 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | remaining_nmae | 2 | -0.00270907 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | rho | 2 | -11285.5 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | max_group_loss | 2 | -0.00227277 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.00176975 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.00294958 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback | rho | 2 | -14347.7 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback | max_group_loss | 2 | 0.00298101 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.00488543 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.00814238 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_planned | rho | 2 | -13986.8 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.00681416 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.000999947 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.00166658 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | rho | 2 | -12554.3 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.0033446 | 0/0/2 |
| seoul_bike | 40% | jar_full | fixed_nmae | 2 | 0.128437 | 0/0/2 |
| seoul_bike | 40% | jar_full | remaining_nmae | 2 | 0.213873 | 0/0/2 |
| seoul_bike | 40% | jar_full | rho | 2 | 1.56551 | 0/0/2 |
| seoul_bike | 40% | jar_full | max_group_loss | 2 | 0.355267 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | fixed_nmae | 2 | 0.018678 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0311025 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | rho | 2 | 0.311427 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | max_group_loss | 2 | 0.0563753 | 0/0/2 |
| seoul_bike | 40% | asts_jar | fixed_nmae | 2 | -0.0109806 | 2/0/0 |
| seoul_bike | 40% | asts_jar | remaining_nmae | 2 | -0.0182848 | 2/0/0 |
| seoul_bike | 40% | asts_jar | rho | 2 | 0.602293 | 0/0/2 |
| seoul_bike | 40% | asts_jar | max_group_loss | 2 | -0.0556592 | 2/0/0 |
| seoul_bike | 40% | asts_jar_planned | fixed_nmae | 2 | 0.00661 | 0/0/2 |
| seoul_bike | 40% | asts_jar_planned | remaining_nmae | 2 | 0.011007 | 0/0/2 |
| seoul_bike | 40% | asts_jar_planned | rho | 2 | 0.118217 | 0/0/2 |
| seoul_bike | 40% | asts_jar_planned | max_group_loss | 2 | 0.028975 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.128812 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.214498 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | rho | 2 | 3.40207 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | max_group_loss | 2 | 0.208499 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | 0.0116895 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | 0.0194653 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_planned | rho | 2 | -0.0721939 | 1/0/1 |
| seoul_bike | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.0333501 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | 0.0239626 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | 0.0399025 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | rho | 2 | 0.218058 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.033975 | 0/0/2 |
| tetouan_power | 40% | jar_full | fixed_nmae | 2 | 0.120956 | 0/0/2 |
| tetouan_power | 40% | jar_full | remaining_nmae | 2 | 0.20136 | 0/0/2 |
| tetouan_power | 40% | jar_full | rho | 2 | 20.4758 | 0/0/2 |
| tetouan_power | 40% | jar_full | max_group_loss | 2 | 0.323504 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0491076 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0817513 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | rho | 2 | 2.34844 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | max_group_loss | 2 | 0.106361 | 0/0/2 |
| tetouan_power | 40% | asts_jar | fixed_nmae | 2 | -0.00860186 | 2/0/0 |
| tetouan_power | 40% | asts_jar | remaining_nmae | 2 | -0.0143199 | 2/0/0 |
| tetouan_power | 40% | asts_jar | rho | 2 | -1.15352 | 2/0/0 |
| tetouan_power | 40% | asts_jar | max_group_loss | 2 | -0.0238879 | 2/0/0 |
| tetouan_power | 40% | asts_jar_planned | fixed_nmae | 2 | 0.00159202 | 1/0/1 |
| tetouan_power | 40% | asts_jar_planned | remaining_nmae | 2 | 0.0026503 | 1/0/1 |
| tetouan_power | 40% | asts_jar_planned | rho | 2 | -0.331386 | 1/0/1 |
| tetouan_power | 40% | asts_jar_planned | max_group_loss | 2 | 0.00851397 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.00878579 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.014626 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | rho | 2 | 0.521352 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | max_group_loss | 2 | -0.00199533 | 2/0/0 |
| tetouan_power | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | 0.0167855 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | 0.0279435 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | rho | 2 | 1.29056 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.043589 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | 0.00638277 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | 0.0106257 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | rho | 2 | 0.526191 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.0165765 | 1/0/1 |

## 购买本身与重建更新的贡献

逐次购买的精确分解：初始 NMAE − 最终 NMAE = 新购位置的旧误差移除量 + 仍未购位置的误差改善量。两项使用同一个全表分母，并沿轨迹求和。前者是实测值回填直接消除的误差，后者可为负，表示重建更新损害了尚未购买部分。它们描述当前解码器下的实际轨迹；不能单独证明过拟合或因果机制。

| 数据集 | 预算 | 策略 | 初始 NMAE | 直接消除 | 未购部分改善 | 总改善 | 直接消除差值 vs Random | 未购改善差值 vs Random |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| har | 40% | random | 0.62623 | 0.200195 | 0.184719 | 0.384915 | — | — |
| har | 40% | jar_full | 0.62623 | 0.211464 | 0.16335 | 0.374814 | 0.0112687 | -0.0213695 |
| har | 40% | jar_full_complementary | 0.62623 | 0.198018 | 0.155745 | 0.353763 | -0.0021775 | -0.0289739 |
| har | 40% | asts_jar | 0.62623 | 0.209083 | 0.188962 | 0.398045 | 0.00888742 | 0.0042428 |
| har | 40% | asts_jar_planned | 0.62623 | 0.19145 | 0.197015 | 0.388464 | -0.00874567 | 0.0122954 |
| har | 40% | asts_jar_feedback | 0.62623 | 0.202797 | 0.201116 | 0.403913 | 0.00260154 | 0.0163971 |
| har | 40% | asts_jar_feedback_planned | 0.62623 | 0.193343 | 0.192496 | 0.385838 | -0.00685276 | 0.00777644 |
| har | 40% | asts_jar_feedback_complementary | 0.62623 | 0.190678 | 0.208108 | 0.398786 | -0.00951753 | 0.0233888 |
| metro_traffic | 40% | random | 0.530045 | 0.123667 | 0.296156 | 0.419824 | — | — |
| metro_traffic | 40% | jar_full | 0.530045 | 0.12459 | 0.286931 | 0.411521 | 0.000922803 | -0.00922518 |
| metro_traffic | 40% | jar_full_complementary | 0.530045 | 0.170417 | 0.243785 | 0.414202 | 0.0467495 | -0.0523708 |
| metro_traffic | 40% | asts_jar | 0.530045 | 0.205025 | 0.244057 | 0.449082 | 0.0813578 | -0.0520992 |
| metro_traffic | 40% | asts_jar_planned | 0.530045 | 0.129153 | 0.278843 | 0.407996 | 0.00548539 | -0.0173131 |
| metro_traffic | 40% | asts_jar_feedback | 0.530045 | 0.262309 | 0.216087 | 0.478395 | 0.138641 | -0.0800696 |
| metro_traffic | 40% | asts_jar_feedback_planned | 0.530045 | 0.132086 | 0.27844 | 0.410526 | 0.00841855 | -0.017716 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 0.530045 | 0.12101 | 0.27818 | 0.39919 | -0.00265796 | -0.0179758 |
| movement_rss | 40% | random | 0.719717 | 0.192674 | 0.270177 | 0.462851 | — | — |
| movement_rss | 40% | jar_full | 0.719717 | 0.21837 | 0.251322 | 0.469693 | 0.0256965 | -0.0188549 |
| movement_rss | 40% | jar_full_complementary | 0.719717 | 0.20911 | 0.255953 | 0.465063 | 0.0164368 | -0.0142246 |
| movement_rss | 40% | asts_jar | 0.719717 | 0.202601 | 0.219185 | 0.421786 | 0.00992713 | -0.0509925 |
| movement_rss | 40% | asts_jar_planned | 0.719717 | 0.200241 | 0.278901 | 0.479142 | 0.00756767 | 0.00872351 |
| movement_rss | 40% | asts_jar_feedback | 0.719717 | 0.211286 | 0.219594 | 0.430879 | 0.018612 | -0.0505837 |
| movement_rss | 40% | asts_jar_feedback_planned | 0.719717 | 0.199014 | 0.272902 | 0.471916 | 0.00634066 | 0.00272479 |
| movement_rss | 40% | asts_jar_feedback_complementary | 0.719717 | 0.193222 | 0.272956 | 0.466178 | 0.00054842 | 0.00277839 |
| occupancy_detection | 40% | random | 0.762542 | 0.0908742 | 0.645723 | 0.736598 | — | — |
| occupancy_detection | 40% | jar_full | 0.762542 | 0.204661 | 0.527013 | 0.731674 | 0.113786 | -0.11871 |
| occupancy_detection | 40% | jar_full_complementary | 0.762542 | 0.0996419 | 0.634427 | 0.734069 | 0.00876767 | -0.0112964 |
| occupancy_detection | 40% | asts_jar | 0.762542 | 0.112908 | 0.626409 | 0.739317 | 0.0220336 | -0.0193147 |
| occupancy_detection | 40% | asts_jar_planned | 0.762542 | 0.118934 | 0.620352 | 0.739286 | 0.0280601 | -0.0253716 |
| occupancy_detection | 40% | asts_jar_feedback | 0.762542 | 0.160143 | 0.578787 | 0.73893 | 0.069269 | -0.0669364 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 0.762542 | 0.154406 | 0.584332 | 0.738737 | 0.0635314 | -0.0613918 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 0.762542 | 0.0921888 | 0.645082 | 0.73727 | 0.00131453 | -0.00064172 |
| room_occupancy | 40% | random | 0.563173 | 0.0885717 | 0.437273 | 0.525845 | — | — |
| room_occupancy | 40% | jar_full | 0.563173 | 0.11389 | 0.314153 | 0.428043 | 0.0253179 | -0.12312 |
| room_occupancy | 40% | jar_full_complementary | 0.563173 | 0.045583 | 0.391747 | 0.437331 | -0.0429886 | -0.0455256 |
| room_occupancy | 40% | asts_jar | 0.563173 | 0.127727 | 0.397482 | 0.525209 | 0.0391548 | -0.0397909 |
| room_occupancy | 40% | asts_jar_planned | 0.563173 | 0.0919817 | 0.435488 | 0.52747 | 0.00341002 | -0.00178458 |
| room_occupancy | 40% | asts_jar_feedback | 0.563173 | 0.11851 | 0.409104 | 0.527614 | 0.0299383 | -0.0281686 |
| room_occupancy | 40% | asts_jar_feedback_planned | 0.563173 | 0.108435 | 0.422295 | 0.53073 | 0.0198636 | -0.0149781 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 0.563173 | 0.0667257 | 0.460119 | 0.526845 | -0.021846 | 0.022846 |
| seoul_bike | 40% | random | 0.730993 | 0.160006 | 0.424241 | 0.584247 | — | — |
| seoul_bike | 40% | jar_full | 0.730993 | 0.227483 | 0.228328 | 0.455811 | 0.067477 | -0.195914 |
| seoul_bike | 40% | jar_full_complementary | 0.730993 | 0.178681 | 0.386889 | 0.565569 | 0.0186743 | -0.0373523 |
| seoul_bike | 40% | asts_jar | 0.730993 | 0.222546 | 0.372682 | 0.595228 | 0.0625395 | -0.0515589 |
| seoul_bike | 40% | asts_jar_planned | 0.730993 | 0.170571 | 0.407067 | 0.577637 | 0.0105644 | -0.0171744 |
| seoul_bike | 40% | asts_jar_feedback | 0.730993 | 0.19747 | 0.257965 | 0.455435 | 0.0374641 | -0.166276 |
| seoul_bike | 40% | asts_jar_feedback_planned | 0.730993 | 0.167664 | 0.404894 | 0.572558 | 0.00765801 | -0.0193475 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 0.730993 | 0.156669 | 0.403616 | 0.560285 | -0.00333731 | -0.0206253 |
| tetouan_power | 40% | random | 0.514282 | 0.103647 | 0.335585 | 0.439231 | — | — |
| tetouan_power | 40% | jar_full | 0.514282 | 0.186326 | 0.13195 | 0.318276 | 0.082679 | -0.203635 |
| tetouan_power | 40% | jar_full_complementary | 0.514282 | 0.16689 | 0.223234 | 0.390124 | 0.0632431 | -0.112351 |
| tetouan_power | 40% | asts_jar | 0.514282 | 0.163751 | 0.284082 | 0.447833 | 0.060104 | -0.0515021 |
| tetouan_power | 40% | asts_jar_planned | 0.514282 | 0.131997 | 0.305642 | 0.437639 | 0.0283506 | -0.0299426 |
| tetouan_power | 40% | asts_jar_feedback | 0.514282 | 0.172647 | 0.257799 | 0.430446 | 0.0690002 | -0.077786 |
| tetouan_power | 40% | asts_jar_feedback_planned | 0.514282 | 0.11531 | 0.307136 | 0.422446 | 0.0116631 | -0.0284485 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 0.514282 | 0.111763 | 0.321086 | 0.432849 | 0.00811629 | -0.0144991 |

## 缺失模式与覆盖

列覆盖差是各列已购比例的最大值减最小值；空间 HHI 是按归一化坐标划为 4×4 格后，各格已购单元占比的平方和（空集为零）。它们用于描述购买是否集中，没有普适的最佳值。按组覆盖比例保存在 source_means.csv/summary.json。

| 数据集 | 预算 | 策略 | 已购条目比例 | 已购单元比例 | 列覆盖差 | 空间 HHI |
|---|---:|---|---:|---:|---:|---:|
| har | 40% | random | 0.398438 | 0.398438 | 0 | 0.257017 |
| har | 40% | jar_full | 0.398438 | 0.398438 | 0 | 0.282776 |
| har | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0 | 0.281046 |
| har | 40% | asts_jar | 0.398438 | 0.398438 | 0 | 0.254902 |
| har | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0 | 0.267589 |
| har | 40% | asts_jar_feedback | 0.398438 | 0.398438 | 0 | 0.251057 |
| har | 40% | asts_jar_feedback_planned | 0.398438 | 0.398438 | 0 | 0.288351 |
| har | 40% | asts_jar_feedback_complementary | 0.398438 | 0.398438 | 0 | 0.275855 |
| metro_traffic | 40% | random | 0.4 | 0.4 | 0.0722269 | 0.0712651 |
| metro_traffic | 40% | jar_full | 0.4 | 0.4 | 0.437145 | 0.0831718 |
| metro_traffic | 40% | jar_full_complementary | 0.4 | 0.4 | 0.428112 | 0.0844206 |
| metro_traffic | 40% | asts_jar | 0.4 | 0.4 | 0.432564 | 0.101214 |
| metro_traffic | 40% | asts_jar_planned | 0.4 | 0.4 | 0.146114 | 0.0991214 |
| metro_traffic | 40% | asts_jar_feedback | 0.4 | 0.4 | 1 | 0.192394 |
| metro_traffic | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0.329536 | 0.0968304 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0.423924 | 0.110225 |
| movement_rss | 40% | random | 0.391176 | 0.391176 | 0 | 0.274384 |
| movement_rss | 40% | jar_full | 0.391176 | 0.391176 | 0 | 0.346747 |
| movement_rss | 40% | jar_full_complementary | 0.391176 | 0.391176 | 0 | 0.285747 |
| movement_rss | 40% | asts_jar | 0.391176 | 0.391176 | 0 | 0.419862 |
| movement_rss | 40% | asts_jar_planned | 0.391176 | 0.391176 | 0 | 0.283681 |
| movement_rss | 40% | asts_jar_feedback | 0.391176 | 0.391176 | 0 | 0.431696 |
| movement_rss | 40% | asts_jar_feedback_planned | 0.391176 | 0.391176 | 0 | 0.3004 |
| movement_rss | 40% | asts_jar_feedback_complementary | 0.391176 | 0.391176 | 0 | 0.305094 |
| occupancy_detection | 40% | random | 0.398438 | 0.398438 | 0.0761719 | 0.0651192 |
| occupancy_detection | 40% | jar_full | 0.398438 | 0.398438 | 0.333984 | 0.0908665 |
| occupancy_detection | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0.216797 | 0.0842344 |
| occupancy_detection | 40% | asts_jar | 0.398438 | 0.398438 | 0.1875 | 0.0643983 |
| occupancy_detection | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0.123047 | 0.0747789 |
| occupancy_detection | 40% | asts_jar_feedback | 0.398438 | 0.398438 | 0.78125 | 0.101307 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 0.398438 | 0.398438 | 0.257812 | 0.0782391 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 0.398438 | 0.398438 | 0.103516 | 0.0670535 |
| room_occupancy | 40% | random | 0.4 | 0.4 | 0.429688 | 0.0726997 |
| room_occupancy | 40% | jar_full | 0.4 | 0.4 | 1 | 0.0985514 |
| room_occupancy | 40% | jar_full_complementary | 0.4 | 0.4 | 1 | 0.0949978 |
| room_occupancy | 40% | asts_jar | 0.4 | 0.4 | 0.65625 | 0.0701497 |
| room_occupancy | 40% | asts_jar_planned | 0.4 | 0.4 | 0.59375 | 0.0787218 |
| room_occupancy | 40% | asts_jar_feedback | 0.4 | 0.4 | 0.59375 | 0.0773655 |
| room_occupancy | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0.46875 | 0.0760091 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0.445312 | 0.0738932 |
| seoul_bike | 40% | random | 0.399471 | 0.399471 | 0.129464 | 0.0657441 |
| seoul_bike | 40% | jar_full | 0.399471 | 0.399471 | 0.647321 | 0.0973669 |
| seoul_bike | 40% | jar_full_complementary | 0.399471 | 0.399471 | 0.449405 | 0.0785286 |
| seoul_bike | 40% | asts_jar | 0.399471 | 0.399471 | 0.571429 | 0.0662964 |
| seoul_bike | 40% | asts_jar_planned | 0.399471 | 0.399471 | 0.144345 | 0.0691088 |
| seoul_bike | 40% | asts_jar_feedback | 0.399471 | 0.399471 | 1 | 0.069054 |
| seoul_bike | 40% | asts_jar_feedback_planned | 0.399471 | 0.399471 | 0.260417 | 0.0688649 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 0.399471 | 0.399471 | 0.261905 | 0.0704081 |
| tetouan_power | 40% | random | 0.399306 | 0.399306 | 0.123264 | 0.0638374 |
| tetouan_power | 40% | jar_full | 0.399306 | 0.399306 | 0.715278 | 0.0888823 |
| tetouan_power | 40% | jar_full_complementary | 0.399306 | 0.399306 | 0.736111 | 0.0840619 |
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
