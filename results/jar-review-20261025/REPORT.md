# JAR 审稿补充实验：同掩码重建、同配额选点与精确状态回放

本轮固定代码 `2ebd28b8647bd7e7b78833db8375e9495e5b0070`，输入结果提交 `241cdbb1eb019e088c23f6a1ba1e3e7dbabeb8fa`。三个 smoke gate 全部通过后依次执行正式实验；全部预登记任务已完成。未更改数据划分、阈值、历史布局、JAR权重或任何预设方法参数。

主要问题分别由三个控制回答：同一个已购掩码固定选点，比较重建；同一tile配额固定区域分配，比较区域内部选择；同一精确已购状态固定起点与费用，比较下一批购买。后两项的直接／未购位置分解均使用完整表格分母。

## 执行与核验

| 阶段 | 成功 | 失败 | 核验 |
|---|---:|---:|---|
| deep-full-s0 | 336 | 0 | verified |
| deep-full-s1 | 336 | 0 | verified |
| deep-full-s2 | 336 | 0 | verified |
| deep-smoke | 28 | 0 | verified |
| external-full | 840 | 0 | verified |
| external-smoke | 70 | 0 | verified |
| selection-full | 84 | 0 | verified |
| selection-smoke | 7 | 0 | verified |

正式同掩码外部评估共 **1848行**（经典840，深度1008）；selection full为 **84任务／252轨迹**；精确匹配回放 **252状态／8316动作行**。每个状态的16个均匀随机批次和16个同tile计数随机批次先各自平均，不当作32个独立样本。

专项测试35项通过。所有阶段的verification.json、完整argv/stdout/stderr、queue注册、失败清单、训练权重、训练记录身份、购买账本、sealed plan、mask和预测数组均保留。原输入逐文件SHA-256在运行前校验、发布前复核。

CPU：经典sklearn方法，固定四线程。CUDA：JAR、SoftImpute的SVD、GAIN、BRITS。物理GPU0为NVIDIA A100-PCIE-40GB，CUDA_VISIBLE_DEVICES=0、device=cuda:0；驱动610.43.02，Python3.11.14，PyTorch2.6.0+cu124，运行时CUDA12.4，NumPy1.26.4，scikit-learn1.9.1。未替换服务器CUDA PyTorch；绘图依赖另装于不进入实验PYTHONPATH的目录。

队列各阶段累计墙钟 **4205.19秒（70.09分钟）**。环境安装、离线分析、发布归档与独立还原耗时另见bootstrap、postprocess-commands.jsonl、postrun-commands.jsonl和publication日志。

| 阶段 | 秒 |
|---|---:|
| statistics | 12.76 |
| cuda-check | 2.10 |
| tests | 13.94 |
| external-smoke | 67.03 |
| external-smoke-verify | 5.06 |
| selection-smoke | 6.61 |
| selection-smoke-verify | 2.38 |
| deep-smoke | 22.62 |
| deep-smoke-verify | 3.09 |
| external-full | 1571.31 |
| external-full-verify | 40.71 |
| selection-full | 112.66 |
| selection-full-verify | 25.91 |
| deep-full-s0 | 760.54 |
| deep-full-s0-verify | 17.05 |
| deep-full-s1 | 753.64 |
| deep-full-s1-verify | 17.08 |
| deep-full-s2 | 753.53 |
| deep-full-s2-verify | 17.18 |

## 同一已购mask上的重建比较

JAR列来自原归档的配对预测；每个外部预测严格使用同一个mask和已购payload。所有方法先在record×外部fit seed内平均两个选择重复和三个JAR continuation重复，再在record内平均外部fit seed，最后等权平均两个record。GAIN/BRITS为三个独立外部初始化fit seed；它们没有增加真实来源数。低NMAE、低ρ均较好。

所有外部方法都是文档指定的本地任务适配；MICE-style采用五次后验插补均值，非R mice官方实现；GAIN/BRITS非作者官方代码。deep smoke四次更新只做功能检查，所有下表深度分数均来自256更新的full。

### 历史布局掩码：NMAE

