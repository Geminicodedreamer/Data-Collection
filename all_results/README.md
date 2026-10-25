# JAR 论文实验结果包

JAR 为本文提出的方法，另含五个对照方法。四档预算、七个数据集、六方法共 1104 条成功结果，所有主表均以 JAR（本文）列示。

建议从以下文件开始：

- paper/RESULTS_BY_BUDGET.md：四档预算的完整结果与质量达标表。
- paper/PAPER_EXPERIMENTS.md：数据集、实验协议、指标、统计口径与复现说明。
- paper/tables/：分预算 Markdown 表和 LaTeX 表格片段。
- results/records.json：完整逐条指标；summary_for_paper.json 为主表数据；query_summary.json 为查询误差。
- runs/：1104 条最终运行产物，包括预测、成本账本、事件、指标和实际执行设置。
- training/：训练历史、超参数、数据清单和检查点哈希等元数据，不含权重。
- datasets/、settings/、reference_evaluator/：数据说明、统一评估契约及指标实现。
- audit/：完成与 JAR 修复证据。

执行 `python verify_package.py` 可核验从服务器迁移的文件哈希与结果数；`python tools/verify_all.py` 可一并核验本机论文材料。`python tools/rebuild_paper_assets.py` 可重建结果表和实验说明。EXPORT_MANIFEST.json 记录来源和精简元数据转换；LOCAL_VERIFICATION.json 记录本机验收。SOURCE_AND_SCOPE.md 解释导出范围和来源标识。

不含模型参数、训练断点、原始数值数据集或逐轮快照。服务器原结果保留未改写。本包为论文分析与写作材料，不是无需原始数据和模型即可重跑训练的完整执行环境。
