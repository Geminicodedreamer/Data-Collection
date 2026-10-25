# JAR 审稿补充实验 — 2026-10-25

[完整报告](REPORT.md) · [分数据集观察](OBSERVATIONS.md) · [汇总JSON](summary.json) · [来源聚类统计](statistics/REPORT.md) · [训练曲线](figures/deep_training_curves.png) · [原始证据还原说明](RESTORE.md)

固定代码：`2ebd28b8647bd7e7b78833db8375e9495e5b0070`。
固定输入结果：`241cdbb1eb019e088c23f6a1ba1e3e7dbabeb8fa`。

正式完成经典840行、深度1008行、选点84任务/252轨迹，以及252个精确状态/8316个动作；全部核验通过，0实验失败。三类smoke全部通过，35项专项测试通过。GPU为物理0号A100 40GB，队列阶段累计70.09分钟。

同一历史布局mask和同一Random mask上，JAR的平均NMAE均在6/7集低于本轮外部对照；HAR的MICE-style和SoftImpute更好。相同tile quota的历史选点在6/7集降低NMAE，Movement相反。下一批购买相对同quota随机在14/21个数据集×状态层更好，相对均匀随机仅3/21。

这些是固定设置的本地适配比较。方法在该开发面板上选出；14条记录只有10个来源单元，重复种子和局部随机批次均不增加独立样本量。GAIN的HAR训练不稳定、SoftImpute的迭代上限以及所有负结果均保留。未修改论文或合并main。

原始归档自包含完整输入study和本轮run，包含全部训练/预测/购买/计划证据；分片、合并包和逐文件SHA-256及独立还原重算日志位于publication。