| 数据集 | JAR | Mean | KNN | WKNN | MICE-style | SoftImpute | GAIN适配 | BRITS适配 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| har | 0.227808 | 0.348307 | 0.23589 | 0.234704 | 0.156302 | 0.148897 | 1.37075 | 0.298057 |
| metro_traffic | 0.0807621 | 0.349198 | 0.268476 | 0.278898 | 0.113056 | 0.121744 | 0.297134 | 0.156931 |
| movement_rss | 0.298288 | 0.5107 | 0.444846 | 0.443956 | 0.441498 | 0.470356 | 0.454231 | 0.440268 |
| occupancy_detection | 0.0232335 | 0.421365 | 0.176094 | 0.179768 | 0.0459217 | 0.107378 | 0.313234 | 0.262829 |
| room_occupancy | 0.0380668 | 0.406672 | 0.0798228 | 0.079192 | 0.145813 | 0.101365 | 0.192166 | 0.0876691 |
| seoul_bike | 0.135941 | 0.486973 | 0.219661 | 0.219528 | 0.26352 | 0.177135 | 0.496426 | 0.229041 |
| tetouan_power | 0.0666278 | 0.449236 | 0.16216 | 0.162221 | 0.0666595 | 0.142101 | 0.377325 | 0.231676 |

### 历史布局掩码：RHO

| 数据集 | JAR | Mean | KNN | WKNN | MICE-style | SoftImpute | GAIN适配 | BRITS适配 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| har | 7.50553 | 11.2079 | 7.45447 | 7.47454 | 4.82867 | 4.98516 | 37.0318 | 10.593 |
| metro_traffic | 3264.73 | 27.6882 | 24.5246 | 25.0847 | 10.845 | 21374.3 | 3792.38 | 11698.3 |
| movement_rss | 2.72238 | 5.53916 | 4.94982 | 4.93485 | 4.79092 | 5.4834 | 5.23601 | 5.18291 |
| occupancy_detection | 4.24786 | 71.8799 | 31.7648 | 32.7432 | 8.34404 | 17.8209 | 51.2347 | 36.0133 |
| room_occupancy | 25263.7 | 397386 | 137962 | 134654 | 137912 | 142451 | 169572 | 105741 |
| seoul_bike | 2.71186 | 9.68832 | 3.80687 | 3.80329 | 5.67328 | 3.2415 | 9.12806 | 3.85642 |
| tetouan_power | 4.99368 | 35.1494 | 15.7126 | 15.7555 | 7.12492 | 12.0443 | 31.6082 | 16.529 |

### Random掩码：NMAE

| 数据集 | JAR | Mean | KNN | WKNN | MICE-style | SoftImpute | GAIN适配 | BRITS适配 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| har | 0.240949 | 0.361624 | 0.243949 | 0.243462 | 0.202623 | 0.18747 | 1.3698 | 0.307065 |
| metro_traffic | 0.110093 | 0.386954 | 0.301568 | 0.313654 | 0.156313 | 0.179912 | 0.31688 | 0.19016 |
| movement_rss | 0.257256 | 0.450662 | 0.314388 | 0.312422 | 0.309582 | 0.318031 | 0.327155 | 0.321604 |
| occupancy_detection | 0.0259951 | 0.440044 | 0.2585 | 0.263906 | 0.114214 | 0.151006 | 0.33849 | 0.27818 |
| room_occupancy | 0.03771 | 0.398008 | 0.078655 | 0.0796896 | 0.138576 | 0.098242 | 0.186467 | 0.0845938 |
| seoul_bike | 0.146807 | 0.491231 | 0.25252 | 0.252507 | 0.250019 | 0.191022 | 0.515878 | 0.24973 |
| tetouan_power | 0.0752468 | 0.442035 | 0.189723 | 0.19075 | 0.111893 | 0.173313 | 0.372415 | 0.245173 |

### Random掩码：RHO

