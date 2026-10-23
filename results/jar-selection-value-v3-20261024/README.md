本轮 **JAR 选点价值受控诊断 v3 在 smoke 核验失败后停止**。归档包含真实失败和全部已生成证据；pilot 的 28 个配对任务、504 条轨迹均未启动。

代码固定为 `c6c0971d12ea0ac32dd0fe159f6b8b1e036cbd2d`，来自 `fix/jar-selection-value-v3`。结果分支为 `results/jar-selection-value-v3-20261024`，基于该代码提交，仅新增本目录，保留历史结果且不合并 main。

- CUDA、实际模型推理、检查点、推理元数据 sidecar、全数据哈希、开发划分预检通过。运行后再次检查身份通过。使用原始准备数据路径，无需路径映射。
- Smoke：Movement 的 `movement_rss_106`，val、seed 0、40% 预算。9/9 条轨迹完成，45 个前缀核验通过，9 条轨迹实际费用均为 22，轨迹失败 0。
- 匹配状态回放：1 个任务在构造状态前失败，完成状态 0、完成动作 0。核验器记录 `failed_states=1`，这是空失败任务的计数，不表示已经枚举出一个具体状态。未生成匹配方案或预测数组，不能用轨迹证据替代。
- 整体状态 `verified_with_failed_runs`；smoke 驱动器及报告命令均退出 1。遵照用户停止条件，未构建 pilot manifest、未启动 pilot、未改变代码/算法或更换样本重跑。
- GPU：物理 GPU 1，NVIDIA A100-PCIE-40GB，通过 `CUDA_VISIBLE_DEVICES=1` 映射为 `cuda:0`。Python 3.11.14，PyTorch 2.6.0+cu124，CUDA 12.4，真实 CUDA 运算通过。Smoke 进程用时 3.990 秒；预检 2.347 秒；所记录安装、构建、预检、smoke 和报告命令累计 29.758 秒。从安装开始到报告完成的墙钟时间为 193.969 秒。详见 [timing.json](timing.json)。

失败原文：`ValueError: Probes must run immediately after their registered trajectory task`。

原因是文档指定的 `python -m collectbench.selection_value_diagnostics` 将驱动器作为 `__main__` 执行。轨迹写入该实例的 `_SOURCES`，而 `selection_value_probes.py:261` 从规范模块名重新导入 `_SOURCES`，得到另一个空字典，触发第 273–274 行的保护检查。只读入口审计在参数解析时截停，没有执行额外实验；它确认同一源文件在两个模块实例中的字典不同。见 [审计证据](provenance/cli_import_audit.json)、[完整 traceback](smoke/matched_state_probes/results.json) 和 [失败台账](FAILURES.json)。实验源码未修补。

Movement 的单记录 smoke 中，Random 的 NMAE 更低（0.255779 vs Full 0.257179），Full 的 rho 更低（2.11992 vs Random 2.38407）。改全局目标和去掉 effect 筛选后，该记录的 NMAE 更低；预测世界评分的方向取决于目标和指标。匹配状态问题无法回答，其他六个数据集没有本轮数据。[ANALYSIS.md](ANALYSIS.md) 按四个研究问题逐项列出观察和限制。

本轮使用 `fresh_conditioned_worlds_no_rejection_gate`，属于新的受控协议。九条轨迹均为新目录中的 `attempt-0001`；虽按文档传入 `--resume`，没有复用旧实验结果或预测。复用冻结权重和进程内模型缓存，推理缓存绑定任务与已购状态；未测量缓存命中率。未使用 ASTS/INLA/R、重训、额外参数搜索、测试集评价或修改论文。

可直接查看的文件：

- [自动轨迹报告](smoke/report/REPORT.md)、[summary.json](smoke/report/summary.json)、[records.csv](smoke/records.csv)、[results.json](smoke/results.json)。
- [匹配状态报告](smoke/report/MATCHED_STATE_REPORT.md)、[核验报告](smoke/verification.json)、[run_status.json](run_status.json)。自动匹配报告没有动作级问题行，是因为异常发生在状态创建前；应同时读取任务级失败台账。
- [manifest](smoke.json)、[CUDA 预检](smoke-preflight.json)、[运行后身份审计](provenance/postrun_input_audit.json)、[环境](provenance/environment.json)、[完整命令与耗时](provenance/commands.jsonl)。完整 stdout/stderr 为本目录的 `*.log`，环境和 `nvidia-smi` 输出在 `provenance/`。
- `smoke/movement_rss/` 保留全部 `identity.json`、`metrics.json`、每步计划/购买账本 `prefix.json` 和完整预测/真值/掩码 `evidence.npz`；`smoke/matched_state_probes/` 保留失败与核验记录。
- `raw-evidence.tar.gz` 是完整 smoke 树和 manifest/预检的便携副本，小于 80 MiB，无需分片。[RESTORE.md](RESTORE.md) 给出 SHA-256 检查、还原和重算步骤；[还原验证记录](publication/restore_verification.json) 保存上传前独立还原的结果。

上传前的归档还原验证要求所有原始字节一致，重新核验 9 条轨迹及 45 个前缀，并重新生成完全相同的报告。原有探针失败必须原样重现；归档完整不等于 smoke 通过。
