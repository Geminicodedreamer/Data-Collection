# JAR complementary batches — 2026-10-24

代码已固定为 `036291a698bafd403ab474731c7f23c9a16a59af`。这是 v3 CLI-fix 后新增的三策略开发集对照，比较 Random、原 Full-JAR 和 JAR 自身条件协方差互补构批；全部使用共同的 `fresh_conditioned_worlds_no_rejection_gate` 协议。

Smoke 3/3、pilot 168/168 条轨迹成功；pilot 84 个匹配状态、504 个动作全部核验通过，失败 0。新构批在 7/14 个数据集与预算均值中改善 Full-JAR，只有 3/14 低于 Random；Metro 显著退化。

- [解释与逐数据集观察](OBSERVATIONS.md)
- [全部量化表](analysis/MEASUREMENTS.md)、[机器可读汇总](analysis/summary.json)
- [自动完整轨迹报告](pilot/report/REPORT.md)、[自动同状态报告](pilot/report/MATCHED_STATE_REPORT.md)
- [smoke gate](smoke-gate.json)、[pilot 预检](pilot-preflight.json)、[pilot 核验](pilot/verification.json)
- [购买数量与费用审计](analysis/purchase_audit.json)、[冻结协议审计](analysis/frozen_protocol_audit.json)、[旧控制一致性审计](analysis/historical_control_comparison.json)
- [实际运行命令](commands.jsonl)、[后处理命令](postprocess-commands.jsonl)、[耗时](timing.json)、[环境及完整日志](logs/)
- [归档还原说明](RESTORE.md)、[归档及还原核验](publication/restore_verification.json)

仓库中直接展开可读报告、CSV/JSON、manifest、预检和日志。完整轨迹预测/购买账本、sealed 匹配计划及预测数组、旧控制证据子集均包含在 `raw-evidence.tar.gz.part-*`，还原时以相同的相对目录展开。原始注册服务器路径保持原样，搬移时核验器与分析脚本解析本地证据；无需访问原服务器或训练模型即可复算已存预测的报告。

依赖、原始完整数据和模型检查点不打包；其哈希、环境、原路径、配置和来源保留。旧结果分支和服务器改动均保留，不合并 main。