| 数据集 | JAR | Mean | KNN | WKNN | MICE-style | SoftImpute | GAIN适配 | BRITS适配 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| har | 7.21336 | 11.33 | 7.83592 | 7.82569 | 6.48515 | 6.35201 | 35.632 | 10.3742 |
| metro_traffic | 1865.63 | 22.2836 | 19.4537 | 19.8445 | 7.55035 | 17580.6 | 2848.24 | 9605.57 |
| movement_rss | 2.28032 | 4.27741 | 2.75937 | 2.73333 | 2.75118 | 3.14156 | 2.98376 | 2.97192 |
| occupancy_detection | 4.53552 | 67.0221 | 32.8551 | 33.6647 | 17.4493 | 20.8063 | 49.4525 | 34.9873 |
| room_occupancy | 40850.9 | 407992 | 80428.1 | 84259.2 | 162734 | 94664.5 | 150484 | 83627.9 |
| seoul_bike | 2.11044 | 9.51481 | 3.68003 | 3.67986 | 3.77685 | 2.71945 | 9.09216 | 3.73475 |
| tetouan_power | 6.14525 | 35.8856 | 15.1129 | 15.1494 | 9.99952 | 14.7511 | 29.2519 | 19.0205 |

各组原始误差保留在每条metrics.json；room和metro原有1e-6组阈值完全不变，ρ与平均NMAE可给出不同排名。

### 分数据集的同mask观察

| 数据集 | 历史布局mask | Random mask |
|---|---|---|
| har | 低于JAR：MICE-style、SoftImpute；JAR低于5/7外部方法 | 低于JAR：MICE-style、SoftImpute；JAR低于5/7外部方法 |
| metro_traffic | 低于JAR：无；JAR低于7/7外部方法 | 低于JAR：无；JAR低于7/7外部方法 |
| movement_rss | 低于JAR：无；JAR低于7/7外部方法 | 低于JAR：无；JAR低于7/7外部方法 |
| occupancy_detection | 低于JAR：无；JAR低于7/7外部方法 | 低于JAR：无；JAR低于7/7外部方法 |
| room_occupancy | 低于JAR：无；JAR低于7/7外部方法 | 低于JAR：无；JAR低于7/7外部方法 |
| seoul_bike | 低于JAR：无；JAR低于7/7外部方法 | 低于JAR：无；JAR低于7/7外部方法 |
| tetouan_power | 低于JAR：无；JAR低于7/7外部方法 | 低于JAR：无；JAR低于7/7外部方法 |

### 外部fit seed变异

下表为每个外部seed内先平均record和选择／JAR重复后的NMAE均值±三个seed的样本SD。它衡量同训练数据上的外部初始化／训练波动，不是来源抽样误差。完整ρ、差值和来源聚类表见analysis CSV。

| 数据集 | mask | GAIN均值±SD | BRITS均值±SD |
|---|---|---:|---:|
| har | asts_jar | 1.370749 ± 0.674144 | 0.298057 ± 0.015064 |
| har | random | 1.369801 ± 0.657337 | 0.307065 ± 0.011085 |
| metro_traffic | asts_jar | 0.297134 ± 0.010156 | 0.156931 ± 0.008092 |
| metro_traffic | random | 0.316880 ± 0.005815 | 0.190160 ± 0.005985 |
| movement_rss | asts_jar | 0.454231 ± 0.023079 | 0.440268 ± 0.032435 |
| movement_rss | random | 0.327155 ± 0.005206 | 0.321604 ± 0.023972 |
| occupancy_detection | asts_jar | 0.313234 ± 0.009264 | 0.262829 ± 0.017206 |
| occupancy_detection | random | 0.338490 ± 0.005660 | 0.278180 ± 0.017783 |
| room_occupancy | asts_jar | 0.192166 ± 0.048076 | 0.087669 ± 0.003362 |
| room_occupancy | random | 0.186467 ± 0.044898 | 0.084594 ± 0.002736 |
| seoul_bike | asts_jar | 0.496426 ± 0.043932 | 0.229041 ± 0.011374 |
| seoul_bike | random | 0.515878 ± 0.040231 | 0.249730 ± 0.012423 |
| tetouan_power | asts_jar | 0.377325 ± 0.017048 | 0.231676 ± 0.012876 |
| tetouan_power | random | 0.372415 ± 0.016101 | 0.245173 ± 0.012137 |

