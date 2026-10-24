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
| har | 40% | random | 2/2 | 2 | 4 | 0.241203 | 0.400961 | 7.22657 | 0.508266 | 51 |
| har | 40% | jar_full | 2/2 | 2 | 4 | 0.243236 | 0.40434 | 5.76959 | 0.478441 | 51 |
| har | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.269881 | 0.448633 | 7.17632 | 0.596796 | 51 |
| har | 40% | asts_jar | 2/2 | 2 | 4 | 0.228073 | 0.379134 | 7.52487 | 0.542739 | 51 |
| har | 40% | asts_jar_planned | 2/2 | 2 | 4 | 0.237536 | 0.394865 | 6.95462 | 0.563934 | 51 |
| har | 40% | asts_jar_feedback | 2/2 | 2 | 4 | 0.222075 | 0.369163 | 7.3892 | 0.527329 | 51 |
| har | 40% | asts_jar_feedback_planned | 2/2 | 2 | 4 | 0.240508 | 0.399806 | 7.76115 | 0.54772 | 51 |
| har | 40% | asts_jar_feedback_complementary | 2/2 | 2 | 4 | 0.223216 | 0.37106 | 6.56048 | 0.511657 | 51 |
| metro_traffic | 40% | random | 2/2 | 2 | 4 | 0.110468 | 0.184113 | 1891.51 | 0.267074 | 329 |
| metro_traffic | 40% | jar_full | 2/2 | 2 | 4 | 0.120184 | 0.200306 | 4706.01 | 0.313499 | 329 |
| metro_traffic | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.106425 | 0.177375 | 5879.52 | 0.330582 | 329 |
| metro_traffic | 40% | asts_jar | 2/2 | 2 | 4 | 0.0807502 | 0.134584 | 2494.89 | 0.14045 | 329 |
| metro_traffic | 40% | asts_jar_planned | 2/2 | 2 | 4 | 0.0994342 | 0.165724 | 2175.55 | 0.242701 | 329 |
| metro_traffic | 40% | asts_jar_feedback | 2/2 | 2 | 4 | 0.0512299 | 0.0853831 | 4104.63 | 0.100545 | 329 |
| metro_traffic | 40% | asts_jar_feedback_planned | 2/2 | 2 | 4 | 0.0814819 | 0.135803 | 3391.07 | 0.147355 | 329 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 2/2 | 2 | 4 | 0.1206 | 0.201 | 3010.95 | 0.365562 | 329 |
| movement_rss | 40% | random | 2/2 | 1 | 4 | 0.257517 | 0.422947 | 2.28398 | 0.372638 | 17.5 |
| movement_rss | 40% | jar_full | 2/2 | 1 | 4 | 0.248631 | 0.408554 | 1.96444 | 0.373524 | 17.5 |
| movement_rss | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.240946 | 0.395634 | 1.97803 | 0.362471 | 17.5 |
| movement_rss | 40% | asts_jar | 2/2 | 1 | 4 | 0.298584 | 0.491834 | 2.72625 | 0.48494 | 17.5 |
| movement_rss | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.24115 | 0.396252 | 1.8509 | 0.32355 | 17.5 |
| movement_rss | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.288862 | 0.475654 | 2.58232 | 0.461475 | 17.5 |
| movement_rss | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.248062 | 0.407507 | 1.85344 | 0.335118 | 17.5 |
| movement_rss | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.253949 | 0.416932 | 1.89182 | 0.340959 | 17.5 |
| occupancy_detection | 40% | random | 2/2 | 1 | 4 | 0.0259328 | 0.0431091 | 4.52901 | 0.0480874 | 204 |
| occupancy_detection | 40% | jar_full | 2/2 | 1 | 4 | 0.029287 | 0.048685 | 4.59307 | 0.0447108 | 204 |
| occupancy_detection | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.0300314 | 0.0499224 | 5.46033 | 0.0573831 | 204 |
| occupancy_detection | 40% | asts_jar | 2/2 | 1 | 4 | 0.0230481 | 0.0383138 | 4.23629 | 0.0400708 | 204 |
| occupancy_detection | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.0236892 | 0.0393794 | 4.81751 | 0.0396397 | 204 |
| occupancy_detection | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.0234087 | 0.0389132 | 6.03766 | 0.0455883 | 204 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.0239247 | 0.0397709 | 4.45036 | 0.0397717 | 204 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.0251077 | 0.0417375 | 4.42385 | 0.0433677 | 204 |
| room_occupancy | 40% | random | 2/2 | 1 | 4 | 0.0365441 | 0.0609069 | 38841.4 | 0.0606713 | 120 |
| room_occupancy | 40% | jar_full | 2/2 | 1 | 4 | 0.128238 | 0.213731 | 3934.27 | 0.38446 | 120 |
| room_occupancy | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.126723 | 0.211205 | 6056.08 | 0.403608 | 120 |
| room_occupancy | 40% | asts_jar | 2/2 | 1 | 4 | 0.0377159 | 0.0628599 | 27636.1 | 0.0598922 | 120 |
| room_occupancy | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.037516 | 0.0625267 | 37595.3 | 0.0618509 | 120 |
| room_occupancy | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.0354752 | 0.0591253 | 26312.2 | 0.0643084 | 120 |
| room_occupancy | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.038257 | 0.0637617 | 31438.8 | 0.0566961 | 120 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.035508 | 0.05918 | 26191.5 | 0.0631086 | 120 |
| seoul_bike | 40% | random | 2/2 | 2 | 4 | 0.147512 | 0.245636 | 2.08493 | 0.242772 | 604 |
| seoul_bike | 40% | jar_full | 2/2 | 2 | 4 | 0.230179 | 0.383293 | 3.82035 | 0.430617 | 604 |
| seoul_bike | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.202847 | 0.33778 | 2.47135 | 0.358208 | 604 |
| seoul_bike | 40% | asts_jar | 2/2 | 2 | 4 | 0.135382 | 0.225437 | 2.66616 | 0.185359 | 604 |
| seoul_bike | 40% | asts_jar_planned | 2/2 | 2 | 4 | 0.150114 | 0.249969 | 2.30443 | 0.242144 | 604 |
| seoul_bike | 40% | asts_jar_feedback | 2/2 | 2 | 4 | 0.27869 | 0.464075 | 5.66635 | 0.463962 | 604 |
| seoul_bike | 40% | asts_jar_feedback_planned | 2/2 | 2 | 4 | 0.161583 | 0.269068 | 2.08995 | 0.271859 | 604 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 2/2 | 2 | 4 | 0.170308 | 0.283597 | 2.2802 | 0.276309 | 604 |
| tetouan_power | 40% | random | 2/2 | 1 | 4 | 0.0785827 | 0.13082 | 6.61297 | 0.114072 | 460 |
| tetouan_power | 40% | jar_full | 2/2 | 1 | 4 | 0.122095 | 0.203257 | 14.0218 | 0.220911 | 460 |
| tetouan_power | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.117116 | 0.194968 | 8.78773 | 0.186883 | 460 |
| tetouan_power | 40% | asts_jar | 2/2 | 1 | 4 | 0.069344 | 0.11544 | 5.35244 | 0.0898139 | 460 |
| tetouan_power | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.0803782 | 0.133809 | 5.87734 | 0.125344 | 460 |
| tetouan_power | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.0858613 | 0.142937 | 7.36915 | 0.121724 | 460 |
| tetouan_power | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.0901218 | 0.150029 | 7.01341 | 0.154561 | 460 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.0832371 | 0.138568 | 7.01685 | 0.132485 | 460 |

