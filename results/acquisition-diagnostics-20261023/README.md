# JAR 诊断实验：2026-10-23

46 个原始源样本 × 选择种子 0/1/2，共 138 个配对任务，全部已尝试：136 个成功、2 个失败。成功唯一指标 1099 条；另保留 4 条选点失败记录，CSV 共 1103 行。全成功计划的 1104 条指标中缺 5 条，均由 HAR `har_08522` 的冻结候选容差拒绝造成，没有用补跑或调参替代失败。

采用同一组已训练模型，三个种子仅是选择重复。原始阈值保持不变；没有重训、没有修改论文。

## 阅读入口

| 产物 | 路径 |
|---|---|
| 完整结果 | [full/results.json](full/results.json) |
| 唯一指标及失败行 | [full/records.csv](full/records.csv) |
| 八个条件的逐数据集指标 | [analysis/REPORT.md](analysis/REPORT.md) |
| 选点/重建归因、规划收益、阈值效应 | [analysis/INTERPRETATION.md](analysis/INTERPRETATION.md) |
| 原始 138 任务 manifest | [manifest.json](manifest.json) |
| CUDA 与数据/模型预检 | [preflight_r2.json](preflight_r2.json) |
| 七数据集独立 smoke 核验 | [smoke_verification.json](smoke_verification.json) |
| 正式 paid-mask/成本/指标核验 | [full_verification.json](full_verification.json) |
| 冻结阈值审计 | [threshold_audit.json](threshold_audit.json) |
| room 验证集参考误差复算 | [room_threshold_development.json](room_threshold_development.json) |
| metro 验证集参考误差复算 | [metro_threshold_development.json](metro_threshold_development.json) |
| 参考误差复算摘要 | [threshold_development_summary.json](threshold_development_summary.json) |
| checkpoint、sidecar、数据身份 | [artifact_inventory.json](artifact_inventory.json) |
| 运行后身份复核 | [provenance/postrun_identity.json](provenance/postrun_identity.json) |
| 精确代码版本 | [provenance/code_version.json](provenance/code_version.json) |
| 环境与同版本 INLA 依赖修复 | [provenance/environment_r2.json](provenance/environment_r2.json) |
| 所有进程日志、退出码 | [logs/](logs/) |
| 失败清单 | [analysis/failure_inventory.json](analysis/failure_inventory.json) |
| 成本、失败中止位置、缓存统计 | [analysis/evidence_summary.json](analysis/evidence_summary.json) |
| 运行与离线分析脚本 | [scripts/](scripts/) |

## 实验和核验

`tests/collection`：67 passed；preflight：通过；独立 `smoke_r2`：7/7 任务、56/56 指标通过。正式产物完整性通过（`integrity_passed=true`），但有科学失败，因而完成性总标志为 `passed=false`，控制器退出码为 1。

同任务内成功选点的实际成本一致，交叉重建共用完全相同的 paid mask 和付费观测，保存的预测在付费位置精确回填。1099 条成功指标全部重算一致，无重复键。运行后 45 项身份检查通过：七数据集全部 76 个注册文件、14 个 checkpoint、14 个 sidecar、源码、冻结配置及 INLA 程序/依赖均匹配。

正式 INLA 的 413 条成功重建中有 313 条新计算、100 条缓存复用（92 ASTS、8 Full）；缓存行没有记录为新解码耗时。原始 smoke 的 7 个失败任务/21 条 INLA 失败行也完整保留，修复同版本依赖后使用了独立目录。

## 版本与执行

- 实验源码提交：`3500035e21c2cef3be51494371f9d6cb95de61ce`（main 已确认包含 `3500035`）。
- 源码摘要：`948123c8f5a2307ad4f71942897eee73afed316b9ec63a30fd45b4ccb924be30`。
- 原始服务器产物目录：`/data4/ybwang/jar-diagnostics-20261023`。
- 正式 tmux 会话：`jar-diag-formal-20261023`，2026-10-23 12:31:50–12:52:44，Asia/Shanghai。
- 19 个互不重叠分片，`--device cuda --resume`，通过 `CUDA_VISIBLE_DEVICES=0/1` 使用两张当时空闲的 A100；INLA 沿用 CPU/R。
- 实际执行分片以 [formal_schedule.json](formal_schedule.json) 为准。formal_manifests 目录和 provenance 同时保留了未执行的早期分片草案；不可通过遍历整个目录来恢复运行。
- 原始数据和模型绝对路径均存在，未使用 path-map，也未改写预期哈希。为使仓库内冻结索引哈希匹配原服务器字节，运行工作区的 14 个 index.jsonl 恢复为原 CRLF；JSON 内容未变，这些数据字节恢复没有提交到结果分支。
- Python 3.11.14、实际导入 NumPy 1.26.4 / SciPy 1.17.1 / PyTorch 2.6.0+cu124，R 4.5.3 / INLA 26.08.07。实际模块路径在 postrun_identity.json 中。

## GitHub 交付与原始证据

本目录发布于 `diagnostics/jar-20261023` 分支。实验源码提交与结果发布提交是不同概念；上面的源码提交是计算全部指标所用版本。

GitHub 交付包中的 `raw_evidence.tar.gz` 包含所有正式分片、两轮 smoke、INLA 缓存、每个成功/失败 attempt 的状态、购买账本、预测和日志，以及用于字节恢复的原始索引副本。在本目录执行 `tar -xzf raw_evidence.tar.gz` 可恢复其相对目录结构。JSON 中的服务器绝对路径保留用于溯源；迁移到其他服务器时需映射这些路径，现有模型与原始数据不重复上传。

官方 INLA 下载包和依赖二进制不重复上传；下载 URL、官方 MD5、SHA256、原生程序身份及修复方法均在 provenance 中。`SHA256SUMS.json` 对上传的所有文件（除该清单本身）逐一登记哈希。原服务器目录另外保留这些未上传的运行依赖。

汇总目录 `full` 只用于读取，不可作为 acquisition runner 的恢复目录。原服务器如需恢复控制器，命令为 `bash --noprofile --norc /data4/ybwang/jar-diagnostics-20261023/scripts/run_formal.sh`；控制器会跳过已结束的分片，包括含科学失败的分片，避免无意替换失败记录。