## 相同tile quota的历史选点价值

历史layout与quota_random使用完全相同的tile配额、购买单位数、总费用、batch cap和tile扫描顺序；quota_random同时移除区域内的残差排名与几何抑制，因此本对照不单独区分这两者。下表直接／remaining优势均为layout−quota_random的累计收益差，正值较好；NMAE差为layout−quota_random，负值较好。

| 数据集 | Layout NMAE | 同quota随机 NMAE | 均匀Random NMAE | NMAE差 | Direct优势 | Remaining优势 | 初始选中位置难度差 |
|---|---:|---:|---:|---:|---:|---:|---:|
| har | 0.2278078 | 0.2292563 | 0.2409490 | -0.0014485 | +0.0097658 | -0.0083173 | +0.0094066 |
| metro_traffic | 0.0807621 | 0.1091274 | 0.1100933 | -0.0283653 | +0.0450402 | -0.0166749 | +0.0243457 |
| movement_rss | 0.2982877 | 0.2630418 | 0.2572562 | +0.0352459 | -0.0042838 | -0.0309621 | -0.0473498 |
| occupancy_detection | 0.0232335 | 0.0262473 | 0.0259951 | -0.0030138 | +0.0150135 | -0.0119997 | +0.0219793 |
| room_occupancy | 0.0380668 | 0.0453325 | 0.0377100 | -0.0072657 | -0.0026080 | +0.0098737 | -0.0123312 |
| seoul_bike | 0.1359405 | 0.1493746 | 0.1468069 | -0.0134340 | +0.0080979 | +0.0053362 | +0.0080804 |
| tetouan_power | 0.0666278 | 0.0781622 | 0.0752468 | -0.0115343 | -0.0117152 | +0.0232495 | -0.0048653 |

历史选择相对同quota随机降低数据集均值NMAE的集合：har、metro_traffic、occupancy_detection、room_occupancy、seoul_bike、tetouan_power。最终误差由最终mask决定；累计direct／remaining还受购买顺序影响，不能将分解当作独立因果归因。初始选中位置难度来自共同空状态预测，用于检查是否只是买下本来更难的位置。

## 精确匹配的下一批购买回放

状态是共同空状态、历史Layout和Random各自封存最终顺序的floor(0.2×M)前缀。两个中间来源状态严格具有相同已购单位数和费用，但其mask可以不同；同一行内的全部动作才共享完全相同的已购mask和状态哈希。每个动作使用同样下一批数量／费用；全部动作计划在真值揭示前封存。不把旧近似20%批次边界重新命名为精确状态，不据此声称整条anytime策略更好。