## 相对 Random 的配对差值

差值 = 策略 − Random；负误差差值表示策略更好。胜/平/负按源记录内选择种子平均后判断，不是按单个选择种子计票。数值平局容差为 1e-10 + 1e-8 × 两个值绝对值的较大者。

| 数据集 | 预算 | 策略 | 指标 | 配对源数 | 平均差值 | 胜/平/负 |
|---|---:|---|---|---:|---:|---:|
| har | 40% | jar_full | fixed_nmae | 2 | 0.00203302 | 1/0/1 |
| har | 40% | jar_full | remaining_nmae | 2 | 0.00337956 | 1/0/1 |
| har | 40% | jar_full | rho | 2 | -1.45699 | 1/0/1 |
| har | 40% | jar_full | max_group_loss | 2 | -0.0298252 | 1/0/1 |
| har | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0286779 | 0/0/2 |
| har | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0476723 | 0/0/2 |
| har | 40% | jar_full_complementary | rho | 2 | -0.0502526 | 1/0/1 |
| har | 40% | jar_full_complementary | max_group_loss | 2 | 0.08853 | 0/0/2 |
| har | 40% | asts_jar | fixed_nmae | 2 | -0.0131301 | 2/0/0 |
| har | 40% | asts_jar | remaining_nmae | 2 | -0.0218267 | 2/0/0 |
| har | 40% | asts_jar | rho | 2 | 0.298293 | 0/0/2 |
| har | 40% | asts_jar | max_group_loss | 2 | 0.0344726 | 1/0/1 |
| har | 40% | asts_jar_planned | fixed_nmae | 2 | -0.00366722 | 1/0/1 |
| har | 40% | asts_jar_planned | remaining_nmae | 2 | -0.00609617 | 1/0/1 |
| har | 40% | asts_jar_planned | rho | 2 | -0.271949 | 1/0/1 |
| har | 40% | asts_jar_planned | max_group_loss | 2 | 0.0556674 | 0/0/2 |
| har | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.0191284 | 2/0/0 |
| har | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.0317978 | 2/0/0 |
| har | 40% | asts_jar_feedback | rho | 2 | 0.162626 | 1/0/1 |
| har | 40% | asts_jar_feedback | max_group_loss | 2 | 0.0190626 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.000694949 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.00115524 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | rho | 2 | 0.534578 | 0/0/2 |
| har | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.039454 | 0/0/2 |
| har | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.017987 | 1/0/1 |
| har | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.0299005 | 1/0/1 |
| har | 40% | asts_jar_feedback_complementary | rho | 2 | -0.666094 | 1/0/1 |
| har | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.00339029 | 0/0/2 |
| metro_traffic | 40% | jar_full | fixed_nmae | 2 | 0.00971589 | 1/0/1 |
| metro_traffic | 40% | jar_full | remaining_nmae | 2 | 0.0161932 | 1/0/1 |
| metro_traffic | 40% | jar_full | rho | 2 | 2814.51 | 0/0/2 |
| metro_traffic | 40% | jar_full | max_group_loss | 2 | 0.0464252 | 1/0/1 |
| metro_traffic | 40% | jar_full_complementary | fixed_nmae | 2 | -0.00404295 | 2/0/0 |
| metro_traffic | 40% | jar_full_complementary | remaining_nmae | 2 | -0.00673825 | 2/0/0 |
| metro_traffic | 40% | jar_full_complementary | rho | 2 | 3988.01 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | max_group_loss | 2 | 0.0635085 | 0/0/2 |
| metro_traffic | 40% | asts_jar | fixed_nmae | 2 | -0.0297175 | 2/0/0 |
| metro_traffic | 40% | asts_jar | remaining_nmae | 2 | -0.0495292 | 2/0/0 |
| metro_traffic | 40% | asts_jar | rho | 2 | 603.387 | 0/0/2 |
| metro_traffic | 40% | asts_jar | max_group_loss | 2 | -0.126624 | 2/0/0 |
| metro_traffic | 40% | asts_jar_planned | fixed_nmae | 2 | -0.0110336 | 1/0/1 |
| metro_traffic | 40% | asts_jar_planned | remaining_nmae | 2 | -0.0183893 | 1/0/1 |
| metro_traffic | 40% | asts_jar_planned | rho | 2 | 284.044 | 0/0/2 |
| metro_traffic | 40% | asts_jar_planned | max_group_loss | 2 | -0.0243733 | 1/0/1 |
| metro_traffic | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.0592379 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.0987298 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback | rho | 2 | 2213.12 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback | max_group_loss | 2 | -0.166529 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.0289859 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.0483098 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | rho | 2 | 1499.57 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.119719 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | 0.0101324 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | 0.0168874 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_complementary | rho | 2 | 1119.44 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.0984882 | 0/0/2 |
| movement_rss | 40% | jar_full | fixed_nmae | 2 | -0.00888602 | 2/0/0 |
| movement_rss | 40% | jar_full | remaining_nmae | 2 | -0.0143929 | 2/0/0 |
| movement_rss | 40% | jar_full | rho | 2 | -0.319543 | 2/0/0 |
| movement_rss | 40% | jar_full | max_group_loss | 2 | 0.000885655 | 1/0/1 |
| movement_rss | 40% | jar_full_complementary | fixed_nmae | 2 | -0.0165713 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | remaining_nmae | 2 | -0.0273129 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | rho | 2 | -0.305949 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | max_group_loss | 2 | -0.0101672 | 1/0/1 |
| movement_rss | 40% | asts_jar | fixed_nmae | 2 | 0.0410668 | 1/0/1 |
| movement_rss | 40% | asts_jar | remaining_nmae | 2 | 0.0688872 | 1/0/1 |
| movement_rss | 40% | asts_jar | rho | 2 | 0.442266 | 1/0/1 |
| movement_rss | 40% | asts_jar | max_group_loss | 2 | 0.112302 | 1/0/1 |
| movement_rss | 40% | asts_jar_planned | fixed_nmae | 2 | -0.0163676 | 2/0/0 |
| movement_rss | 40% | asts_jar_planned | remaining_nmae | 2 | -0.0266954 | 2/0/0 |
| movement_rss | 40% | asts_jar_planned | rho | 2 | -0.433079 | 2/0/0 |
| movement_rss | 40% | asts_jar_planned | max_group_loss | 2 | -0.0490878 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.0313453 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.0527067 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | rho | 2 | 0.298341 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | max_group_loss | 2 | 0.0888364 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.00945537 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.0154404 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | rho | 2 | -0.430541 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.0375197 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.00356819 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.00601474 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback_complementary | rho | 2 | -0.392166 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | -0.0316795 | 2/0/0 |
| occupancy_detection | 40% | jar_full | fixed_nmae | 2 | 0.00335423 | 0/0/2 |
| occupancy_detection | 40% | jar_full | remaining_nmae | 2 | 0.00557587 | 0/0/2 |
| occupancy_detection | 40% | jar_full | rho | 2 | 0.0640543 | 1/0/1 |
| occupancy_detection | 40% | jar_full | max_group_loss | 2 | -0.00337655 | 2/0/0 |
| occupancy_detection | 40% | jar_full_complementary | fixed_nmae | 2 | 0.00409861 | 0/0/2 |
| occupancy_detection | 40% | jar_full_complementary | remaining_nmae | 2 | 0.00681327 | 0/0/2 |
| occupancy_detection | 40% | jar_full_complementary | rho | 2 | 0.93132 | 1/0/1 |
| occupancy_detection | 40% | jar_full_complementary | max_group_loss | 2 | 0.00929572 | 1/0/1 |
| occupancy_detection | 40% | asts_jar | fixed_nmae | 2 | -0.00288468 | 2/0/0 |
| occupancy_detection | 40% | asts_jar | remaining_nmae | 2 | -0.00479531 | 2/0/0 |
| occupancy_detection | 40% | asts_jar | rho | 2 | -0.292727 | 1/0/1 |
| occupancy_detection | 40% | asts_jar | max_group_loss | 2 | -0.00801651 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | fixed_nmae | 2 | -0.00224363 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | remaining_nmae | 2 | -0.00372967 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | rho | 2 | 0.288494 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | max_group_loss | 2 | -0.0084477 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.00252412 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.00419594 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | rho | 2 | 1.50864 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | max_group_loss | 2 | -0.00249908 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.00200813 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.00333819 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | rho | 2 | -0.0786508 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.00831569 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.000825076 | 2/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.00137155 | 2/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | rho | 2 | -0.105162 | 2/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | -0.00471968 | 2/0/0 |
| room_occupancy | 40% | jar_full | fixed_nmae | 2 | 0.0916944 | 0/0/2 |
| room_occupancy | 40% | jar_full | remaining_nmae | 2 | 0.152824 | 0/0/2 |
| room_occupancy | 40% | jar_full | rho | 2 | -34907.2 | 2/0/0 |
| room_occupancy | 40% | jar_full | max_group_loss | 2 | 0.323789 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0901791 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | remaining_nmae | 2 | 0.150298 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | rho | 2 | -32785.4 | 2/0/0 |
| room_occupancy | 40% | jar_full_complementary | max_group_loss | 2 | 0.342937 | 0/0/2 |
| room_occupancy | 40% | asts_jar | fixed_nmae | 2 | 0.00117179 | 0/0/2 |
| room_occupancy | 40% | asts_jar | remaining_nmae | 2 | 0.00195299 | 0/0/2 |
| room_occupancy | 40% | asts_jar | rho | 2 | -11205.4 | 2/0/0 |
| room_occupancy | 40% | asts_jar | max_group_loss | 2 | -0.00077914 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | fixed_nmae | 2 | 0.000971907 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | remaining_nmae | 2 | 0.00161984 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | rho | 2 | -1246.14 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | max_group_loss | 2 | 0.00117956 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.00106894 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.00178157 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback | rho | 2 | -12529.3 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback | max_group_loss | 2 | 0.00363707 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | 0.00171288 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | 0.00285479 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback_planned | rho | 2 | -7402.63 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.00397527 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.00103609 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.00172682 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | rho | 2 | -12649.9 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.00243727 | 0/0/2 |
| seoul_bike | 40% | jar_full | fixed_nmae | 2 | 0.0826671 | 0/0/2 |
| seoul_bike | 40% | jar_full | remaining_nmae | 2 | 0.137657 | 0/0/2 |
| seoul_bike | 40% | jar_full | rho | 2 | 1.73542 | 0/0/2 |
| seoul_bike | 40% | jar_full | max_group_loss | 2 | 0.187844 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0553351 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0921438 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | rho | 2 | 0.386419 | 1/0/1 |
| seoul_bike | 40% | jar_full_complementary | max_group_loss | 2 | 0.115436 | 0/0/2 |
| seoul_bike | 40% | asts_jar | fixed_nmae | 2 | -0.0121302 | 2/0/0 |
| seoul_bike | 40% | asts_jar | remaining_nmae | 2 | -0.0201991 | 2/0/0 |
| seoul_bike | 40% | asts_jar | rho | 2 | 0.581224 | 0/0/2 |
| seoul_bike | 40% | asts_jar | max_group_loss | 2 | -0.0574135 | 2/0/0 |
| seoul_bike | 40% | asts_jar_planned | fixed_nmae | 2 | 0.00260205 | 1/0/1 |
| seoul_bike | 40% | asts_jar_planned | remaining_nmae | 2 | 0.00433293 | 1/0/1 |
| seoul_bike | 40% | asts_jar_planned | rho | 2 | 0.219497 | 0/0/2 |
| seoul_bike | 40% | asts_jar_planned | max_group_loss | 2 | -0.000628504 | 1/0/1 |
| seoul_bike | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.131179 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.218438 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | rho | 2 | 3.58141 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | max_group_loss | 2 | 0.221189 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | 0.0140712 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | 0.0234314 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_planned | rho | 2 | 0.00501447 | 1/0/1 |
| seoul_bike | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.0290866 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | 0.0227967 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | 0.037961 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | rho | 2 | 0.195268 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.0335366 | 0/0/2 |
| tetouan_power | 40% | jar_full | fixed_nmae | 2 | 0.0435124 | 0/0/2 |
| tetouan_power | 40% | jar_full | remaining_nmae | 2 | 0.0724369 | 0/0/2 |
| tetouan_power | 40% | jar_full | rho | 2 | 7.40887 | 0/0/2 |
| tetouan_power | 40% | jar_full | max_group_loss | 2 | 0.106839 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0385336 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0641484 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | rho | 2 | 2.17475 | 1/0/1 |
| tetouan_power | 40% | jar_full_complementary | max_group_loss | 2 | 0.0728105 | 0/0/2 |
| tetouan_power | 40% | asts_jar | fixed_nmae | 2 | -0.00923866 | 2/0/0 |
| tetouan_power | 40% | asts_jar | remaining_nmae | 2 | -0.01538 | 2/0/0 |
| tetouan_power | 40% | asts_jar | rho | 2 | -1.26054 | 2/0/0 |
| tetouan_power | 40% | asts_jar | max_group_loss | 2 | -0.0242583 | 2/0/0 |
| tetouan_power | 40% | asts_jar_planned | fixed_nmae | 2 | 0.00179553 | 1/0/1 |
| tetouan_power | 40% | asts_jar_planned | remaining_nmae | 2 | 0.00298909 | 1/0/1 |
| tetouan_power | 40% | asts_jar_planned | rho | 2 | -0.735632 | 2/0/0 |
| tetouan_power | 40% | asts_jar_planned | max_group_loss | 2 | 0.0112713 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.00727868 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.0121171 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | rho | 2 | 0.75618 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | max_group_loss | 2 | 0.00765206 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | 0.0115391 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | 0.0192096 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | rho | 2 | 0.400437 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.0404892 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | 0.00465449 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | 0.00774851 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | rho | 2 | 0.403879 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.0184125 | 1/0/1 |

