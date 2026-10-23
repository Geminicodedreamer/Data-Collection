# 单种子正式实验队列（2026-10-21 r1）

本安排取代 49 项三种子队列；不恢复 5257 项旧网格。仅种子 0，预算为 20% 和 40%。总计 19 项队列条目，其中 2 项复用已完成模型，不重新训练；登记 2649 条评估轨迹，执行硬上限 20 项、3000 条轨迹。

代码：`/home/ltfeng/Agent-Level-Parallelism-single-20261021-r4`

数据、权重、日志与结果：`/data4/ltfeng/collection-single-20261021-r1`

| 顺序 | 安排 | 数量与范围 |
|---|---|---|
| 1–2 | 复用 PGA-DPS、PhySense | 已完成的 12 份权重；核对哈希和原始训练来源，不重新训练 |
| 3–5 | DSPO、SGP-AIPP、ASTS 正式训练 | 3 核心数据集 × 2 预算，共 18 次拟合 |
| 6 | 验证集冻结协议 | 保留原训练来源，冻结新评估版本；不使用测试指标选择设置 |
| 7 | E1 固定质量主比较 | medium；13 种方法；468 条 |
| 8 | E2 固定预算主比较 | 20%、40%；13 种方法；936 条 |
| 9 | E3/E4 有限模型机制实验 | 每种配置 3 个实例；423 条 |
| 10 | E5 消融与 E1 阈值敏感性 | 6 条核心记录的机制面板；54+24 条 |
| 11 | E6 费用与结构 | 北京、HAR 小面板；96 条 |
| 12 | E7 审计与条件校准 | BSDS 4 条 + 有限模型 200 条 |
| 13 | E8 候选失配 | 核心小面板；108 条 |
| 14 | E10 历史模型训练及冻结 | 历史比例 25%、100%；4 种重建器 |
| 15 | E9 扩展性及 E10 重建器比较 | 核心小面板；60+96 条 |
| 16 | 补充数据集协议冻结 | 验证集选择；不纳入核心测试汇总 |
| 17 | 重要补充数据集 | electricity/mhealth/daily_sports/movement_rss，每集 8 条验证记录；96 条 |
| 18 | 基础补充数据集及单种子报告 | 其余 7 集每集 4 条验证记录；84 条；E11 复用主结果的 AVG/SUM/COUNT |
| 19 | 汇总与图表 | 分别导出核心正式结果、有限模型和补充验证结果 |

核心正式面板沿用预先登记的 beijing_air 12、har 18、bsds500 6 条测试记录；机制面板每集 2 条。主比较的 8 种共享策略统一使用 probabilistic 重建器，另外 5 种原生方法保留各自解码器。lowrank/mean/interpolation 的比较放在 E10 小面板，loose/strict 放在阈值敏感性小面板；避免所有因素全排列。

PGA-DPS/PhySense 的模型与原目录、原元数据保持不动。旧 DSPO 失败、旧队列数据库与日志完整保留。r1 修复训练边缘 tile 的 RBF-FD 多项式矩阵缺秩：只根据训练坐标选择满足满列秩的最高可用阶数，记录有效阶数计数，保留 PHS3 与优化目标。未更改其他基线的拟合/推理实现；DSPO 小矩阵求解使用单 BLAS 线程。

原生模型沿用已登记训练面板（每核心集 24 条记录、每记录最多 2 块 tile）和资源限额。它们属于受资源限制的拟合，不假定充分收敛。采集批量按公开单位数 10% 且至少 4 个；候选默认 16，前瞻深度 1、动作上限 4、规划 1 秒；每评估轨迹 180 秒、每拟合 3600 秒、内存 16GB。超时、OOM 与数值失败如实记录，不通过无限重试制造成功。

没有安排 smoke、pilot、E0 或单元测试。单种子、小面板结论不能宣称跨种子稳定性或覆盖全部测试总体。

运行与查看：

```bash
cd /home/ltfeng/Agent-Level-Parallelism-single-20261021-r5
/data4/ltfeng/qmix/venv/bin/python server/single_queue.py status
/data4/ltfeng/qmix/venv/bin/python server/single_queue.py list
```

清单：存储目录 `queue/jobs.tsv`、`queue/queue_manifest.json`；登记面板：`queue/panels/`；状态：`queue/status.json`；监督日志：`queue/supervisor.log`；逐项日志：`logs/01.log` 等。tmux 会话：`collection-single-20261021-r1`。持续巡检仅监督这份队列。


## 2026-10-21 SGP 执行修复 r2