| 数据集 | 状态来源 | 已购目标 | 比较随机批次 | after NMAE差 | Direct优势 | Remaining优势 |
|---|---|---:|---|---:|---:|---:|
| har | layout | 0% | same_quota | +0.0247400 | -0.0040851 | -0.0206549 |
| har | layout | 20% | same_quota | +0.0073004 | -0.0024835 | -0.0048170 |
| har | random | 20% | same_quota | -0.0020285 | -0.0003002 | +0.0023287 |
| har | layout | 0% | uniform | +0.0471258 | -0.0008625 | -0.0462633 |
| har | layout | 20% | uniform | +0.0173213 | -0.0023537 | -0.0149676 |
| har | random | 20% | uniform | -0.0026420 | +0.0038184 | -0.0011764 |
| metro_traffic | layout | 0% | same_quota | +0.0059588 | +0.0077479 | -0.0137067 |
| metro_traffic | layout | 20% | same_quota | -0.0103059 | +0.0099876 | +0.0003183 |
| metro_traffic | random | 20% | same_quota | -0.0128774 | +0.0098735 | +0.0030039 |
| metro_traffic | layout | 0% | uniform | +0.1244425 | +0.0035014 | -0.1279439 |
| metro_traffic | layout | 20% | uniform | +0.0504443 | -0.0016372 | -0.0488071 |
| metro_traffic | random | 20% | uniform | -0.0114418 | +0.0108208 | +0.0006210 |
| movement_rss | layout | 0% | same_quota | -0.0171253 | +0.0009084 | +0.0162169 |
| movement_rss | layout | 20% | same_quota | +0.0343605 | +0.0085067 | -0.0428673 |
| movement_rss | random | 20% | same_quota | -0.0004493 | +0.0011008 | -0.0006514 |
| movement_rss | layout | 0% | uniform | -0.0155010 | -0.0015920 | +0.0170931 |
| movement_rss | layout | 20% | uniform | +0.0361234 | +0.0085262 | -0.0446497 |
| movement_rss | random | 20% | uniform | +0.0015128 | +0.0020633 | -0.0035762 |
| occupancy_detection | layout | 0% | same_quota | +0.0167418 | +0.0033833 | -0.0201251 |
| occupancy_detection | layout | 20% | same_quota | -0.0079543 | +0.0016958 | +0.0062585 |
| occupancy_detection | random | 20% | same_quota | -0.0016560 | +0.0009351 | +0.0007209 |
| occupancy_detection | layout | 0% | uniform | +0.3730937 | -0.0055553 | -0.3675384 |
| occupancy_detection | layout | 20% | uniform | +0.0366556 | -0.0045162 | -0.0321394 |
| occupancy_detection | random | 20% | uniform | +0.0000636 | +0.0015203 | -0.0015839 |
| room_occupancy | layout | 0% | same_quota | +0.0229389 | +0.0067976 | -0.0297365 |
| room_occupancy | layout | 20% | same_quota | -0.0208677 | +0.0024343 | +0.0184334 |
| room_occupancy | random | 20% | same_quota | -0.0093583 | +0.0010377 | +0.0083206 |
| room_occupancy | layout | 0% | uniform | +0.0531488 | +0.0222688 | -0.0754176 |
| room_occupancy | layout | 20% | uniform | +0.0219404 | -0.0074645 | -0.0144759 |
| room_occupancy | random | 20% | uniform | +0.0016295 | -0.0000729 | -0.0015566 |
| seoul_bike | layout | 0% | same_quota | -0.0325532 | +0.0006037 | +0.0319495 |
| seoul_bike | layout | 20% | same_quota | +0.0257644 | -0.0029812 | -0.0227832 |
| seoul_bike | random | 20% | same_quota | -0.0033869 | +0.0038078 | -0.0004208 |
| seoul_bike | layout | 0% | uniform | +0.1749464 | +0.0018736 | -0.1768200 |
| seoul_bike | layout | 20% | uniform | +0.1094170 | -0.0193064 | -0.0901106 |
| seoul_bike | random | 20% | uniform | +0.0073529 | +0.0015115 | -0.0088644 |
| tetouan_power | layout | 0% | same_quota | -0.0121169 | -0.0006341 | +0.0127510 |
| tetouan_power | layout | 20% | same_quota | -0.0006082 | -0.0005509 | +0.0011591 |
| tetouan_power | random | 20% | same_quota | -0.0012143 | +0.0009863 | +0.0002279 |
| tetouan_power | layout | 0% | uniform | +0.1672951 | -0.0100115 | -0.1572836 |
| tetouan_power | layout | 20% | uniform | +0.0999708 | -0.0183727 | -0.0815982 |
| tetouan_power | random | 20% | uniform | +0.0073006 | -0.0009068 | -0.0063938 |

相对同tile计数随机，历史下一批在14/21个数据集×状态层的平均after NMAE更低。
相对均匀随机，历史下一批在3/21个数据集×状态层的平均after NMAE更低。

同quota与均匀随机的结论差异表明，区域／tile分配对局部表现有实质影响。区域内部历史排名与几何约束的价值可以存在，而其按tile拼接的早期批次仍可能不及跨区域均匀随机。这能解释最终布局与下一批局部结果不一致；不能据此将整个在线策略判定为更优。

上述比较先平均每状态16个随机批次，再平均record内的选择／JAR重复。direct＋remaining＝负的after NMAE差，已逐状态独立核对。remaining比较的未购集合随动作改变，但均用固定完整表格分母。实际已购比例、数量、费用、下一批数量／费用及state hash详见exact_purchase_audit.csv和原始plan／evidence。

