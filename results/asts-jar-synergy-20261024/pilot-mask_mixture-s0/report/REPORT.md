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
| har | 40% | random | 2/2 | 2 | 4 | 0.24102 | 0.400657 | 7.21206 | 0.507935 | 51 |
| har | 40% | jar_full | 2/2 | 2 | 4 | 0.251542 | 0.418147 | 6.75981 | 0.500876 | 51 |
| har | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.267315 | 0.444367 | 7.30693 | 0.590932 | 51 |
| har | 40% | asts_jar | 2/2 | 2 | 4 | 0.227876 | 0.378807 | 7.51606 | 0.541702 | 51 |
| har | 40% | asts_jar_planned | 2/2 | 2 | 4 | 0.238575 | 0.396593 | 6.76122 | 0.565453 | 51 |
| har | 40% | asts_jar_feedback | 2/2 | 2 | 4 | 0.221952 | 0.368959 | 7.37106 | 0.526667 | 51 |
| har | 40% | asts_jar_feedback_planned | 2/2 | 2 | 4 | 0.240392 | 0.399613 | 7.7374 | 0.546859 | 51 |
| har | 40% | asts_jar_feedback_complementary | 2/2 | 2 | 4 | 0.227141 | 0.377586 | 6.50689 | 0.509816 | 51 |
| metro_traffic | 40% | random | 2/2 | 2 | 4 | 0.110546 | 0.184244 | 1784.67 | 0.267192 | 329 |
| metro_traffic | 40% | jar_full | 2/2 | 2 | 4 | 0.12431 | 0.207184 | 2667.83 | 0.347171 | 329 |
| metro_traffic | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.179456 | 0.299093 | 1322.79 | 0.462543 | 329 |
| metro_traffic | 40% | asts_jar | 2/2 | 2 | 4 | 0.0808043 | 0.134674 | 2288.6 | 0.140462 | 329 |
| metro_traffic | 40% | asts_jar_planned | 2/2 | 2 | 4 | 0.106136 | 0.176893 | 1870.91 | 0.277422 | 329 |
| metro_traffic | 40% | asts_jar_feedback | 2/2 | 2 | 4 | 0.0511678 | 0.0852796 | 3906.03 | 0.1005 | 329 |
| metro_traffic | 40% | asts_jar_feedback_planned | 2/2 | 2 | 4 | 0.122474 | 0.204124 | 1816.83 | 0.308136 | 329 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 2/2 | 2 | 4 | 0.116232 | 0.19372 | 2215.51 | 0.314757 | 329 |
| movement_rss | 40% | random | 2/2 | 1 | 4 | 0.257534 | 0.422976 | 2.28411 | 0.372373 | 17.5 |
| movement_rss | 40% | jar_full | 2/2 | 1 | 4 | 0.248509 | 0.408359 | 1.96258 | 0.373148 | 17.5 |
| movement_rss | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.250601 | 0.411477 | 1.90956 | 0.349075 | 17.5 |
| movement_rss | 40% | asts_jar | 2/2 | 1 | 4 | 0.299192 | 0.492834 | 2.73654 | 0.486771 | 17.5 |
| movement_rss | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.24374 | 0.400569 | 1.90902 | 0.344166 | 17.5 |
| movement_rss | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.289174 | 0.476174 | 2.59239 | 0.462979 | 17.5 |
| movement_rss | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.245256 | 0.402965 | 1.83713 | 0.332525 | 17.5 |
| movement_rss | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.254278 | 0.417492 | 1.85296 | 0.339849 | 17.5 |
| occupancy_detection | 40% | random | 2/2 | 1 | 4 | 0.0270153 | 0.0449085 | 4.61246 | 0.048435 | 204 |
| occupancy_detection | 40% | jar_full | 2/2 | 1 | 4 | 0.0413323 | 0.0687082 | 7.03949 | 0.073863 | 204 |
| occupancy_detection | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.0331537 | 0.0551126 | 5.89227 | 0.0585611 | 204 |
| occupancy_detection | 40% | asts_jar | 2/2 | 1 | 4 | 0.0242821 | 0.0403651 | 4.31555 | 0.0403255 | 204 |
| occupancy_detection | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.0243064 | 0.0404055 | 4.82241 | 0.0396724 | 204 |
| occupancy_detection | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.0246159 | 0.04092 | 6.10738 | 0.0472928 | 204 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.0245484 | 0.0408077 | 4.54031 | 0.0402573 | 204 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.0261143 | 0.0434109 | 4.50443 | 0.043508 | 204 |
| room_occupancy | 40% | random | 2/2 | 1 | 4 | 0.0373865 | 0.0623108 | 40400.6 | 0.0606163 | 120 |
| room_occupancy | 40% | jar_full | 2/2 | 1 | 4 | 0.1286 | 0.214333 | 3435.92 | 0.384636 | 120 |
| room_occupancy | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.126035 | 0.210058 | 6614.58 | 0.398275 | 120 |
| room_occupancy | 40% | asts_jar | 2/2 | 1 | 4 | 0.0383435 | 0.0639059 | 25963.9 | 0.0610624 | 120 |
| room_occupancy | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.0380763 | 0.0634605 | 36557.5 | 0.0625249 | 120 |
| room_occupancy | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.0359939 | 0.0599899 | 26755.2 | 0.064505 | 120 |
| room_occupancy | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.0337803 | 0.0563005 | 26453.8 | 0.0551576 | 120 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.036444 | 0.0607399 | 27543.9 | 0.0640109 | 120 |
| seoul_bike | 40% | random | 2/2 | 2 | 4 | 0.14786 | 0.246216 | 2.09576 | 0.242993 | 604 |
| seoul_bike | 40% | jar_full | 2/2 | 2 | 4 | 0.242886 | 0.404454 | 3.55629 | 0.530205 | 604 |
| seoul_bike | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.166991 | 0.278074 | 2.18841 | 0.316524 | 604 |
| seoul_bike | 40% | asts_jar | 2/2 | 2 | 4 | 0.135838 | 0.226197 | 2.67118 | 0.185629 | 604 |
| seoul_bike | 40% | asts_jar_planned | 2/2 | 2 | 4 | 0.154309 | 0.256955 | 2.05289 | 0.263711 | 604 |
| seoul_bike | 40% | asts_jar_feedback | 2/2 | 2 | 4 | 0.279244 | 0.464997 | 5.67122 | 0.464361 | 604 |
| seoul_bike | 40% | asts_jar_feedback_planned | 2/2 | 2 | 4 | 0.159066 | 0.264876 | 2.02339 | 0.276413 | 604 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 2/2 | 2 | 4 | 0.171107 | 0.284927 | 2.29394 | 0.276381 | 604 |
| tetouan_power | 40% | random | 2/2 | 1 | 4 | 0.0780392 | 0.129915 | 6.48808 | 0.113412 | 460 |
| tetouan_power | 40% | jar_full | 2/2 | 1 | 4 | 0.134654 | 0.224163 | 14.4028 | 0.26363 | 460 |
| tetouan_power | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.130197 | 0.216744 | 10.2819 | 0.203589 | 460 |
| tetouan_power | 40% | asts_jar | 2/2 | 1 | 4 | 0.0693534 | 0.115455 | 5.3016 | 0.0896582 | 460 |
| tetouan_power | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.0785923 | 0.130836 | 5.92754 | 0.12158 | 460 |
| tetouan_power | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.0855386 | 0.142399 | 6.85412 | 0.113038 | 460 |
| tetouan_power | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.0900896 | 0.149976 | 6.97362 | 0.154742 | 460 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.0830744 | 0.138297 | 6.87365 | 0.130519 | 460 |