代码转到 single-20261021-r2，队列和存储仍在 collection-single-20261021-r1，19 项和 2649 条评估登记不变。SGP 环境补齐 psutil 7.2.2。r1 北京 20% 权重及 40% 数值失败完整保留；r2 修复跨训练块传递噪声恰好等于 GPflow 排他下界时的表示错误，仅将该值推进一个 float64 ULP，逐块记录原值和有效值。不调整预算、种子、面板、优化目标或迭代次数；非有限最终损失仍如实失败。SGP 的六份权重在独立 sgp_aipp-r2 目录重新拟合，其他已完成模型保留原来源并复用。所有代码、配置与清单变更见 queue/versions/r2。


## 2026-10-21 数值失败记录与继续执行 r3

SGP r2 北京 20% 正式拟合成功；40% 拟合出现非有限最终损失，保留失败并停止重试该配置。第 4 项只复用已成功单元、保留已失败单元，再依次运行尚未执行的四个 HAR/BSDS 单元，仍使用未改变的 r2 训练代码与参数。第 5 项 ASTS 同样逐个登记单元执行。算法数值失败、超时和 OOM 是终止结果；未分类的实现/环境错误仍停止并等待修复。

队列部分完成时使用 completed_with_failures，不能解释为全部成功。相应模型缺失的已登记评估仍保留记录，状态为 training_failed、measurement_kind 为 not-executed-training-failure；不生成预测、误差或查询指标。失败项保留在登记数量、交付成功率分母和覆盖率中，但不把未执行的零采集支出当作成本比较数据。错误清单随汇总导出。19 项、2649 条登记轨迹、算法、面板、种子和预算均不变；来源和数据库快照见 queue/versions/r3，逐拟合结果见 queue/fit_grids。


## GPU 调度授权与规则

GPU 正式命令启动前查询物理卡状态，优先选择没有计算进程、剩余显存至少 8GB 且利用率不超过 20% 的 GPU；CUDA_VISIBLE_DEVICES 使用所选 GPU UUID，使进程内 cuda:0 映射到该物理卡。0 号卡被占用时可选择 1 号卡。没有满足条件的卡时等待，每 30 秒重新检查；不抢占其他进程。当前 CPU 任务不受影响。选择记录在 queue/gpu_assignments.jsonl，等待/当前分配在 queue/gpu_status.json。任务数量、实验参数、模型来源和算法代码哈希不变。运行中的 GPU 进程不宣称可直接热迁移；实际资源冲突需要保留日志与断点后，选择其他可用卡恢复，不能把算法数值失败当作资源迁移理由反复重试。


## SGP 数值根因修复 r4

用户明确要求优先修复 SGP 数值失败。实际失败训练字段已证明无约束振幅被 L-BFGS 更新为 -0.34574362355366806，破坏协方差正定性。r4 在适配层把振幅改为 softplus 正值参数，上游文件、协方差公式、优化器、迭代数、预算、种子及面板不变。SGP 六个单元在 sgp_aipp-r4 独立目录重新拟合，先运行原失败的 HAR 配置；旧权重和失败不覆盖。后续冻结同时等待 SGP 修复和 ASTS 完成。当前 ASTS 原进程及其 r3 训练来源保持不动。


## SGP numerical repair r5

Active execution source is /home/ltfeng/Agent-Level-Parallelism-single-20261021-r5. Storage and the original ASTS tmux remain single-20261021-r1. SGP job 4 uses collection-sgp-repair-20261021-r5 and sgp_aipp-r5 outputs. Stable log-domain attention normalization repairs the captured HAR40 zero-norm failure; all six registered fits are recreated without adding jobs. Queue remains 19 items / 2649 trajectories. Old sources and logs remain intact; existing ASTS continues from r3. Freeze waits for jobs [4,5]. See SGP_NUMERICAL_REPAIR.md for actual evidence.


## Current execution r6: formal native quality stopper dispatch

All six SGP r5 fits and all six ASTS fits are complete; SGP has 672 finite final field/feature losses and verified checkpoint origins. Active execution is /home/ltfeng/Agent-Level-Parallelism-single-20261021-r6, original storage/tmux remain collection-single-20261021-r1. r6 repairs actual native fixed-quality candidate-stopper dispatch (probabilistic instead of the decoder label native); native algorithms and all training functions are unchanged. Completed weights keep their original training sources and are not refit. The same job 6 refreezes the protocol; jobs 7-19 use artifacts/revisions/r6 for isolated canonical outputs. Original r5 protocol/E1 results remain preserved. There remain 19 jobs / 2649 registered trajectories. See NATIVE_STOPPER_REPAIR.md and queue/versions/r6.