## 来源聚类与已有结果统计重算

现有1568条轨迹完整核验后，先在record内平均选择和JAR续训重复，得到14个配对差；自然来源单元仅10个。Room、Occupancy、Movement、Tetouan各自的两条记录来自同一个来源单元。候选还曾在同一个开发面板上从24个组合中选出。

| 聚合层级 | n | 有利记录／来源数 | 平均NMAE差 | exact双侧p | 秩二列效应 |
|---|---:|---:|---:|---:|---:|
| Record（描述性） | 14 | 12 | -0.00333301 | 0.02453613 | 0.676190 |
| 来源单元（敏感性） | 10 | 8 | -0.00766698 | 0.10546875 | 0.600000 |

以上p值和bootstrap区间仅为选择后的描述性／敏感性分析，不表示独立确认的显著性。

- dataset_macro_delta：-0.00333301，经验95%区间[-0.01798865, +0.02049291]；dataset/source-unit/record。
- dataset_macro_normalized_delta：-0.05989223，经验95%区间[-0.15326834, +0.05108842]；dataset/source-unit/record。
- fixed_dataset_normalized_delta：-0.05989223，经验95%区间[-0.11246414, -0.00729070]；fixed-dataset/source-unit/record。

每集只有1–2个来源单元，不能声称这些经验区间具有总体覆盖保证。原三个JAR续训seed共享一个预训练父模型。新同mask外部比较和新selection／replay也按同一来源结构输出record及source-cluster表；外部fit seed的SD单列，不会把运行数、随机探针数或训练seed数扩大成来源n。

## 收敛、训练曲线与失败

SoftImpute正式168行中，138行达到预设相对容差，30行在100次上限停止。这些行正常保留且没有增加迭代或调参；数值验证通过不等于优化已经收敛。重复mask案例不是168个独立收敛样本。

GAIN/BRITS共42次正式fit，各256次更新。固定更新预算没有验证集早停或收敛判据；训练loss有限或下降都不构成收敛证明。不同方法loss定义不同，不能横向比较loss数值。以下均给出前32和后32次更新均值，完整原始曲线保留。

[全部训练曲线PNG](figures/deep_training_curves.png) · [PDF](figures/deep_training_curves.pdf) · [逐更新CSV](analysis/training_curves.csv)