## 相对 Random 的配对差值

差值 = 策略 − Random；负误差差值表示策略更好。胜/平/负按源记录内选择种子平均后判断，不是按单个选择种子计票。数值平局容差为 1e-10 + 1e-8 × 两个值绝对值的较大者。

| 数据集 | 预算 | 策略 | 指标 | 配对源数 | 平均差值 | 胜/平/负 |
|---|---:|---|---|---:|---:|---:|
| har | 40% | jar_full | fixed_nmae | 2 | 0.0105213 | 0/0/2 |
| har | 40% | jar_full | remaining_nmae | 2 | 0.01749 | 0/0/2 |
| har | 40% | jar_full | rho | 2 | -0.452254 | 1/0/1 |
| har | 40% | jar_full | max_group_loss | 2 | -0.00705906 | 1/0/1 |
| har | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0262943 | 0/0/2 |
| har | 40% | jar_full_complementary | remaining_nmae | 2 | 0.04371 | 0/0/2 |
| har | 40% | jar_full_complementary | rho | 2 | 0.0948683 | 0/0/2 |
| har | 40% | jar_full_complementary | max_group_loss | 2 | 0.0829972 | 0/0/2 |
| har | 40% | asts_jar | fixed_nmae | 2 | -0.0131446 | 2/0/0 |
| har | 40% | asts_jar | remaining_nmae | 2 | -0.0218507 | 2/0/0 |
| har | 40% | asts_jar | rho | 2 | 0.303991 | 0/0/2 |
| har | 40% | asts_jar | max_group_loss | 2 | 0.0337672 | 1/0/1 |
| har | 40% | asts_jar_planned | fixed_nmae | 2 | -0.00244499 | 1/0/1 |
| har | 40% | asts_jar_planned | remaining_nmae | 2 | -0.00406441 | 1/0/1 |
| har | 40% | asts_jar_planned | rho | 2 | -0.450842 | 1/0/1 |
| har | 40% | asts_jar_planned | max_group_loss | 2 | 0.0575181 | 0/0/2 |
| har | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.0190686 | 2/0/0 |
| har | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.0316984 | 2/0/0 |
| har | 40% | asts_jar_feedback | rho | 2 | 0.158996 | 1/0/1 |
| har | 40% | asts_jar_feedback | max_group_loss | 2 | 0.0187327 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.000628114 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.00104414 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | rho | 2 | 0.525338 | 0/0/2 |
| har | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.038924 | 0/0/2 |
| har | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.013879 | 1/0/1 |
| har | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.0230716 | 1/0/1 |
| har | 40% | asts_jar_feedback_complementary | rho | 2 | -0.705172 | 1/0/1 |
| har | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.00188156 | 0/0/2 |
| metro_traffic | 40% | jar_full | fixed_nmae | 2 | 0.0137639 | 1/0/1 |
| metro_traffic | 40% | jar_full | remaining_nmae | 2 | 0.0229398 | 1/0/1 |
| metro_traffic | 40% | jar_full | rho | 2 | 883.161 | 0/0/2 |
| metro_traffic | 40% | jar_full | max_group_loss | 2 | 0.0799795 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0689093 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | remaining_nmae | 2 | 0.114849 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | rho | 2 | -461.88 | 1/0/1 |
| metro_traffic | 40% | jar_full_complementary | max_group_loss | 2 | 0.195351 | 0/0/2 |
| metro_traffic | 40% | asts_jar | fixed_nmae | 2 | -0.029742 | 2/0/0 |
| metro_traffic | 40% | asts_jar | remaining_nmae | 2 | -0.0495701 | 2/0/0 |
| metro_traffic | 40% | asts_jar | rho | 2 | 503.928 | 0/0/2 |
| metro_traffic | 40% | asts_jar | max_group_loss | 2 | -0.12673 | 2/0/0 |
| metro_traffic | 40% | asts_jar_planned | fixed_nmae | 2 | -0.00441039 | 1/0/1 |
| metro_traffic | 40% | asts_jar_planned | remaining_nmae | 2 | -0.00735066 | 1/0/1 |
| metro_traffic | 40% | asts_jar_planned | rho | 2 | 86.2399 | 0/0/2 |
| metro_traffic | 40% | asts_jar_planned | max_group_loss | 2 | 0.0102305 | 1/0/1 |
| metro_traffic | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.0593785 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.0989642 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback | rho | 2 | 2121.36 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback | max_group_loss | 2 | -0.166691 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | 0.0119278 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | 0.0198797 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_planned | rho | 2 | 32.1611 | 1/0/1 |
| metro_traffic | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.0409445 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | 0.00568563 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | 0.00947605 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_complementary | rho | 2 | 430.843 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.0475658 | 0/0/2 |
| movement_rss | 40% | jar_full | fixed_nmae | 2 | -0.00902563 | 2/0/0 |
| movement_rss | 40% | jar_full | remaining_nmae | 2 | -0.0146169 | 2/0/0 |
| movement_rss | 40% | jar_full | rho | 2 | -0.321537 | 2/0/0 |
| movement_rss | 40% | jar_full | max_group_loss | 2 | 0.000774892 | 1/0/1 |
| movement_rss | 40% | jar_full_complementary | fixed_nmae | 2 | -0.00693326 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | remaining_nmae | 2 | -0.0114986 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | rho | 2 | -0.374549 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | max_group_loss | 2 | -0.0232984 | 1/0/1 |
| movement_rss | 40% | asts_jar | fixed_nmae | 2 | 0.0416574 | 1/0/1 |
| movement_rss | 40% | asts_jar | remaining_nmae | 2 | 0.0698583 | 1/0/1 |
| movement_rss | 40% | asts_jar | rho | 2 | 0.452425 | 1/0/1 |
| movement_rss | 40% | asts_jar | max_group_loss | 2 | 0.114398 | 1/0/1 |
| movement_rss | 40% | asts_jar_planned | fixed_nmae | 2 | -0.0137941 | 2/0/0 |
| movement_rss | 40% | asts_jar_planned | remaining_nmae | 2 | -0.0224068 | 2/0/0 |
| movement_rss | 40% | asts_jar_planned | rho | 2 | -0.375092 | 1/0/1 |
| movement_rss | 40% | asts_jar_planned | max_group_loss | 2 | -0.0282077 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.0316392 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.0531979 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | rho | 2 | 0.308272 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | max_group_loss | 2 | 0.090606 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.0122786 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.0200106 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | rho | 2 | -0.446988 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.0398481 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.00325634 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.00548407 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback_complementary | rho | 2 | -0.431156 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | -0.0325243 | 2/0/0 |
| occupancy_detection | 40% | jar_full | fixed_nmae | 2 | 0.014317 | 0/0/2 |
| occupancy_detection | 40% | jar_full | remaining_nmae | 2 | 0.0237997 | 0/0/2 |
| occupancy_detection | 40% | jar_full | rho | 2 | 2.42703 | 1/0/1 |
| occupancy_detection | 40% | jar_full | max_group_loss | 2 | 0.025428 | 1/0/1 |
| occupancy_detection | 40% | jar_full_complementary | fixed_nmae | 2 | 0.00613844 | 0/0/2 |
| occupancy_detection | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0102042 | 0/0/2 |
| occupancy_detection | 40% | jar_full_complementary | rho | 2 | 1.27981 | 1/0/1 |
| occupancy_detection | 40% | jar_full_complementary | max_group_loss | 2 | 0.0101262 | 1/0/1 |
| occupancy_detection | 40% | asts_jar | fixed_nmae | 2 | -0.00273312 | 2/0/0 |
| occupancy_detection | 40% | asts_jar | remaining_nmae | 2 | -0.00454337 | 2/0/0 |
| occupancy_detection | 40% | asts_jar | rho | 2 | -0.296912 | 1/0/1 |
| occupancy_detection | 40% | asts_jar | max_group_loss | 2 | -0.00810949 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | fixed_nmae | 2 | -0.00270881 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | remaining_nmae | 2 | -0.00450296 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | rho | 2 | 0.209951 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | max_group_loss | 2 | -0.00876255 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.00239933 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.0039885 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | rho | 2 | 1.49492 | 0/0/2 |
| occupancy_detection | 40% | asts_jar_feedback | max_group_loss | 2 | -0.00114221 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.00246685 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.00410075 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | rho | 2 | -0.0721502 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.0081777 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.00090091 | 2/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.00149762 | 2/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | rho | 2 | -0.108033 | 2/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | -0.00492698 | 2/0/0 |
| room_occupancy | 40% | jar_full | fixed_nmae | 2 | 0.0912132 | 0/0/2 |
| room_occupancy | 40% | jar_full | remaining_nmae | 2 | 0.152022 | 0/0/2 |
| room_occupancy | 40% | jar_full | rho | 2 | -36964.7 | 2/0/0 |
| room_occupancy | 40% | jar_full | max_group_loss | 2 | 0.32402 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | fixed_nmae | 2 | 0.088648 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | remaining_nmae | 2 | 0.147747 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | rho | 2 | -33786 | 2/0/0 |
| room_occupancy | 40% | jar_full_complementary | max_group_loss | 2 | 0.337659 | 0/0/2 |
| room_occupancy | 40% | asts_jar | fixed_nmae | 2 | 0.000957005 | 0/0/2 |
| room_occupancy | 40% | asts_jar | remaining_nmae | 2 | 0.00159501 | 0/0/2 |
| room_occupancy | 40% | asts_jar | rho | 2 | -14436.7 | 2/0/0 |
| room_occupancy | 40% | asts_jar | max_group_loss | 2 | 0.000446098 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | fixed_nmae | 2 | 0.000689824 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | remaining_nmae | 2 | 0.00114971 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | rho | 2 | -3843.06 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | max_group_loss | 2 | 0.00190856 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.00139258 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.00232096 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback | rho | 2 | -13645.4 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback | max_group_loss | 2 | 0.00388865 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.00360622 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.00601037 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_planned | rho | 2 | -13946.8 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.00545867 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.000942547 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.00157091 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | rho | 2 | -12856.6 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.00339455 | 0/0/2 |
| seoul_bike | 40% | jar_full | fixed_nmae | 2 | 0.0950264 | 0/0/2 |
| seoul_bike | 40% | jar_full | remaining_nmae | 2 | 0.158238 | 0/0/2 |
| seoul_bike | 40% | jar_full | rho | 2 | 1.46053 | 0/0/2 |
| seoul_bike | 40% | jar_full | max_group_loss | 2 | 0.287212 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0191315 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0318578 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | rho | 2 | 0.0926508 | 1/0/1 |
| seoul_bike | 40% | jar_full_complementary | max_group_loss | 2 | 0.0735316 | 0/0/2 |
| seoul_bike | 40% | asts_jar | fixed_nmae | 2 | -0.0120219 | 2/0/0 |
| seoul_bike | 40% | asts_jar | remaining_nmae | 2 | -0.0200188 | 2/0/0 |
| seoul_bike | 40% | asts_jar | rho | 2 | 0.575422 | 0/0/2 |
| seoul_bike | 40% | asts_jar | max_group_loss | 2 | -0.0573632 | 2/0/0 |
| seoul_bike | 40% | asts_jar_planned | fixed_nmae | 2 | 0.00644927 | 0/0/2 |
| seoul_bike | 40% | asts_jar_planned | remaining_nmae | 2 | 0.0107393 | 0/0/2 |
| seoul_bike | 40% | asts_jar_planned | rho | 2 | -0.0428695 | 1/0/1 |
| seoul_bike | 40% | asts_jar_planned | max_group_loss | 2 | 0.0207187 | 1/0/1 |
| seoul_bike | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.131385 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.218782 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | rho | 2 | 3.57546 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | max_group_loss | 2 | 0.221368 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | 0.0112061 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | 0.0186604 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_planned | rho | 2 | -0.0723643 | 1/0/1 |
| seoul_bike | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.0334202 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | 0.0232474 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | 0.0387116 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | rho | 2 | 0.198181 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.0333879 | 0/0/2 |
| tetouan_power | 40% | jar_full | fixed_nmae | 2 | 0.0566144 | 0/0/2 |
| tetouan_power | 40% | jar_full | remaining_nmae | 2 | 0.0942483 | 0/0/2 |
| tetouan_power | 40% | jar_full | rho | 2 | 7.91468 | 0/0/2 |
| tetouan_power | 40% | jar_full | max_group_loss | 2 | 0.150219 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0521578 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0868292 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | rho | 2 | 3.79385 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | max_group_loss | 2 | 0.0901776 | 0/0/2 |
| tetouan_power | 40% | asts_jar | fixed_nmae | 2 | -0.0086858 | 2/0/0 |
| tetouan_power | 40% | asts_jar | remaining_nmae | 2 | -0.0144596 | 2/0/0 |
| tetouan_power | 40% | asts_jar | rho | 2 | -1.18648 | 2/0/0 |
| tetouan_power | 40% | asts_jar | max_group_loss | 2 | -0.0237537 | 2/0/0 |
| tetouan_power | 40% | asts_jar_planned | fixed_nmae | 2 | 0.000553067 | 1/0/1 |
| tetouan_power | 40% | asts_jar_planned | remaining_nmae | 2 | 0.000920712 | 1/0/1 |
| tetouan_power | 40% | asts_jar_planned | rho | 2 | -0.560539 | 2/0/0 |
| tetouan_power | 40% | asts_jar_planned | max_group_loss | 2 | 0.0081678 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.00749937 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.0124845 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | rho | 2 | 0.366045 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | max_group_loss | 2 | -0.000373636 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | 0.0120504 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | 0.0200608 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | rho | 2 | 0.48554 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.0413297 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | 0.0050352 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | 0.00838231 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | rho | 2 | 0.385569 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.0171068 | 1/0/1 |

