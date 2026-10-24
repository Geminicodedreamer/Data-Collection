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
| har | 40% | random | 2/2 | 2 | 4 | 0.240814 | 0.400314 | 7.20837 | 0.506679 | 51 |
| har | 40% | jar_full | 2/2 | 2 | 4 | 0.250998 | 0.417244 | 5.2892 | 0.450653 | 51 |
| har | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.269612 | 0.448186 | 7.3102 | 0.603216 | 51 |
| har | 40% | asts_jar | 2/2 | 2 | 4 | 0.22766 | 0.378447 | 7.50475 | 0.538205 | 51 |
| har | 40% | asts_jar_planned | 2/2 | 2 | 4 | 0.237883 | 0.395442 | 6.98497 | 0.563764 | 51 |
| har | 40% | asts_jar_feedback | 2/2 | 2 | 4 | 0.221832 | 0.36876 | 7.34899 | 0.52525 | 51 |
| har | 40% | asts_jar_feedback_planned | 2/2 | 2 | 4 | 0.239742 | 0.398533 | 7.69346 | 0.544503 | 51 |
| har | 40% | asts_jar_feedback_complementary | 2/2 | 2 | 4 | 0.227225 | 0.377725 | 6.50912 | 0.509964 | 51 |
| metro_traffic | 40% | random | 2/2 | 2 | 4 | 0.110416 | 0.184026 | 1611.78 | 0.267432 | 329 |
| metro_traffic | 40% | jar_full | 2/2 | 2 | 4 | 0.130793 | 0.217989 | 2950.53 | 0.388491 | 329 |
| metro_traffic | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.131053 | 0.218421 | 1891.05 | 0.36941 | 329 |
| metro_traffic | 40% | asts_jar | 2/2 | 2 | 4 | 0.0810074 | 0.135012 | 2718.29 | 0.140899 | 329 |
| metro_traffic | 40% | asts_jar_planned | 2/2 | 2 | 4 | 0.106365 | 0.177275 | 2060.19 | 0.266314 | 329 |
| metro_traffic | 40% | asts_jar_feedback | 2/2 | 2 | 4 | 0.0515407 | 0.0859011 | 4753.99 | 0.100954 | 329 |
| metro_traffic | 40% | asts_jar_feedback_planned | 2/2 | 2 | 4 | 0.109834 | 0.183057 | 2232.03 | 0.242803 | 329 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 2/2 | 2 | 4 | 0.131111 | 0.218518 | 2364.01 | 0.373889 | 329 |
| movement_rss | 40% | random | 2/2 | 1 | 4 | 0.257714 | 0.423273 | 2.28404 | 0.373011 | 17.5 |
| movement_rss | 40% | jar_full | 2/2 | 1 | 4 | 0.249765 | 0.410488 | 1.87085 | 0.349065 | 17.5 |
| movement_rss | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.250631 | 0.411523 | 1.85304 | 0.351451 | 17.5 |
| movement_rss | 40% | asts_jar | 2/2 | 1 | 4 | 0.29799 | 0.490858 | 2.71813 | 0.483497 | 17.5 |
| movement_rss | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.24364 | 0.400401 | 1.90573 | 0.343905 | 17.5 |
| movement_rss | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.288379 | 0.474856 | 2.57386 | 0.459957 | 17.5 |
| movement_rss | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.246439 | 0.404931 | 1.83416 | 0.332002 | 17.5 |
| movement_rss | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.254467 | 0.41779 | 1.85266 | 0.340162 | 17.5 |
| occupancy_detection | 40% | random | 2/2 | 1 | 4 | 0.0263862 | 0.0438628 | 4.56276 | 0.0482313 | 204 |
| occupancy_detection | 40% | jar_full | 2/2 | 1 | 4 | 0.0386147 | 0.0641906 | 5.70232 | 0.0625634 | 204 |
| occupancy_detection | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.0320773 | 0.0533233 | 5.10191 | 0.0561134 | 204 |
| occupancy_detection | 40% | asts_jar | 2/2 | 1 | 4 | 0.0237531 | 0.0394857 | 4.28755 | 0.0400881 | 204 |
| occupancy_detection | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.0240745 | 0.0400199 | 4.66283 | 0.0419832 | 204 |
| occupancy_detection | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.0242271 | 0.0402737 | 6.09535 | 0.047316 | 204 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.0240585 | 0.0399934 | 4.35411 | 0.0380012 | 204 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.0253093 | 0.0420726 | 4.4182 | 0.043036 | 204 |
| room_occupancy | 40% | random | 2/2 | 1 | 4 | 0.0384052 | 0.0640087 | 41236.6 | 0.0619271 | 120 |
| room_occupancy | 40% | jar_full | 2/2 | 1 | 4 | 0.133893 | 0.223155 | 5080.33 | 0.401156 | 120 |
| room_occupancy | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.127545 | 0.212575 | 7581.08 | 0.403266 | 120 |
| room_occupancy | 40% | asts_jar | 2/2 | 1 | 4 | 0.0383078 | 0.0638464 | 25038.1 | 0.060286 | 120 |
| room_occupancy | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.0391364 | 0.0652273 | 37118.2 | 0.0635584 | 120 |
| room_occupancy | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.0368463 | 0.0614106 | 27218.4 | 0.0649973 | 120 |
| room_occupancy | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.0332626 | 0.0554377 | 27334.7 | 0.0548192 | 120 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.0372578 | 0.0620963 | 28712.1 | 0.0643577 | 120 |
| seoul_bike | 40% | random | 2/2 | 2 | 4 | 0.147068 | 0.244897 | 2.10902 | 0.242678 | 604 |
| seoul_bike | 40% | jar_full | 2/2 | 2 | 4 | 0.308501 | 0.513715 | 4.30166 | 0.804099 | 604 |
| seoul_bike | 40% | jar_full_complementary | 2/2 | 2 | 4 | 0.155626 | 0.259149 | 2.23091 | 0.281524 | 604 |
| seoul_bike | 40% | asts_jar | 2/2 | 2 | 4 | 0.13598 | 0.226434 | 2.71055 | 0.187201 | 604 |
| seoul_bike | 40% | asts_jar_planned | 2/2 | 2 | 4 | 0.153201 | 0.25511 | 2.07091 | 0.263904 | 604 |
| seoul_bike | 40% | asts_jar_feedback | 2/2 | 2 | 4 | 0.276812 | 0.460947 | 5.56839 | 0.455941 | 604 |
| seoul_bike | 40% | asts_jar_feedback_planned | 2/2 | 2 | 4 | 0.158765 | 0.264376 | 2.03825 | 0.275969 | 604 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 2/2 | 2 | 4 | 0.171016 | 0.284776 | 2.32541 | 0.276635 | 604 |
| tetouan_power | 40% | random | 2/2 | 1 | 4 | 0.0749823 | 0.124826 | 6.09519 | 0.110687 | 460 |
| tetouan_power | 40% | jar_full | 2/2 | 1 | 4 | 0.168048 | 0.279756 | 24.1806 | 0.399109 | 460 |
| tetouan_power | 40% | jar_full_complementary | 2/2 | 1 | 4 | 0.105767 | 0.176074 | 8.82073 | 0.182658 | 460 |
| tetouan_power | 40% | asts_jar | 2/2 | 1 | 4 | 0.0662064 | 0.110216 | 4.9432 | 0.0863799 | 460 |
| tetouan_power | 40% | asts_jar_planned | 2/2 | 1 | 4 | 0.0761441 | 0.12676 | 5.7564 | 0.118418 | 460 |
| tetouan_power | 40% | asts_jar_feedback | 2/2 | 1 | 4 | 0.0812492 | 0.135259 | 6.37984 | 0.104342 | 460 |
| tetouan_power | 40% | asts_jar_feedback_planned | 2/2 | 1 | 4 | 0.0914721 | 0.152277 | 7.37369 | 0.153702 | 460 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 2/2 | 1 | 4 | 0.0810157 | 0.13487 | 6.57242 | 0.126562 | 460 |