## 购买本身与重建更新的贡献

逐次购买的精确分解：初始 NMAE − 最终 NMAE = 新购位置的旧误差移除量 + 仍未购位置的误差改善量。两项使用同一个全表分母，并沿轨迹求和。前者是实测值回填直接消除的误差，后者可为负，表示重建更新损害了尚未购买部分。它们描述当前解码器下的实际轨迹；不能单独证明过拟合或因果机制。

| 数据集 | 预算 | 策略 | 初始 NMAE | 直接消除 | 未购部分改善 | 总改善 | 直接消除差值 vs Random | 未购改善差值 vs Random |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| har | 40% | random | 0.626543 | 0.200435 | 0.184906 | 0.38534 | — | — |
| har | 40% | jar_full | 0.626543 | 0.221724 | 0.161584 | 0.383307 | 0.0212891 | -0.0233221 |
| har | 40% | jar_full_complementary | 0.626543 | 0.195276 | 0.161387 | 0.356662 | -0.00515903 | -0.0235188 |
| har | 40% | asts_jar | 0.626543 | 0.209178 | 0.189292 | 0.39847 | 0.00874332 | 0.00438683 |
| har | 40% | asts_jar_planned | 0.626543 | 0.191621 | 0.197386 | 0.389007 | -0.00881315 | 0.0124804 |
| har | 40% | asts_jar_feedback | 0.626543 | 0.203022 | 0.201447 | 0.404469 | 0.00258741 | 0.016541 |
| har | 40% | asts_jar_feedback_planned | 0.626543 | 0.193875 | 0.19216 | 0.386035 | -0.00655978 | 0.00725473 |
| har | 40% | asts_jar_feedback_complementary | 0.626543 | 0.190083 | 0.213244 | 0.403327 | -0.0103516 | 0.0283386 |
| metro_traffic | 40% | random | 0.530003 | 0.12362 | 0.295915 | 0.419535 | — | — |
| metro_traffic | 40% | jar_full | 0.530003 | 0.187911 | 0.221908 | 0.409819 | 0.0642906 | -0.0740065 |
| metro_traffic | 40% | jar_full_complementary | 0.530003 | 0.220732 | 0.202846 | 0.423578 | 0.0971114 | -0.0930685 |
| metro_traffic | 40% | asts_jar | 0.530003 | 0.205067 | 0.244185 | 0.449253 | 0.081447 | -0.0517295 |
| metro_traffic | 40% | asts_jar_planned | 0.530003 | 0.147994 | 0.282574 | 0.430569 | 0.0243739 | -0.0133403 |
| metro_traffic | 40% | asts_jar_feedback | 0.530003 | 0.262431 | 0.216342 | 0.478773 | 0.138811 | -0.0795727 |
| metro_traffic | 40% | asts_jar_feedback_planned | 0.530003 | 0.194098 | 0.254423 | 0.448521 | 0.0704777 | -0.0414918 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 0.530003 | 0.133392 | 0.27601 | 0.409403 | 0.00977191 | -0.0199043 |
| movement_rss | 40% | random | 0.719764 | 0.192751 | 0.269496 | 0.462247 | — | — |
| movement_rss | 40% | jar_full | 0.719764 | 0.218959 | 0.252174 | 0.471133 | 0.026208 | -0.017322 |
| movement_rss | 40% | jar_full_complementary | 0.719764 | 0.230656 | 0.248162 | 0.478818 | 0.0379044 | -0.0213331 |
| movement_rss | 40% | asts_jar | 0.719764 | 0.203002 | 0.218178 | 0.42118 | 0.010251 | -0.0513178 |
| movement_rss | 40% | asts_jar_planned | 0.719764 | 0.20053 | 0.278084 | 0.478614 | 0.00777895 | 0.00858862 |
| movement_rss | 40% | asts_jar_feedback | 0.719764 | 0.211727 | 0.219174 | 0.430902 | 0.0189761 | -0.0503214 |
| movement_rss | 40% | asts_jar_feedback_planned | 0.719764 | 0.199261 | 0.272441 | 0.471702 | 0.00651001 | 0.00294536 |
| movement_rss | 40% | asts_jar_feedback_complementary | 0.719764 | 0.193162 | 0.272653 | 0.465815 | 0.000410444 | 0.00315775 |
| occupancy_detection | 40% | random | 0.765287 | 0.0910806 | 0.648274 | 0.739354 | — | — |
| occupancy_detection | 40% | jar_full | 0.765287 | 0.13551 | 0.60049 | 0.736 | 0.0444289 | -0.0477832 |
| occupancy_detection | 40% | jar_full_complementary | 0.765287 | 0.0968575 | 0.638398 | 0.735256 | 0.00577694 | -0.00987555 |
| occupancy_detection | 40% | asts_jar | 0.765287 | 0.113017 | 0.629221 | 0.742239 | 0.0219368 | -0.0190521 |
| occupancy_detection | 40% | asts_jar_planned | 0.765287 | 0.13267 | 0.608928 | 0.741598 | 0.0415893 | -0.0393457 |
| occupancy_detection | 40% | asts_jar_feedback | 0.765287 | 0.160365 | 0.581513 | 0.741878 | 0.0692848 | -0.0667607 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 0.765287 | 0.154434 | 0.586928 | 0.741362 | 0.0633533 | -0.0613452 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 0.765287 | 0.0930733 | 0.647106 | 0.740179 | 0.00199272 | -0.00116765 |
| room_occupancy | 40% | random | 0.565981 | 0.0886557 | 0.440782 | 0.529437 | — | — |
| room_occupancy | 40% | jar_full | 0.565981 | 0.111045 | 0.326698 | 0.437743 | 0.022389 | -0.114083 |
| room_occupancy | 40% | jar_full_complementary | 0.565981 | 0.0450229 | 0.394235 | 0.439258 | -0.0436327 | -0.0465463 |
| room_occupancy | 40% | asts_jar | 0.565981 | 0.12755 | 0.400715 | 0.528265 | 0.0388946 | -0.0400664 |
| room_occupancy | 40% | asts_jar_planned | 0.565981 | 0.0926499 | 0.435815 | 0.528465 | 0.00399419 | -0.0049661 |
| room_occupancy | 40% | asts_jar_feedback | 0.565981 | 0.11845 | 0.412056 | 0.530506 | 0.0297941 | -0.0287252 |
| room_occupancy | 40% | asts_jar_feedback_planned | 0.565981 | 0.103808 | 0.423916 | 0.527724 | 0.0151522 | -0.0168651 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 0.565981 | 0.066396 | 0.464077 | 0.530473 | -0.0222597 | 0.0232958 |
| seoul_bike | 40% | random | 0.72909 | 0.160807 | 0.420772 | 0.581579 | — | — |
| seoul_bike | 40% | jar_full | 0.72909 | 0.226434 | 0.272478 | 0.498911 | 0.0656272 | -0.148294 |
| seoul_bike | 40% | jar_full_complementary | 0.72909 | 0.187047 | 0.339197 | 0.526243 | 0.0262401 | -0.0815751 |
| seoul_bike | 40% | asts_jar | 0.72909 | 0.222117 | 0.371591 | 0.593709 | 0.0613108 | -0.0491806 |
| seoul_bike | 40% | asts_jar_planned | 0.72909 | 0.181236 | 0.397741 | 0.578976 | 0.0204289 | -0.023031 |
| seoul_bike | 40% | asts_jar_feedback | 0.72909 | 0.196275 | 0.254125 | 0.4504 | 0.0354686 | -0.166647 |
| seoul_bike | 40% | asts_jar_feedback_planned | 0.72909 | 0.166937 | 0.40057 | 0.567507 | 0.00613061 | -0.0202018 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 0.72909 | 0.15617 | 0.402612 | 0.558782 | -0.00463684 | -0.0181598 |
| tetouan_power | 40% | random | 0.514211 | 0.104732 | 0.330897 | 0.435629 | — | — |
| tetouan_power | 40% | jar_full | 0.514211 | 0.16844 | 0.223676 | 0.392116 | 0.0637086 | -0.107221 |
| tetouan_power | 40% | jar_full_complementary | 0.514211 | 0.163316 | 0.233779 | 0.397095 | 0.0585843 | -0.0971179 |
| tetouan_power | 40% | asts_jar | 0.514211 | 0.16368 | 0.281188 | 0.444867 | 0.0589482 | -0.0497095 |
| tetouan_power | 40% | asts_jar_planned | 0.514211 | 0.121909 | 0.311925 | 0.433833 | 0.0171771 | -0.0189727 |
| tetouan_power | 40% | asts_jar_feedback | 0.514211 | 0.172631 | 0.25572 | 0.42835 | 0.067899 | -0.0751777 |
| tetouan_power | 40% | asts_jar_feedback_planned | 0.514211 | 0.113293 | 0.310797 | 0.42409 | 0.00856097 | -0.0201001 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 0.514211 | 0.119967 | 0.311007 | 0.430974 | 0.0152358 | -0.0198903 |