## 购买本身与重建更新的贡献

逐次购买的精确分解：初始 NMAE − 最终 NMAE = 新购位置的旧误差移除量 + 仍未购位置的误差改善量。两项使用同一个全表分母，并沿轨迹求和。前者是实测值回填直接消除的误差，后者可为负，表示重建更新损害了尚未购买部分。它们描述当前解码器下的实际轨迹；不能单独证明过拟合或因果机制。

| 数据集 | 预算 | 策略 | 初始 NMAE | 直接消除 | 未购部分改善 | 总改善 | 直接消除差值 vs Random | 未购改善差值 vs Random |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| har | 40% | random | 0.626797 | 0.200492 | 0.185284 | 0.385777 | — | — |
| har | 40% | jar_full | 0.626797 | 0.220937 | 0.154319 | 0.375256 | 0.0204446 | -0.0309659 |
| har | 40% | jar_full_complementary | 0.626797 | 0.195405 | 0.164077 | 0.359483 | -0.00508723 | -0.021207 |
| har | 40% | asts_jar | 0.626797 | 0.209154 | 0.189768 | 0.398921 | 0.00866127 | 0.00448331 |
| har | 40% | asts_jar_planned | 0.626797 | 0.193478 | 0.194744 | 0.388222 | -0.00701451 | 0.00945951 |
| har | 40% | asts_jar_feedback | 0.626797 | 0.203091 | 0.201754 | 0.404845 | 0.00259849 | 0.0164701 |
| har | 40% | asts_jar_feedback_planned | 0.626797 | 0.194068 | 0.192337 | 0.386405 | -0.00642484 | 0.00705295 |
| har | 40% | asts_jar_feedback_complementary | 0.626797 | 0.191047 | 0.208609 | 0.399656 | -0.0094454 | 0.0233244 |
| metro_traffic | 40% | random | 0.529401 | 0.123618 | 0.295237 | 0.418855 | — | — |
| metro_traffic | 40% | jar_full | 0.529401 | 0.151274 | 0.253817 | 0.405091 | 0.027656 | -0.0414199 |
| metro_traffic | 40% | jar_full_complementary | 0.529401 | 0.117743 | 0.232202 | 0.349946 | -0.00587492 | -0.0630344 |
| metro_traffic | 40% | asts_jar | 0.529401 | 0.205017 | 0.24358 | 0.448597 | 0.0813991 | -0.0516571 |
| metro_traffic | 40% | asts_jar_planned | 0.529401 | 0.136088 | 0.287177 | 0.423265 | 0.0124697 | -0.00805934 |
| metro_traffic | 40% | asts_jar_feedback | 0.529401 | 0.262383 | 0.21585 | 0.478233 | 0.138765 | -0.0793863 |
| metro_traffic | 40% | asts_jar_feedback_planned | 0.529401 | 0.140841 | 0.266086 | 0.406927 | 0.0172227 | -0.0291505 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 0.529401 | 0.126634 | 0.286536 | 0.413169 | 0.00301524 | -0.00870087 |
| movement_rss | 40% | random | 0.719031 | 0.192691 | 0.268805 | 0.461497 | — | — |
| movement_rss | 40% | jar_full | 0.719031 | 0.218842 | 0.251681 | 0.470522 | 0.0261501 | -0.0171245 |
| movement_rss | 40% | jar_full_complementary | 0.719031 | 0.219831 | 0.248599 | 0.46843 | 0.0271398 | -0.0202065 |
| movement_rss | 40% | asts_jar | 0.719031 | 0.202858 | 0.216981 | 0.419839 | 0.010167 | -0.0518244 |
| movement_rss | 40% | asts_jar_planned | 0.719031 | 0.20059 | 0.274701 | 0.475291 | 0.00789837 | 0.00589575 |
| movement_rss | 40% | asts_jar_feedback | 0.719031 | 0.211637 | 0.21822 | 0.429857 | 0.0189459 | -0.0505852 |
| movement_rss | 40% | asts_jar_feedback_planned | 0.719031 | 0.20134 | 0.272435 | 0.473775 | 0.00864866 | 0.00362992 |
| movement_rss | 40% | asts_jar_feedback_complementary | 0.719031 | 0.194627 | 0.270125 | 0.464753 | 0.00193606 | 0.00132027 |
| occupancy_detection | 40% | random | 0.743641 | 0.0892728 | 0.627353 | 0.716626 | — | — |
| occupancy_detection | 40% | jar_full | 0.743641 | 0.129292 | 0.573016 | 0.702309 | 0.0400196 | -0.0543367 |
| occupancy_detection | 40% | jar_full_complementary | 0.743641 | 0.10206 | 0.608427 | 0.710487 | 0.0127875 | -0.0189259 |
| occupancy_detection | 40% | asts_jar | 0.743641 | 0.111402 | 0.607957 | 0.719359 | 0.0221291 | -0.019396 |
| occupancy_detection | 40% | asts_jar_planned | 0.743641 | 0.130908 | 0.588426 | 0.719335 | 0.0416354 | -0.0389266 |
| occupancy_detection | 40% | asts_jar_feedback | 0.743641 | 0.159697 | 0.559328 | 0.719025 | 0.0704244 | -0.0680251 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 0.743641 | 0.153071 | 0.566021 | 0.719093 | 0.0637986 | -0.0613318 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 0.743641 | 0.0906464 | 0.62688 | 0.717527 | 0.00137363 | -0.000472717 |
| room_occupancy | 40% | random | 0.568919 | 0.0890418 | 0.442491 | 0.531532 | — | — |
| room_occupancy | 40% | jar_full | 0.568919 | 0.110909 | 0.32941 | 0.440319 | 0.0218673 | -0.11308 |
| room_occupancy | 40% | jar_full_complementary | 0.568919 | 0.046889 | 0.395995 | 0.442884 | -0.0421528 | -0.0464952 |
| room_occupancy | 40% | asts_jar | 0.568919 | 0.127988 | 0.402588 | 0.530575 | 0.0389458 | -0.0399028 |
| room_occupancy | 40% | asts_jar_planned | 0.568919 | 0.0934101 | 0.437432 | 0.530842 | 0.00436838 | -0.0050582 |
| room_occupancy | 40% | asts_jar_feedback | 0.568919 | 0.119013 | 0.413912 | 0.532925 | 0.0299709 | -0.0285783 |
| room_occupancy | 40% | asts_jar_feedback_planned | 0.568919 | 0.10546 | 0.429678 | 0.535139 | 0.0164187 | -0.0128125 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 0.568919 | 0.0668829 | 0.465592 | 0.532475 | -0.0221589 | 0.0231014 |
| seoul_bike | 40% | random | 0.729428 | 0.160744 | 0.420824 | 0.581568 | — | — |
| seoul_bike | 40% | jar_full | 0.729428 | 0.224312 | 0.26223 | 0.486542 | 0.0635677 | -0.158594 |
| seoul_bike | 40% | jar_full_complementary | 0.729428 | 0.182823 | 0.379614 | 0.562437 | 0.0220785 | -0.04121 |
| seoul_bike | 40% | asts_jar | 0.729428 | 0.22218 | 0.37141 | 0.59359 | 0.0614361 | -0.0494143 |
| seoul_bike | 40% | asts_jar_planned | 0.729428 | 0.169041 | 0.406078 | 0.575119 | 0.00829648 | -0.0147457 |
| seoul_bike | 40% | asts_jar_feedback | 0.729428 | 0.196641 | 0.253542 | 0.450184 | 0.0358971 | -0.167282 |
| seoul_bike | 40% | asts_jar_feedback_planned | 0.729428 | 0.167616 | 0.402747 | 0.570362 | 0.00687155 | -0.0180777 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 0.729428 | 0.156485 | 0.401836 | 0.558321 | -0.00425964 | -0.0189878 |
| tetouan_power | 40% | random | 0.516258 | 0.104606 | 0.333612 | 0.438218 | — | — |
| tetouan_power | 40% | jar_full | 0.516258 | 0.191933 | 0.189671 | 0.381604 | 0.0873266 | -0.143941 |
| tetouan_power | 40% | jar_full_complementary | 0.516258 | 0.193685 | 0.192375 | 0.386061 | 0.0890792 | -0.141237 |
| tetouan_power | 40% | asts_jar | 0.516258 | 0.163724 | 0.28318 | 0.446904 | 0.0591183 | -0.0504325 |
| tetouan_power | 40% | asts_jar_planned | 0.516258 | 0.132239 | 0.305427 | 0.437665 | 0.0276326 | -0.0281857 |
| tetouan_power | 40% | asts_jar_feedback | 0.516258 | 0.172883 | 0.257836 | 0.430719 | 0.0682773 | -0.0757767 |
| tetouan_power | 40% | asts_jar_feedback_planned | 0.516258 | 0.113396 | 0.312772 | 0.426168 | 0.00878973 | -0.0208401 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 0.516258 | 0.12007 | 0.313113 | 0.433183 | 0.0154638 | -0.020499 |

