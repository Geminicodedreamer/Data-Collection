# JAR 动作价值 pilot v2 — 2026-10-23

按固定代码提交 `0382a9fcbc3043b8918d9ad3697190254739aff5` 完成 smoke 与 pilot。本轮只执行这两个 profile，结束后停止计算。

| 运行 | 任务成功/计划 | 成功状态 | 失败任务/状态 | 终止 | 轨迹内重复 |
|---|---:|---:|---:|---:|---:|
| Smoke | 1/1 | 6 | 0/0 | 0 | 0 |
| Pilot | 28/28 | 252 | 0/0 | 0 | 0 |

Pilot：七数据集各两个固定开发样本，选择种子 0/1；同一训练种子 0 的冻结 JAR/ASTS 模型。每个任务在目标已购比例 0/20%/30%，分别检查 Random、ASTS、完整 JAR 状态。每状态最多 16 个单单位探查、额外四个随机批次；没有覆盖 profile 参数、换样本或放宽容差。

## 结果入口

- [Pilot 自动报告](pilot/REPORT.md)、[summary.json](pilot/summary.json)、[records.csv](pilot/records.csv)、[results.json](pilot/results.json)。
- [分数据集 H1/H2/H3 观察与算法决策](analysis/OBSERVATIONS.md)、[实际多步比较](analysis/H3_MATCHED_STATES.md)。
- [Smoke 自动报告](smoke/REPORT.md)、[summary.json](smoke/summary.json)、[records.csv](smoke/records.csv)、[results.json](smoke/results.json)。
- 构建 manifest：[smoke.json](smoke.json)、[pilot.json](pilot.json)；运行器另存相同内容的 manifest 与 manifest_identity。
- CUDA/划分/身份预检：[smoke-preflight.json](smoke-preflight.json)、[pilot-preflight.json](pilot-preflight.json)。
- 证据完整性：[smoke-verification.json](smoke-verification.json)、[pilot-verification.json](pilot-verification.json)。
- 全部输入与训练记录审计：[input_identity_audit.json](provenance/input_identity_audit.json)。
- [运行环境](provenance/environment.json)、[依赖清单](provenance/packages.txt)、[实际命令与耗时](provenance/commands.jsonl)、[前置命令](provenance/setup_commands.txt)。每条运行命令的 stdout/stderr 和退出码以同名前缀 `.log`/`.exitcode` 保存。
- [状态分层 CSV](analysis/stratified_metrics.csv)、[逐源样本 CSV](analysis/source_metrics.csv)、[逐组风险 CSV](analysis/group_risks.csv)、[覆盖统计](analysis/coverage.json)。

## 运行与身份

代码来源：`fix/jar-acquisition-diagnostics-v2`，fetch 后远端与指定提交相同。实验 worktree 为 `/data4/ybwang/Data-Collection-action-pilot-v2-20261023`，独立 detached checkout，运行期间源码未变。源码 hash：`de5602492cc5099111eaacc6693f9f28e41d1a9e7293f34c95c5aee8b6ce3195`。

使用已有 `/data4/ltfeng/qmix/venv/bin/python`，`PYTHONNOUSERSITE=1`，Python 3.11.14、PyTorch 2.6.0+cu124、NumPy 1.26.4、SciPy 1.17.1。`CUDA_VISIBLE_DEVICES=0`，JAR 命令明确指定 `--device cuda`；启动时 GPU 0/1 均空闲，选择 GPU 0 的 A100 串行执行。Pilot 通过 tmux 会话 `jar-action-pilot-v2-20261023` 运行，一个实验进程。未运行 INLA 或 R，没有基础设施修复、CPU 回退、重训、阈值或算法改动。

Smoke：2026-10-23 15:32:26.629–15:32:32.457，耗时 5.828 秒。Pilot：15:35:05.076–15:37:07.032，耗时 121.956 秒。时区 Asia/Shanghai；JSON 时间使用 UTC，计时包含程序启动与报告输出。

原始数据和 checkpoint 路径均可用，无需 `--data-root` 或 `--path-map`。预检及运行后审计验证七个数据集全部 76 个注册文件、14 个模型与 sidecar、训练归一化和冻结协议。Sidecar 字节哈希也与此前服务器资产清单一致。Room/Movement/Metro/Tetouan/HAR 使用真实 val；Occupancy/Seoul 重新执行 train_nested 划分校验。构建器按元数据排除了 Occupancy 的五个、Seoul 的三个训练重叠候选，再按固定哈希顺序选取各两个开发样本；正式入选样本与两个模型的训练记录交集均为零，没有测试数据参与。

## 完整性和解释边界