## 缺失模式与覆盖

列覆盖差是各列已购比例的最大值减最小值；空间 HHI 是按归一化坐标划为 4×4 格后，各格已购单元占比的平方和（空集为零）。它们用于描述购买是否集中，没有普适的最佳值。按组覆盖比例保存在 source_means.csv/summary.json。

| 数据集 | 预算 | 策略 | 已购条目比例 | 已购单元比例 | 列覆盖差 | 空间 HHI |
|---|---:|---|---:|---:|---:|---:|
| har | 40% | random | 0.398438 | 0.398438 | 0 | 0.257017 |
| har | 40% | jar_full | 0.398438 | 0.398438 | 0 | 0.294887 |
| har | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0 | 0.289889 |
| har | 40% | asts_jar | 0.398438 | 0.398438 | 0 | 0.254902 |
| har | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0 | 0.267589 |
| har | 40% | asts_jar_feedback | 0.398438 | 0.398438 | 0 | 0.251057 |
| har | 40% | asts_jar_feedback_planned | 0.398438 | 0.398438 | 0 | 0.288351 |
| har | 40% | asts_jar_feedback_complementary | 0.398438 | 0.398438 | 0 | 0.258747 |
| metro_traffic | 40% | random | 0.4 | 0.4 | 0.0722269 | 0.0712651 |
| metro_traffic | 40% | jar_full | 0.4 | 0.4 | 0.76687 | 0.0892915 |
| metro_traffic | 40% | jar_full_complementary | 0.4 | 0.4 | 0.857042 | 0.111857 |
| metro_traffic | 40% | asts_jar | 0.4 | 0.4 | 0.432564 | 0.101214 |
| metro_traffic | 40% | asts_jar_planned | 0.4 | 0.4 | 0.219251 | 0.092169 |
| metro_traffic | 40% | asts_jar_feedback | 0.4 | 0.4 | 1 | 0.192394 |
| metro_traffic | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0.675485 | 0.1364 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0.520117 | 0.119904 |
| movement_rss | 40% | random | 0.391176 | 0.391176 | 0 | 0.274384 |
| movement_rss | 40% | jar_full | 0.391176 | 0.391176 | 0 | 0.349846 |
| movement_rss | 40% | jar_full_complementary | 0.391176 | 0.391176 | 0 | 0.311904 |
| movement_rss | 40% | asts_jar | 0.391176 | 0.391176 | 0 | 0.419862 |
| movement_rss | 40% | asts_jar_planned | 0.391176 | 0.391176 | 0 | 0.283681 |
| movement_rss | 40% | asts_jar_feedback | 0.391176 | 0.391176 | 0 | 0.431696 |
| movement_rss | 40% | asts_jar_feedback_planned | 0.391176 | 0.391176 | 0 | 0.3004 |
| movement_rss | 40% | asts_jar_feedback_complementary | 0.391176 | 0.391176 | 0 | 0.305094 |
| occupancy_detection | 40% | random | 0.398438 | 0.398438 | 0.0761719 | 0.0651192 |
| occupancy_detection | 40% | jar_full | 0.398438 | 0.398438 | 0.253906 | 0.0835136 |
| occupancy_detection | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0.230469 | 0.0771218 |
| occupancy_detection | 40% | asts_jar | 0.398438 | 0.398438 | 0.1875 | 0.0643983 |
| occupancy_detection | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0.164062 | 0.0753917 |
| occupancy_detection | 40% | asts_jar_feedback | 0.398438 | 0.398438 | 0.78125 | 0.101307 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 0.398438 | 0.398438 | 0.257812 | 0.0782391 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 0.398438 | 0.398438 | 0.0800781 | 0.0656358 |
| room_occupancy | 40% | random | 0.4 | 0.4 | 0.429688 | 0.0726997 |
| room_occupancy | 40% | jar_full | 0.4 | 0.4 | 0.984375 | 0.0997043 |
| room_occupancy | 40% | jar_full_complementary | 0.4 | 0.4 | 1 | 0.0951877 |
| room_occupancy | 40% | asts_jar | 0.4 | 0.4 | 0.65625 | 0.0701497 |
| room_occupancy | 40% | asts_jar_planned | 0.4 | 0.4 | 0.585938 | 0.0756836 |
| room_occupancy | 40% | asts_jar_feedback | 0.4 | 0.4 | 0.59375 | 0.0773655 |
| room_occupancy | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0.53125 | 0.0753581 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0.445312 | 0.0738932 |
| seoul_bike | 40% | random | 0.399471 | 0.399471 | 0.129464 | 0.0657441 |
| seoul_bike | 40% | jar_full | 0.399471 | 0.399471 | 0.366071 | 0.0855664 |
| seoul_bike | 40% | jar_full_complementary | 0.399471 | 0.399471 | 0.5625 | 0.090103 |
| seoul_bike | 40% | asts_jar | 0.399471 | 0.399471 | 0.571429 | 0.0662964 |
| seoul_bike | 40% | asts_jar_planned | 0.399471 | 0.399471 | 0.199405 | 0.0683591 |
| seoul_bike | 40% | asts_jar_feedback | 0.399471 | 0.399471 | 1 | 0.069054 |
| seoul_bike | 40% | asts_jar_feedback_planned | 0.399471 | 0.399471 | 0.254464 | 0.0694131 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 0.399471 | 0.399471 | 0.261905 | 0.0704081 |
| tetouan_power | 40% | random | 0.399306 | 0.399306 | 0.123264 | 0.0638374 |
| tetouan_power | 40% | jar_full | 0.399306 | 0.399306 | 0.557292 | 0.0827647 |
| tetouan_power | 40% | jar_full_complementary | 0.399306 | 0.399306 | 0.5625 | 0.0832183 |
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