## 缺失模式与覆盖

列覆盖差是各列已购比例的最大值减最小值；空间 HHI 是按归一化坐标划为 4×4 格后，各格已购单元占比的平方和（空集为零）。它们用于描述购买是否集中，没有普适的最佳值。按组覆盖比例保存在 source_means.csv/summary.json。

| 数据集 | 预算 | 策略 | 已购条目比例 | 已购单元比例 | 列覆盖差 | 空间 HHI |
|---|---:|---|---:|---:|---:|---:|
| har | 40% | random | 0.398438 | 0.398438 | 0 | 0.257017 |
| har | 40% | jar_full | 0.398438 | 0.398438 | 0 | 0.305075 |
| har | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0 | 0.289889 |
| har | 40% | asts_jar | 0.398438 | 0.398438 | 0 | 0.254902 |
| har | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0 | 0.255863 |
| har | 40% | asts_jar_feedback | 0.398438 | 0.398438 | 0 | 0.251057 |
| har | 40% | asts_jar_feedback_planned | 0.398438 | 0.398438 | 0 | 0.288351 |
| har | 40% | asts_jar_feedback_complementary | 0.398438 | 0.398438 | 0 | 0.275855 |
| metro_traffic | 40% | random | 0.4 | 0.4 | 0.0722269 | 0.0712651 |
| metro_traffic | 40% | jar_full | 0.4 | 0.4 | 0.692462 | 0.0904039 |
| metro_traffic | 40% | jar_full_complementary | 0.4 | 0.4 | 0.893519 | 0.094305 |
| metro_traffic | 40% | asts_jar | 0.4 | 0.4 | 0.432564 | 0.101214 |
| metro_traffic | 40% | asts_jar_planned | 0.4 | 0.4 | 0.137847 | 0.080918 |
| metro_traffic | 40% | asts_jar_feedback | 0.4 | 0.4 | 1 | 0.192394 |
| metro_traffic | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0.131559 | 0.0813952 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0.400573 | 0.0993228 |
| movement_rss | 40% | random | 0.391176 | 0.391176 | 0 | 0.274384 |
| movement_rss | 40% | jar_full | 0.391176 | 0.391176 | 0 | 0.349846 |
| movement_rss | 40% | jar_full_complementary | 0.391176 | 0.391176 | 0 | 0.313078 |
| movement_rss | 40% | asts_jar | 0.391176 | 0.391176 | 0 | 0.419862 |
| movement_rss | 40% | asts_jar_planned | 0.391176 | 0.391176 | 0 | 0.28988 |
| movement_rss | 40% | asts_jar_feedback | 0.391176 | 0.391176 | 0 | 0.431696 |
| movement_rss | 40% | asts_jar_feedback_planned | 0.391176 | 0.391176 | 0 | 0.3004 |
| movement_rss | 40% | asts_jar_feedback_complementary | 0.391176 | 0.391176 | 0 | 0.29683 |
| occupancy_detection | 40% | random | 0.398438 | 0.398438 | 0.0761719 | 0.0651192 |
| occupancy_detection | 40% | jar_full | 0.398438 | 0.398438 | 0.179688 | 0.0908304 |
| occupancy_detection | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0.222656 | 0.0804378 |
| occupancy_detection | 40% | asts_jar | 0.398438 | 0.398438 | 0.1875 | 0.0643983 |
| occupancy_detection | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0.164062 | 0.0753917 |
| occupancy_detection | 40% | asts_jar_feedback | 0.398438 | 0.398438 | 0.78125 | 0.101307 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 0.398438 | 0.398438 | 0.257812 | 0.0782391 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 0.398438 | 0.398438 | 0.0800781 | 0.0656358 |
| room_occupancy | 40% | random | 0.4 | 0.4 | 0.429688 | 0.0726997 |
| room_occupancy | 40% | jar_full | 0.4 | 0.4 | 0.984375 | 0.0991753 |
| room_occupancy | 40% | jar_full_complementary | 0.4 | 0.4 | 0.992188 | 0.0951335 |
| room_occupancy | 40% | asts_jar | 0.4 | 0.4 | 0.65625 | 0.0701497 |
| room_occupancy | 40% | asts_jar_planned | 0.4 | 0.4 | 0.585938 | 0.0756836 |
| room_occupancy | 40% | asts_jar_feedback | 0.4 | 0.4 | 0.59375 | 0.0773655 |
| room_occupancy | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0.46875 | 0.0753581 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0.445312 | 0.0738932 |
| seoul_bike | 40% | random | 0.399471 | 0.399471 | 0.129464 | 0.0657441 |
| seoul_bike | 40% | jar_full | 0.399471 | 0.399471 | 0.464286 | 0.0916709 |
| seoul_bike | 40% | jar_full_complementary | 0.399471 | 0.399471 | 0.535714 | 0.0820605 |
| seoul_bike | 40% | asts_jar | 0.399471 | 0.399471 | 0.571429 | 0.0662964 |
| seoul_bike | 40% | asts_jar_planned | 0.399471 | 0.399471 | 0.15625 | 0.0683879 |
| seoul_bike | 40% | asts_jar_feedback | 0.399471 | 0.399471 | 1 | 0.069054 |
| seoul_bike | 40% | asts_jar_feedback_planned | 0.399471 | 0.399471 | 0.260417 | 0.0688649 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 0.399471 | 0.399471 | 0.261905 | 0.0704081 |
| tetouan_power | 40% | random | 0.399306 | 0.399306 | 0.123264 | 0.0638374 |
| tetouan_power | 40% | jar_full | 0.399306 | 0.399306 | 0.489583 | 0.0805506 |
| tetouan_power | 40% | jar_full_complementary | 0.399306 | 0.399306 | 0.645833 | 0.081302 |
| tetouan_power | 40% | asts_jar | 0.399306 | 0.399306 | 0.25 | 0.0643573 |
| tetouan_power | 40% | asts_jar_planned | 0.399306 | 0.399306 | 0.154514 | 0.0703474 |
| tetouan_power | 40% | asts_jar_feedback | 0.399306 | 0.399306 | 0.875 | 0.0742344 |
| tetouan_power | 40% | asts_jar_feedback_planned | 0.399306 | 0.399306 | 0.274306 | 0.0729584 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 0.399306 | 0.399306 | 0.348958 | 0.071276 |

## 缺失、失败与面板排除

排除的源记录-预算组合：0。完整主表条件于这些结果可用；故障原因和原始已完成证据保留，不能据此挑选有利源记录。

| 数据集 | 源记录 | 预算 | 不完整策略×种子 / 计划 |
|---|---|---:|---:|

| 数据集 | 源记录 | 种子 | 预算 | 策略 | 状态 | 原因 |
|---|---|---:|---:|---|---|---|