## 相对 Random 的配对差值

差值 = 策略 − Random；负误差差值表示策略更好。胜/平/负按源记录内选择种子平均后判断，不是按单个选择种子计票。数值平局容差为 1e-10 + 1e-8 × 两个值绝对值的较大者。

| 数据集 | 预算 | 策略 | 指标 | 配对源数 | 平均差值 | 胜/平/负 |
|---|---:|---|---|---:|---:|---:|
| har | 40% | jar_full | fixed_nmae | 2 | 0.0101844 | 0/0/2 |
| har | 40% | jar_full | remaining_nmae | 2 | 0.0169299 | 0/0/2 |
| har | 40% | jar_full | rho | 2 | -1.91917 | 1/0/1 |
| har | 40% | jar_full | max_group_loss | 2 | -0.0560262 | 1/0/1 |
| har | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0287979 | 0/0/2 |
| har | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0478718 | 0/0/2 |
| har | 40% | jar_full_complementary | rho | 2 | 0.101828 | 0/0/2 |
| har | 40% | jar_full_complementary | max_group_loss | 2 | 0.0965375 | 0/0/2 |
| har | 40% | asts_jar | fixed_nmae | 2 | -0.0131542 | 2/0/0 |
| har | 40% | asts_jar | remaining_nmae | 2 | -0.0218667 | 2/0/0 |
| har | 40% | asts_jar | rho | 2 | 0.296375 | 0/0/2 |
| har | 40% | asts_jar | max_group_loss | 2 | 0.0315263 | 1/0/1 |
| har | 40% | asts_jar_planned | fixed_nmae | 2 | -0.00293043 | 1/0/1 |
| har | 40% | asts_jar_planned | remaining_nmae | 2 | -0.00487137 | 1/0/1 |
| har | 40% | asts_jar_planned | rho | 2 | -0.223408 | 1/0/1 |
| har | 40% | asts_jar_planned | max_group_loss | 2 | 0.0570849 | 0/0/2 |
| har | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.0189815 | 2/0/0 |
| har | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.0315536 | 2/0/0 |
| har | 40% | asts_jar_feedback | rho | 2 | 0.140615 | 1/0/1 |
| har | 40% | asts_jar_feedback | max_group_loss | 2 | 0.0185711 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.00107147 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.00178114 | 1/0/1 |
| har | 40% | asts_jar_feedback_planned | rho | 2 | 0.485087 | 0/0/2 |
| har | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.0378239 | 0/0/2 |
| har | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.0135888 | 1/0/1 |
| har | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.0225893 | 1/0/1 |
| har | 40% | asts_jar_feedback_complementary | rho | 2 | -0.69925 | 1/0/1 |
| har | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.0032851 | 0/0/2 |
| metro_traffic | 40% | jar_full | fixed_nmae | 2 | 0.0203776 | 0/0/2 |
| metro_traffic | 40% | jar_full | remaining_nmae | 2 | 0.0339627 | 0/0/2 |
| metro_traffic | 40% | jar_full | rho | 2 | 1338.75 | 0/0/2 |
| metro_traffic | 40% | jar_full | max_group_loss | 2 | 0.121059 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0206371 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0343952 | 0/0/2 |
| metro_traffic | 40% | jar_full_complementary | rho | 2 | 279.264 | 1/0/1 |
| metro_traffic | 40% | jar_full_complementary | max_group_loss | 2 | 0.101979 | 0/0/2 |
| metro_traffic | 40% | asts_jar | fixed_nmae | 2 | -0.0294084 | 2/0/0 |
| metro_traffic | 40% | asts_jar | remaining_nmae | 2 | -0.049014 | 2/0/0 |
| metro_traffic | 40% | asts_jar | rho | 2 | 1106.51 | 0/0/2 |
| metro_traffic | 40% | asts_jar | max_group_loss | 2 | -0.126533 | 2/0/0 |
| metro_traffic | 40% | asts_jar_planned | fixed_nmae | 2 | -0.00405049 | 1/0/1 |
| metro_traffic | 40% | asts_jar_planned | remaining_nmae | 2 | -0.00675081 | 1/0/1 |
| metro_traffic | 40% | asts_jar_planned | rho | 2 | 448.407 | 0/0/2 |
| metro_traffic | 40% | asts_jar_planned | max_group_loss | 2 | -0.00111762 | 1/0/1 |
| metro_traffic | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.0588751 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.0981252 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback | rho | 2 | 3142.21 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback | max_group_loss | 2 | -0.166478 | 2/0/0 |
| metro_traffic | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.000581603 | 1/0/1 |
| metro_traffic | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.000969338 | 1/0/1 |
| metro_traffic | 40% | asts_jar_feedback_planned | rho | 2 | 620.251 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.0246284 | 1/0/1 |
| metro_traffic | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | 0.0206948 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | 0.0344913 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_complementary | rho | 2 | 752.233 | 0/0/2 |
| metro_traffic | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.106457 | 0/0/2 |
| movement_rss | 40% | jar_full | fixed_nmae | 2 | -0.00794925 | 1/0/1 |
| movement_rss | 40% | jar_full | remaining_nmae | 2 | -0.0127849 | 1/0/1 |
| movement_rss | 40% | jar_full | rho | 2 | -0.413185 | 2/0/0 |
| movement_rss | 40% | jar_full | max_group_loss | 2 | -0.0239454 | 1/0/1 |
| movement_rss | 40% | jar_full_complementary | fixed_nmae | 2 | -0.00708284 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | remaining_nmae | 2 | -0.01175 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | rho | 2 | -0.431003 | 2/0/0 |
| movement_rss | 40% | jar_full_complementary | max_group_loss | 2 | -0.0215596 | 1/0/1 |
| movement_rss | 40% | asts_jar | fixed_nmae | 2 | 0.0402756 | 1/0/1 |
| movement_rss | 40% | asts_jar | remaining_nmae | 2 | 0.0675853 | 1/0/1 |
| movement_rss | 40% | asts_jar | rho | 2 | 0.434093 | 1/0/1 |
| movement_rss | 40% | asts_jar | max_group_loss | 2 | 0.110486 | 1/0/1 |
| movement_rss | 40% | asts_jar_planned | fixed_nmae | 2 | -0.0140739 | 2/0/0 |
| movement_rss | 40% | asts_jar_planned | remaining_nmae | 2 | -0.0228721 | 2/0/0 |
| movement_rss | 40% | asts_jar_planned | rho | 2 | -0.378304 | 1/0/1 |
| movement_rss | 40% | asts_jar_planned | max_group_loss | 2 | -0.0291055 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.0306648 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.0515835 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | rho | 2 | 0.289817 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback | max_group_loss | 2 | 0.0869463 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.0112751 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.0183415 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | rho | 2 | -0.449883 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.041009 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.00324725 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.00548296 | 1/0/1 |
| movement_rss | 40% | asts_jar_feedback_complementary | rho | 2 | -0.431382 | 2/0/0 |
| movement_rss | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | -0.0328486 | 2/0/0 |
| occupancy_detection | 40% | jar_full | fixed_nmae | 2 | 0.0122285 | 0/0/2 |
| occupancy_detection | 40% | jar_full | remaining_nmae | 2 | 0.0203278 | 0/0/2 |
| occupancy_detection | 40% | jar_full | rho | 2 | 1.13956 | 1/0/1 |
| occupancy_detection | 40% | jar_full | max_group_loss | 2 | 0.0143321 | 1/0/1 |
| occupancy_detection | 40% | jar_full_complementary | fixed_nmae | 2 | 0.00569109 | 0/0/2 |
| occupancy_detection | 40% | jar_full_complementary | remaining_nmae | 2 | 0.00946052 | 0/0/2 |
| occupancy_detection | 40% | jar_full_complementary | rho | 2 | 0.539153 | 1/0/1 |
| occupancy_detection | 40% | jar_full_complementary | max_group_loss | 2 | 0.00788209 | 1/0/1 |
| occupancy_detection | 40% | asts_jar | fixed_nmae | 2 | -0.00263313 | 2/0/0 |
| occupancy_detection | 40% | asts_jar | remaining_nmae | 2 | -0.00437715 | 2/0/0 |
| occupancy_detection | 40% | asts_jar | rho | 2 | -0.275212 | 1/0/1 |
| occupancy_detection | 40% | asts_jar | max_group_loss | 2 | -0.00814316 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | fixed_nmae | 2 | -0.00231174 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | remaining_nmae | 2 | -0.00384289 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | rho | 2 | 0.100075 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_planned | max_group_loss | 2 | -0.00624814 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.00215908 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.00358912 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback | rho | 2 | 1.53259 | 0/0/2 |
| occupancy_detection | 40% | asts_jar_feedback | max_group_loss | 2 | -0.00091532 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.00232767 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.00386938 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | rho | 2 | -0.208653 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.0102301 | 1/0/1 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.00107691 | 2/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.00179019 | 2/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | rho | 2 | -0.144556 | 2/0/0 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | -0.00519528 | 2/0/0 |
| room_occupancy | 40% | jar_full | fixed_nmae | 2 | 0.0954876 | 0/0/2 |
| room_occupancy | 40% | jar_full | remaining_nmae | 2 | 0.159146 | 0/0/2 |
| room_occupancy | 40% | jar_full | rho | 2 | -36156.3 | 2/0/0 |
| room_occupancy | 40% | jar_full | max_group_loss | 2 | 0.339229 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0891399 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | remaining_nmae | 2 | 0.148567 | 0/0/2 |
| room_occupancy | 40% | jar_full_complementary | rho | 2 | -33655.5 | 2/0/0 |
| room_occupancy | 40% | jar_full_complementary | max_group_loss | 2 | 0.341339 | 0/0/2 |
| room_occupancy | 40% | asts_jar | fixed_nmae | 2 | -9.73971e-05 | 1/0/1 |
| room_occupancy | 40% | asts_jar | remaining_nmae | 2 | -0.000162328 | 1/0/1 |
| room_occupancy | 40% | asts_jar | rho | 2 | -16198.5 | 2/0/0 |
| room_occupancy | 40% | asts_jar | max_group_loss | 2 | -0.00164102 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | fixed_nmae | 2 | 0.000731166 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | remaining_nmae | 2 | 0.00121861 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | rho | 2 | -4118.48 | 1/0/1 |
| room_occupancy | 40% | asts_jar_planned | max_group_loss | 2 | 0.00163132 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback | fixed_nmae | 2 | -0.0015589 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback | remaining_nmae | 2 | -0.00259816 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback | rho | 2 | -14018.2 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback | max_group_loss | 2 | 0.00307029 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | -0.00514261 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | -0.00857102 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_planned | rho | 2 | -13901.9 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_planned | max_group_loss | 2 | -0.00710785 | 1/0/1 |
| room_occupancy | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | -0.00114749 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | -0.00191248 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | rho | 2 | -12524.5 | 2/0/0 |
| room_occupancy | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.00243063 | 0/0/2 |
| seoul_bike | 40% | jar_full | fixed_nmae | 2 | 0.161433 | 0/0/2 |
| seoul_bike | 40% | jar_full | remaining_nmae | 2 | 0.268818 | 0/0/2 |
| seoul_bike | 40% | jar_full | rho | 2 | 2.19263 | 0/0/2 |
| seoul_bike | 40% | jar_full | max_group_loss | 2 | 0.561421 | 0/0/2 |
| seoul_bike | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0085583 | 1/0/1 |
| seoul_bike | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0142513 | 1/0/1 |
| seoul_bike | 40% | jar_full_complementary | rho | 2 | 0.121888 | 1/0/1 |
| seoul_bike | 40% | jar_full_complementary | max_group_loss | 2 | 0.0388458 | 0/0/2 |
| seoul_bike | 40% | asts_jar | fixed_nmae | 2 | -0.0110878 | 2/0/0 |
| seoul_bike | 40% | asts_jar | remaining_nmae | 2 | -0.0184634 | 2/0/0 |
| seoul_bike | 40% | asts_jar | rho | 2 | 0.601527 | 0/0/2 |
| seoul_bike | 40% | asts_jar | max_group_loss | 2 | -0.0554769 | 2/0/0 |
| seoul_bike | 40% | asts_jar_planned | fixed_nmae | 2 | 0.00613283 | 0/0/2 |
| seoul_bike | 40% | asts_jar_planned | remaining_nmae | 2 | 0.0102124 | 0/0/2 |
| seoul_bike | 40% | asts_jar_planned | rho | 2 | -0.038115 | 1/0/1 |
| seoul_bike | 40% | asts_jar_planned | max_group_loss | 2 | 0.0212265 | 1/0/1 |
| seoul_bike | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.129744 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.21605 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | rho | 2 | 3.45937 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback | max_group_loss | 2 | 0.213263 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | 0.0116972 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | 0.0194782 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_planned | rho | 2 | -0.0707748 | 1/0/1 |
| seoul_bike | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.0332916 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | 0.0239484 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | 0.0398788 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | rho | 2 | 0.21639 | 0/0/2 |
| seoul_bike | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.0339577 | 0/0/2 |
| tetouan_power | 40% | jar_full | fixed_nmae | 2 | 0.0930654 | 0/0/2 |
| tetouan_power | 40% | jar_full | remaining_nmae | 2 | 0.15493 | 0/0/2 |
| tetouan_power | 40% | jar_full | rho | 2 | 18.0855 | 0/0/2 |
| tetouan_power | 40% | jar_full | max_group_loss | 2 | 0.288422 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | fixed_nmae | 2 | 0.0307844 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | remaining_nmae | 2 | 0.0512481 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | rho | 2 | 2.72554 | 0/0/2 |
| tetouan_power | 40% | jar_full_complementary | max_group_loss | 2 | 0.0719707 | 0/0/2 |
| tetouan_power | 40% | asts_jar | fixed_nmae | 2 | -0.00877587 | 2/0/0 |
| tetouan_power | 40% | asts_jar | remaining_nmae | 2 | -0.0146095 | 2/0/0 |
| tetouan_power | 40% | asts_jar | rho | 2 | -1.15199 | 2/0/0 |
| tetouan_power | 40% | asts_jar | max_group_loss | 2 | -0.0243072 | 2/0/0 |
| tetouan_power | 40% | asts_jar_planned | fixed_nmae | 2 | 0.00116185 | 1/0/1 |
| tetouan_power | 40% | asts_jar_planned | remaining_nmae | 2 | 0.00193418 | 1/0/1 |
| tetouan_power | 40% | asts_jar_planned | rho | 2 | -0.338796 | 1/0/1 |
| tetouan_power | 40% | asts_jar_planned | max_group_loss | 2 | 0.00773128 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback | fixed_nmae | 2 | 0.0062669 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | remaining_nmae | 2 | 0.0104328 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | rho | 2 | 0.284651 | 0/0/2 |
| tetouan_power | 40% | asts_jar_feedback | max_group_loss | 2 | -0.00634536 | 2/0/0 |
| tetouan_power | 40% | asts_jar_feedback_planned | fixed_nmae | 2 | 0.0164898 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | remaining_nmae | 2 | 0.0274512 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | rho | 2 | 1.2785 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_planned | max_group_loss | 2 | 0.0430147 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | fixed_nmae | 2 | 0.0060334 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | remaining_nmae | 2 | 0.010044 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | rho | 2 | 0.47723 | 1/0/1 |
| tetouan_power | 40% | asts_jar_feedback_complementary | max_group_loss | 2 | 0.015875 | 1/0/1 |