Smoke 重算 204 份预测；pilot 重算 8,782 份预测，包括 4,032 个单单位探查、2,249 个批次的单步/真实延续评价及 252 个起始预测。1,008 个状态证据文件哈希一致；全部购买账本可恢复、付费值精确回填、每状态探查动作最终成本和实际步数一致，计划摘要、筛选/评分遗憾恒等式以及保存的评价均核验通过。没有隐藏失败或缺失；两个运行命令均退出 0。

H3 只使用 168 个实际两步状态行；84 个实际仅一步的目标 30% 状态仅参与 H1/H2。空状态在三个来源中相同，因此 252 行不是 252 个独立状态，更不是独立样本；每任务内跨来源去重后共 196 个状态、112 个 H3 状态。所有统计先平均同源种子，保留状态来源与实际已购比例。13 个没有正预测收益动作的状态，其错误乐观比例保留为 null。

本轮结论是状态相关的价值失配和混合筛选/评分损失。建议下一轮优先做固定候选与 decoder 的价值校准干预；Seoul 的部分局部多步正例和其他来源的反例均保留。H3 不能解释为完整在线策略更好，不能声称已经提高测试精度或降低采集费用。论文及旧结果均保留。

`--resume` 已传入两个运行命令，但输出目录均为新建，没有前轮任务结果被复用。保存的重复空状态属于预先登记的来源分层，未据此增加独立样本数；smoke 与 pilot 的输出/证据完全分开。

## 实际执行命令

完整环境和逐条 argv、PID、开始/结束时间及退出码在 provenance 中；以下是核心命令，均使用上面的原 Python 环境。

```bash
export PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES=0
python server/action_value_diagnostics.py build --profile smoke --results results --manifest artifacts/jar-action-pilot-v2/smoke.json
python server/action_value_diagnostics.py check --manifest artifacts/jar-action-pilot-v2/smoke.json --device cuda --report artifacts/jar-action-pilot-v2/smoke-preflight.json
python -m collectbench.action_value_diagnostics --manifest artifacts/jar-action-pilot-v2/smoke.json --output artifacts/jar-action-pilot-v2/smoke --device cuda --resume
python server/action_value_diagnostics.py build --profile pilot --results results --manifest artifacts/jar-action-pilot-v2/pilot.json
python server/action_value_diagnostics.py check --manifest artifacts/jar-action-pilot-v2/pilot.json --device cuda --report artifacts/jar-action-pilot-v2/pilot-preflight.json
python -m collectbench.action_value_diagnostics --manifest artifacts/jar-action-pilot-v2/pilot.json --output artifacts/jar-action-pilot-v2/pilot --device cuda --resume
```

输出通过 `scripts/run_logged.py` 原样保存，包装器返回子进程退出码；不会由 tee 掩盖失败。单 GPU 启动和 gate 检查保存在 [run_pilot.sh](scripts/run_pilot.sh)。离线核验/制表脚本均放在忽略的 artifacts 目录，未修改实验源码。最后的结果分支只添加本轮结果目录。

## 原始证据归档与还原

上传目录为 `results/jar-action-pilot-v2-20261023/`，分支同名，基于固定代码提交。结果提交号以 GitHub 当前分支提交及最终交付回执为准；它与上面的计算代码提交不同。不合并 main，不改写旧结果。

`raw_evidence.tar.gz` 完整包含 smoke/ 与 pilot/ 的所有文件：任务和 manifest 身份、每个状态的 paid_state.npz（含购买账本）、plan.json、evaluation.json、predictions.npz、result.json，以及所有运行器产生的失败/终止记录（本轮计数为零）。不删除任何状态、动作或预测来缩减体积。归档小于 80 MiB，使用单文件，无需分片拼接。

在本结果目录可执行 `tar -xzf raw_evidence.tar.gz`，得到 smoke/ 与 pilot/ 原相对结构。原 JSON 中的 task_directory 以实验仓库为工作目录，保留 `artifacts/jar-action-pilot-v2/...` 用于溯源；如需要原脚本直接读取，可把解包后的目录放回该实验路径，或映射执行路径。不要以结果分支的提交身份去恢复旧运行目录，因为运行器会拒绝源码身份改变。

`RAW_EVIDENCE_MANIFEST.json` 列出每个归档文件的 SHA-256；归档生成后逐文件读取并与原证据验证，归档 SHA-256 也记录在 `ARCHIVE_VERIFICATION.json`。`SHA256SUMS.json` 对全部上传文件（除校验清单本身）登记哈希。原始数据、模型和第三方环境不重复上传，身份与原路径完整记录。
