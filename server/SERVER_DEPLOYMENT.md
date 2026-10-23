# 服务器正式实验队列

服务器：ltfeng@172.16.0.71

- 代码：`/home/ltfeng/Agent-Level-Parallelism-20261021`
- 数据、权重、结果：`/data4/ltfeng/collection-20261021`
- 完整有序任务清单：`/data4/ltfeng/collection-20261021/queue/jobs.tsv`
- 依赖清单：`/data4/ltfeng/collection-20261021/queue/queue_manifest.json`
- 实时状态：`/data4/ltfeng/collection-20261021/queue/status.json`
- 任务数据库：`/data4/ltfeng/collection-20261021/queue/queue.sqlite3`
- 主日志：`/data4/ltfeng/collection-20261021/queue/supervisor.log`
- 每项任务日志：`/data4/ltfeng/collection-20261021/logs/`
- 后台会话：`collection-formal-20261021`（tmux）

队列共 5,257 项，包含正式训练、验证集协议冻结、23 组 E1–E11 实验及结果导出，不含 E0、smoke、pilot 或单元测试。任务按依赖顺序逐一执行；断开 SSH 后继续运行。

已有 14 个数据集的 544 个主数组直接复用；原始数据位于 `/data4/ltfeng/qmix/datasets/processed`，没有被覆盖。新数据视图补齐方案版本所需的掩码、尾窗口索引、元数据，以及电力有效性与 HAR 来源辅助数组。来源记录见 `queue/data_staging.json`。

已实际完成全部 14 个数据集的共享历史重建训练，产生 56 个拟合权重；确定性权重按五个种子登记复用，不伪造重复训练。正式验证冻结和后续任务继续运行。

状态命令：

```bash
cd /home/ltfeng/Agent-Level-Parallelism-20261021
/data4/ltfeng/qmix/venv/bin/python server/formal_queue.py status
/data4/ltfeng/qmix/venv/bin/python server/formal_queue.py list
```

队列自身负责顺序调度、断点状态与日志，不自动改算法或无限重试失败。执行异常会保留失败记录并阻塞依赖任务，独立任务继续执行。长期由代理巡检和自动修复需要额外授权；自动审批未允许创建该持久任务，实验队列本身已正常启动。