## 购买本身与重建更新的贡献

逐次购买的精确分解：初始 NMAE − 最终 NMAE = 新购位置的旧误差移除量 + 仍未购位置的误差改善量。两项使用同一个全表分母，并沿轨迹求和。前者是实测值回填直接消除的误差，后者可为负，表示重建更新损害了尚未购买部分。它们描述当前解码器下的实际轨迹；不能单独证明过拟合或因果机制。

| 数据集 | 预算 | 策略 | 初始 NMAE | 直接消除 | 未购部分改善 | 总改善 | 直接消除差值 vs Random | 未购改善差值 vs Random |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| har | 40% | random | 0.625944 | 0.200087 | 0.185043 | 0.38513 | — | — |
| har | 40% | jar_full | 0.625944 | 0.207052 | 0.167894 | 0.374946 | 0.00696448 | -0.0171489 |
| har | 40% | jar_full_complementary | 0.625944 | 0.193503 | 0.162829 | 0.356332 | -0.00658403 | -0.0222139 |
| har | 40% | asts_jar | 0.625944 | 0.208753 | 0.189531 | 0.398284 | 0.00866531 | 0.00448888 |
| har | 40% | asts_jar_planned | 0.625944 | 0.191101 | 0.19696 | 0.38806 | -0.00898659 | 0.011917 |
| har | 40% | asts_jar_feedback | 0.625944 | 0.202497 | 0.201614 | 0.404111 | 0.00240975 | 0.0165717 |
| har | 40% | asts_jar_feedback_planned | 0.625944 | 0.193253 | 0.192948 | 0.386201 | -0.00683423 | 0.0079057 |
| har | 40% | asts_jar_feedback_complementary | 0.625944 | 0.190767 | 0.207952 | 0.398719 | -0.00932054 | 0.0229094 |
| metro_traffic | 40% | random | 0.529708 | 0.123702 | 0.29559 | 0.419292 | — | — |
| metro_traffic | 40% | jar_full | 0.529708 | 0.158372 | 0.240542 | 0.398914 | 0.0346703 | -0.055048 |
| metro_traffic | 40% | jar_full_complementary | 0.529708 | 0.1464 | 0.252255 | 0.398655 | 0.0226982 | -0.0433353 |
| metro_traffic | 40% | asts_jar | 0.529708 | 0.204975 | 0.243726 | 0.4487 | 0.0812727 | -0.0518643 |
| metro_traffic | 40% | asts_jar_planned | 0.529708 | 0.14067 | 0.282672 | 0.423342 | 0.0169686 | -0.0129181 |
| metro_traffic | 40% | asts_jar_feedback | 0.529708 | 0.262209 | 0.215958 | 0.478167 | 0.138507 | -0.0796316 |
| metro_traffic | 40% | asts_jar_feedback_planned | 0.529708 | 0.140792 | 0.279082 | 0.419874 | 0.0170899 | -0.0165083 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 0.529708 | 0.121003 | 0.277594 | 0.398597 | -0.00269835 | -0.0179964 |
| movement_rss | 40% | random | 0.717992 | 0.192474 | 0.267804 | 0.460278 | — | — |
| movement_rss | 40% | jar_full | 0.717992 | 0.21511 | 0.253117 | 0.468227 | 0.0226361 | -0.0146868 |
| movement_rss | 40% | jar_full_complementary | 0.717992 | 0.209017 | 0.258344 | 0.467361 | 0.0165429 | -0.00946009 |
| movement_rss | 40% | asts_jar | 0.717992 | 0.203041 | 0.216961 | 0.420002 | 0.0105671 | -0.0508427 |
| movement_rss | 40% | asts_jar_planned | 0.717992 | 0.200199 | 0.274153 | 0.474352 | 0.0077252 | 0.00634873 |
| movement_rss | 40% | asts_jar_feedback | 0.717992 | 0.21167 | 0.217943 | 0.429613 | 0.0191962 | -0.049861 |
| movement_rss | 40% | asts_jar_feedback_planned | 0.717992 | 0.199822 | 0.271731 | 0.471553 | 0.00734804 | 0.00392703 |
| movement_rss | 40% | asts_jar_feedback_complementary | 0.717992 | 0.19461 | 0.268915 | 0.463525 | 0.00213582 | 0.00111143 |
| occupancy_detection | 40% | random | 0.740634 | 0.0887965 | 0.625452 | 0.714248 | — | — |
| occupancy_detection | 40% | jar_full | 0.740634 | 0.194471 | 0.507548 | 0.70202 | 0.105675 | -0.117903 |
| occupancy_detection | 40% | jar_full_complementary | 0.740634 | 0.0987036 | 0.609853 | 0.708557 | 0.00990706 | -0.0155981 |
| occupancy_detection | 40% | asts_jar | 0.740634 | 0.11119 | 0.605691 | 0.716881 | 0.0223937 | -0.0197606 |
| occupancy_detection | 40% | asts_jar_planned | 0.740634 | 0.104977 | 0.611583 | 0.71656 | 0.01618 | -0.0138683 |
| occupancy_detection | 40% | asts_jar_feedback | 0.740634 | 0.159495 | 0.556912 | 0.716407 | 0.070699 | -0.0685399 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 0.740634 | 0.151862 | 0.564714 | 0.716576 | 0.0630656 | -0.0607379 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 0.740634 | 0.0903551 | 0.62497 | 0.715325 | 0.00155852 | -0.000481609 |
| room_occupancy | 40% | random | 0.569229 | 0.0891798 | 0.441644 | 0.530824 | — | — |
| room_occupancy | 40% | jar_full | 0.569229 | 0.118848 | 0.316488 | 0.435336 | 0.0296685 | -0.125156 |
| room_occupancy | 40% | jar_full_complementary | 0.569229 | 0.0459428 | 0.395741 | 0.441684 | -0.0432371 | -0.0459029 |
| room_occupancy | 40% | asts_jar | 0.569229 | 0.128334 | 0.402587 | 0.530921 | 0.039154 | -0.0390566 |
| room_occupancy | 40% | asts_jar_planned | 0.569229 | 0.0940594 | 0.436033 | 0.530092 | 0.00487959 | -0.00561076 |
| room_occupancy | 40% | asts_jar_feedback | 0.569229 | 0.118748 | 0.413634 | 0.532383 | 0.0295684 | -0.0280095 |
| room_occupancy | 40% | asts_jar_feedback_planned | 0.569229 | 0.109214 | 0.426752 | 0.535966 | 0.0200342 | -0.0148916 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 0.569229 | 0.0670479 | 0.464923 | 0.531971 | -0.0221319 | 0.0232794 |
| seoul_bike | 40% | random | 0.731453 | 0.160292 | 0.424094 | 0.584385 | — | — |
| seoul_bike | 40% | jar_full | 0.731453 | 0.23364 | 0.189312 | 0.422952 | 0.0733482 | -0.234781 |
| seoul_bike | 40% | jar_full_complementary | 0.731453 | 0.183387 | 0.39244 | 0.575827 | 0.0230957 | -0.031654 |
| seoul_bike | 40% | asts_jar | 0.731453 | 0.22272 | 0.372753 | 0.595473 | 0.062428 | -0.0513402 |
| seoul_bike | 40% | asts_jar_planned | 0.731453 | 0.168889 | 0.409363 | 0.578253 | 0.00859768 | -0.0147305 |
| seoul_bike | 40% | asts_jar_feedback | 0.731453 | 0.197589 | 0.257053 | 0.454641 | 0.0372968 | -0.167041 |
| seoul_bike | 40% | asts_jar_feedback_planned | 0.731453 | 0.167919 | 0.40477 | 0.572688 | 0.00762684 | -0.0193241 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 0.731453 | 0.156882 | 0.403555 | 0.560437 | -0.00340972 | -0.0205387 |
| tetouan_power | 40% | random | 0.517386 | 0.103707 | 0.338697 | 0.442404 | — | — |
| tetouan_power | 40% | jar_full | 0.517386 | 0.197052 | 0.152287 | 0.349338 | 0.0933452 | -0.186411 |
| tetouan_power | 40% | jar_full_complementary | 0.517386 | 0.152042 | 0.259578 | 0.411619 | 0.0483351 | -0.0791195 |
| tetouan_power | 40% | asts_jar | 0.517386 | 0.164095 | 0.287085 | 0.45118 | 0.0603882 | -0.0516123 |
| tetouan_power | 40% | asts_jar_planned | 0.517386 | 0.132034 | 0.309208 | 0.441242 | 0.0283276 | -0.0294895 |
| tetouan_power | 40% | asts_jar_feedback | 0.517386 | 0.172954 | 0.263183 | 0.436137 | 0.0692473 | -0.0755142 |
| tetouan_power | 40% | asts_jar_feedback_planned | 0.517386 | 0.115745 | 0.310169 | 0.425914 | 0.0120385 | -0.0285283 |
| tetouan_power | 40% | asts_jar_feedback_complementary | 0.517386 | 0.111886 | 0.324484 | 0.43637 | 0.00817945 | -0.0142129 |

