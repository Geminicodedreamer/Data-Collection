# 精简正式实验队列

用户确认的调度限制：总队列不超过 50 项；种子为 0、1、2；预算为 20%、40%；先完成一个种子的全部实验再进入下一个种子。

代码：`/home/ltfeng/Agent-Level-Parallelism-compact-20261021`

权重、日志、结果：`/data4/ltfeng/collection-compact-20261021`

原始 5257 项队列已停止并保留，新队列不会恢复旧组合。已有 14 个数据集与 56 个共享重建权重继续复用，旧来源元数据不被改写；精简版重新冻结相应评价协议。

| 层级 | 数据集 | 范围 |
|---|---|---|
| 核心 | beijing_air、har、bsds500 | E1–E11 主要实验问题；官方测试集固定面板为 12、18、6 条记录；三个种子；两类共享重建模型；三档质量；两个预算 |
| 重要补充 | electricity、mhealth、daily_sports、movement_rss | 每集验证面板 8 条记录，种子 0，预算 40%，三种共享模型采集方法 |
| 基础补充 | household_power、appliances_energy、metro_traffic、seoul_bike、tetouan_power、occupancy_detection、room_occupancy | 每集验证面板 4 条记录，其余与补充层一致 |

总计 **49 项调度任务、15,489 条已登记评估轨迹**。15,489 条包含正式真实数据、有限模型机制实验和补充验证结果；三类来源分别汇总。核心集采用预先固定的样本面板，未使用任何测试指标来挑选样本。

49 项包含 90 个受限原生模型拟合（3 数据集 × 5 方法 × 3 种子 × 2 预算），每个“方法/种子”训练任务包含 6 个已登记权重。原生拟合采用固定的训练记录与 tile 面板，并收窄迭代与 ASTS 参数搜索；资源限额和真实训练历史写入模型元数据，结果不假定已经充分收敛。

顺序：任务 1–18 完成种子 0（含补充验证）；19–33 完成种子 1；34–48 完成种子 2；49 汇总并导出图表。E11 聚合查询来自同一份正式交付结果，不额外重复评估。

实际加速：图像参考重建改为等价向量操作，避免逐像素反复生成完整 observed mask；采集批量按公开任务规模的 10% 预先确定（下限 4 个单位）；候选默认 16 个、前瞻深度 1、最多 4 个候选动作、单次规划 1 秒；单条轨迹上限 180 秒，超时按真实方法失败记录。没有安排 smoke、pilot、E0 或单元测试。

状态与日志：

```bash
cd /home/ltfeng/Agent-Level-Parallelism-compact-20261021
/data4/ltfeng/qmix/venv/bin/python server/formal_queue.py status
/data4/ltfeng/qmix/venv/bin/python server/formal_queue.py list
```

- `queue/jobs.tsv`：顺序清单
- `queue/queue_manifest.json`：全部参数、轨迹数量、数据分层、局限与来源
- `queue/panels/`：冻结的样本 ID
- `queue/status.json`：实时状态
- `queue/supervisor.log`：调度日志
- `logs/01.log` 等：逐任务日志
- tmux 会话：`collection-compact-20261021`

结果适用于已登记样本与资源条件，不能称为全部测试记录上的总体结果；补充数据集只做验证集分析，不进入正式测试集汇总。