| 数据集 | 方法 | fit seed | 前32 loss均值 | 后32 loss均值 | 最后loss |
|---|---|---:|---:|---:|---:|
| har | brits | 0 | 3.77382 | 2.2067 | 2.07583 |
| har | gain | 0 | 3.74297 | 7.57872 | 8.9283 |
| metro_traffic | brits | 0 | 3.37716 | 2.15553 | 1.98248 |
| metro_traffic | gain | 0 | 14.3358 | 3.1686 | 2.38957 |
| movement_rss | brits | 0 | 2.29689 | 1.28742 | 1.29206 |
| movement_rss | gain | 0 | 8.38068 | 4.00095 | 3.98659 |
| occupancy_detection | brits | 0 | 4.91052 | 2.40964 | 2.6054 |
| occupancy_detection | gain | 0 | 10.3393 | 4.01227 | 1.5066 |
| room_occupancy | brits | 0 | 2.2742 | 0.871232 | 1.43189 |
| room_occupancy | gain | 0 | 16.336 | 5.43339 | 14.7385 |
| seoul_bike | brits | 0 | 3.96908 | 2.09109 | 1.78358 |
| seoul_bike | gain | 0 | 11.3384 | 3.8769 | 3.37578 |
| tetouan_power | brits | 0 | 4.72525 | 2.37136 | 2.49502 |
| tetouan_power | gain | 0 | 10.03 | 3.04776 | 2.89648 |
| har | brits | 1 | 4.08824 | 2.1593 | 1.36159 |
| har | gain | 1 | 3.51762 | 6.89134 | 7.15855 |
| metro_traffic | brits | 1 | 3.3556 | 2.07286 | 2.00618 |
| metro_traffic | gain | 1 | 13.5727 | 3.24944 | 2.18253 |
| movement_rss | brits | 1 | 1.91779 | 1.16145 | 1.18421 |
| movement_rss | gain | 1 | 7.8952 | 3.6822 | 3.93049 |
| occupancy_detection | brits | 1 | 4.75004 | 2.13597 | 2.1601 |
| occupancy_detection | gain | 1 | 10.1914 | 3.57703 | 1.28769 |
| room_occupancy | brits | 1 | 2.04981 | 0.933583 | 0.44141 |
| room_occupancy | gain | 1 | 17.3039 | 3.77107 | 6.18692 |
| seoul_bike | brits | 1 | 3.98054 | 2.14149 | 1.99644 |
| seoul_bike | gain | 1 | 11.1894 | 3.53588 | 3.49008 |
| tetouan_power | brits | 1 | 4.7709 | 2.3778 | 2.53454 |
| tetouan_power | gain | 1 | 10.3516 | 3.25389 | 2.06796 |
| har | brits | 2 | 3.99279 | 2.32126 | 2.85206 |
| har | gain | 2 | 3.50017 | 7.22273 | 5.66212 |
| metro_traffic | brits | 2 | 3.34501 | 2.13474 | 1.81073 |
| metro_traffic | gain | 2 | 14.278 | 3.1568 | 2.70703 |
| movement_rss | brits | 2 | 1.64248 | 1.07633 | 1.08264 |
| movement_rss | gain | 2 | 8.28453 | 3.95413 | 4.86187 |
| occupancy_detection | brits | 2 | 4.96518 | 2.36963 | 2.20126 |
| occupancy_detection | gain | 2 | 10.0468 | 3.69579 | 6.02968 |
| room_occupancy | brits | 2 | 2.18078 | 1.01487 | 1.00219 |
| room_occupancy | gain | 2 | 17.9823 | 5.11712 | 6.10236 |
| seoul_bike | brits | 2 | 4.10502 | 2.15058 | 2.1237 |
| seoul_bike | gain | 2 | 10.8869 | 3.53688 | 3.73249 |
| tetouan_power | brits | 2 | 4.79017 | 2.25117 | 1.9445 |
| tetouan_power | gain | 2 | 10.82 | 3.16438 | 2.17307 |

本轮正式预测／任务失败数为0，各阶段失败字段仍保留。安装时对基础环境中未使用的包出现依赖兼容提示，原始安装stderr完整保留；实验所用独立依赖、测试和CUDA检查通过。未修改基础PyTorch或其他GPU任务。

离线归档脚本编写时的语法检查曾因一处缺失括号失败；修复后检查通过。原失败与复查日志保存在postprocess-logs，这不涉及固定实验代码、模型、参数或任何smoke gate的修改。

## 原始证据与复现

- 同mask重建直接复用旧JAR预测和付款账本；外部模型按dataset×method×fit seed拟合一次，并在JAR重复间复用。新selection重新推理核对旧Layout／Random误差，然后评估新同quota顺序及精确回放。
- GAIN/BRITS保存实际权重及其逐数组哈希。经典方法保存归一化donor矩阵、设置和拟合元数据；sklearn估计器未单独序列化。重算已保存预测的指标无需重拟合；重新生成经典预测需使用固定环境与训练矩阵重拟合。
- 所有新输出从空目录开始；本轮未恢复中断任务。训练／数据缓存为同一身份的输入复用，未用旧输出冒充新的外部预测。
- 自包含原始归档同时含完整study与本轮run，分片小于80MiB，提供分片／合并包／逐文件SHA-256。
- 发布前在新目录还原，执行8组verify-only、原统计重算、汇总分析及本报告重算。详见publication/restore_verification.json和RESTORE.md。
- 原绝对路径作为不可变provenance保留；新分析按还原根目录读取，未重写旧manifest或identity。

本轮回答这些冻结配置在既有开发面板上的表现；不宣称外部方法经过最佳调参、不声称作者官方复现、不把负结果剔除，也不将本轮结果作为独立测试或SOTA胜出证明。论文未修改，未启动额外搜索或重训JAR。
