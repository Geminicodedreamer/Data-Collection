# 给服务器 chat 的提示词

请在 `Geminicodedreamer/Data-Collection` 运行本轮 **JAR 开发集动作价值 pilot**，完成后上传独立结果分支，留给我复核。目的不是重跑整套成绩，而是回答：H1 预测风险/收益是否对应真实重建改善；H2 好批次是否被筛掉，还是搜索在候选内选错；H3 多步评分与单步评分选出的根动作，在同一真实延续时域和购买成本下谁更好。H3 不能被解释为整条在线策略的优势。

先 `git fetch origin refs/heads/fix/jar-acquisition-diagnostics-v2:refs/remotes/origin/fix/jar-acquisition-diagnostics-v2`，使用该远端分支刚同步的提交，记录完整 commit。优先创建独立 checkout/worktree；保留现有实验、数据、检查点和所有未提交改动，不使用 reset/clean。全过程按该提交的 `docs/JAR_ACTION_DIAGNOSTICS.md` 执行，运行中不更新代码。

按文档依次执行下面两组命令，并保存 stdout/stderr、预检报告、运行时间与环境：

```bash
python server/action_value_diagnostics.py build --profile smoke --results results --manifest artifacts/jar-action-pilot-v2/smoke.json
python server/action_value_diagnostics.py check --manifest artifacts/jar-action-pilot-v2/smoke.json --device cuda --report artifacts/jar-action-pilot-v2/smoke-preflight.json
python -m collectbench.action_value_diagnostics --manifest artifacts/jar-action-pilot-v2/smoke.json --output artifacts/jar-action-pilot-v2/smoke --device cuda --resume
```

冒烟基础设施核验通过后：

```bash
python server/action_value_diagnostics.py build --profile pilot --results results --manifest artifacts/jar-action-pilot-v2/pilot.json
python server/action_value_diagnostics.py check --manifest artifacts/jar-action-pilot-v2/pilot.json --device cuda --report artifacts/jar-action-pilot-v2/pilot-preflight.json
python -m collectbench.action_value_diagnostics --manifest artifacts/jar-action-pilot-v2/pilot.json --output artifacts/jar-action-pilot-v2/pilot --device cuda --resume
```

Pilot 应是 **7 个数据集 × 各 2 个开发样本 × 选择种子 0/1 = 28 个任务**，目标已购比例 0/0.2/0.3，每种比例包含随机、ASTS、完整 JAR 三种状态来源；最多探查 16 个单单位，额外随机批次 4 个。样本必须按 manifest 生成器的元数据规则选取，不按效果筛样本。核验真实 val/train_nested 划分、JAR/ASTS 的训练记录不相交、数据及模型哈希。若只迁移了路径，显式给 build 添加 `--path-map` 或 `--data-root`，不能替换数据或模型。

JAR 使用 CUDA，不静默退回 CPU；不运行 INLA，不需要 R，不重训。单 GPU 先串行；只有相同代码、环境和 manifest 才恢复原目录。保留模型拒绝、终止和重复状态，不改容差、不换失败样本。基础设施问题可以修复，但记录具体差异；涉及算法、模型、阈值和冻结协议的改动先停止并说明。

**只跑 smoke 和 pilot，完成后停止。不要启动 expanded/159 任务，不重跑测试集，不改变阈值，不修改算法或论文。** 保留 `REPORT.md`、`summary.json`、CSV/JSON、manifest 身份、preflight、原始动作计划、购买账本、预测数组、评价和全部失败日志。按源样本先平均选择种子，区分实际已购比例，不把反事实分支/重复状态当成独立样本。

把本轮结果和 README 提交到新的 `results/jar-action-pilot-v2-<日期>` GitHub 分支及同名结果目录，保留旧结果，不合并 main。大原始证据归档可拆成小于 80 MiB 的有序分片，保留全部分片及 SHA-256 清单，验证分片与拼接归档，并写明还原方式。

最后给我结果分支 URL、代码和结果提交、完成/失败数量，以及 H1/H2/H3 的分数据集观察。H3 仅用 `multi_step_comparison_eligible` 为真的状态讨论多步差异；因剩余预算仅能再买一批的状态保留在 H1/H2，不混入多步证据。尤其要区分“证据支持改哪里”和“仍不能判断什么”，不要宣称已经提高测试精度或降低采集费用。