## 缺失模式与覆盖

列覆盖差是各列已购比例的最大值减最小值；空间 HHI 是按归一化坐标划为 4×4 格后，各格已购单元占比的平方和（空集为零）。它们用于描述购买是否集中，没有普适的最佳值。按组覆盖比例保存在 source_means.csv/summary.json。

| 数据集 | 预算 | 策略 | 已购条目比例 | 已购单元比例 | 列覆盖差 | 空间 HHI |
|---|---:|---|---:|---:|---:|---:|
| har | 40% | random | 0.398438 | 0.398438 | 0 | 0.257017 |
| har | 40% | jar_full | 0.398438 | 0.398438 | 0 | 0.316032 |
| har | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0 | 0.288158 |
| har | 40% | asts_jar | 0.398438 | 0.398438 | 0 | 0.254902 |
| har | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0 | 0.270281 |
| har | 40% | asts_jar_feedback | 0.398438 | 0.398438 | 0 | 0.251057 |
| har | 40% | asts_jar_feedback_planned | 0.398438 | 0.398438 | 0 | 0.288351 |
| har | 40% | asts_jar_feedback_complementary | 0.398438 | 0.398438 | 0 | 0.2797 |
| metro_traffic | 40% | random | 0.4 | 0.4 | 0.0722269 | 0.0712651 |
| metro_traffic | 40% | jar_full | 0.4 | 0.4 | 0.46689 | 0.0832057 |
| metro_traffic | 40% | jar_full_complementary | 0.4 | 0.4 | 0.287037 | 0.075057 |
| metro_traffic | 40% | asts_jar | 0.4 | 0.4 | 0.432564 | 0.101214 |
| metro_traffic | 40% | asts_jar_planned | 0.4 | 0.4 | 0.172348 | 0.0891971 |
| metro_traffic | 40% | asts_jar_feedback | 0.4 | 0.4 | 1 | 0.192394 |
| metro_traffic | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0.312059 | 0.101373 |
| metro_traffic | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0.423924 | 0.110225 |
| movement_rss | 40% | random | 0.391176 | 0.391176 | 0 | 0.274384 |
| movement_rss | 40% | jar_full | 0.391176 | 0.391176 | 0 | 0.336838 |
| movement_rss | 40% | jar_full_complementary | 0.391176 | 0.391176 | 0 | 0.30716 |
| movement_rss | 40% | asts_jar | 0.391176 | 0.391176 | 0 | 0.419862 |
| movement_rss | 40% | asts_jar_planned | 0.391176 | 0.391176 | 0 | 0.28988 |
| movement_rss | 40% | asts_jar_feedback | 0.391176 | 0.391176 | 0 | 0.431696 |
| movement_rss | 40% | asts_jar_feedback_planned | 0.391176 | 0.391176 | 0 | 0.303499 |
| movement_rss | 40% | asts_jar_feedback_complementary | 0.391176 | 0.391176 | 0 | 0.29683 |
| occupancy_detection | 40% | random | 0.398438 | 0.398438 | 0.0761719 | 0.0651192 |
| occupancy_detection | 40% | jar_full | 0.398438 | 0.398438 | 0.320312 | 0.0959367 |
| occupancy_detection | 40% | jar_full_complementary | 0.398438 | 0.398438 | 0.240234 | 0.0787317 |
| occupancy_detection | 40% | asts_jar | 0.398438 | 0.398438 | 0.1875 | 0.0643983 |
| occupancy_detection | 40% | asts_jar_planned | 0.398438 | 0.398438 | 0.121094 | 0.0774221 |
| occupancy_detection | 40% | asts_jar_feedback | 0.398438 | 0.398438 | 0.78125 | 0.101307 |
| occupancy_detection | 40% | asts_jar_feedback_planned | 0.398438 | 0.398438 | 0.189453 | 0.0758242 |
| occupancy_detection | 40% | asts_jar_feedback_complementary | 0.398438 | 0.398438 | 0.0917969 | 0.0659121 |
| room_occupancy | 40% | random | 0.4 | 0.4 | 0.429688 | 0.0726997 |
| room_occupancy | 40% | jar_full | 0.4 | 0.4 | 1 | 0.100288 |
| room_occupancy | 40% | jar_full_complementary | 0.4 | 0.4 | 1 | 0.0946587 |
| room_occupancy | 40% | asts_jar | 0.4 | 0.4 | 0.65625 | 0.0701497 |
| room_occupancy | 40% | asts_jar_planned | 0.4 | 0.4 | 0.59375 | 0.0782878 |
| room_occupancy | 40% | asts_jar_feedback | 0.4 | 0.4 | 0.59375 | 0.0773655 |
| room_occupancy | 40% | asts_jar_feedback_planned | 0.4 | 0.4 | 0.46875 | 0.0760091 |
| room_occupancy | 40% | asts_jar_feedback_complementary | 0.4 | 0.4 | 0.445312 | 0.0738932 |
| seoul_bike | 40% | random | 0.399471 | 0.399471 | 0.129464 | 0.0657441 |
| seoul_bike | 40% | jar_full | 0.399471 | 0.399471 | 0.709821 | 0.0979782 |
| seoul_bike | 40% | jar_full_complementary | 0.399471 | 0.399471 | 0.473214 | 0.0748761 |
| seoul_bike | 40% | asts_jar | 0.399471 | 0.399471 | 0.571429 | 0.0662964 |
| seoul_bike | 40% | asts_jar_planned | 0.399471 | 0.399471 | 0.15625 | 0.0683879 |
| seoul_bike | 40% | asts_jar_feedback | 0.399471 | 0.399471 | 1 | 0.069054 |
| seoul_bike | 40% | asts_jar_feedback_planned | 0.399471 | 0.399471 | 0.260417 | 0.0688649 |
| seoul_bike | 40% | asts_jar_feedback_complementary | 0.399471 | 0.399471 | 0.261905 | 0.0704081 |
| tetouan_power | 40% | random | 0.399306 | 0.399306 | 0.123264 | 0.0638374 |
| tetouan_power | 40% | jar_full | 0.399306 | 0.399306 | 0.78125 | 0.0860421 |
| tetouan_power | 40% | jar_full_complementary | 0.399306 | 0.399306 | 0.644097 | 0.0884901 |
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
