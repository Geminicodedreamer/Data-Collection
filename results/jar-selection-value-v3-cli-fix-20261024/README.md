# JAR 选点价值受控诊断 v3（命令行入口修复版）

Pilot 已完成并通过 smoke / pilot 的完整核验。结果以独立目录保存在结果分支 `results/jar-selection-value-v3-cli-fix-20261024`，基于代码提交 `929cdaaf3230c66a784ff855b557474ed6ddd667`。旧失败结果和原仓库的未提交文件均保留，未合并 main。

- Smoke：9/9 轨迹，45 个购买前缀，3 个匹配状态、36 个等费用动作，失败 0。
- Pilot：28/28 记录选择任务，504/504 轨迹，2016 个前缀，84 个匹配状态、1008 个动作，失败 0；两预算的完整配对来源均为 2/2，无排除面板。
- CUDA：NVIDIA A100-PCIE-40GB，物理 GPU 1、UUID `GPU-29217002-9548-52fc-06a1-7045f669b3a0`，通过 `CUDA_VISIBLE_DEVICES=1` 映射为 `cuda:0`。PyTorch `2.6.0+cu124`、CUDA 12.4、Python 3.11.14。
- Smoke 执行 5.27 秒；Pilot 主运行 172.43 秒；预检、verify 和自动报告及依赖安装的逐命令耗时见 [timing.json](timing.json)。Pilot 单进程用时很短，主要是每数据集的小规模本地推理与规划；该命令墙钟时间不等于 GPU 内核时间。
- 使用七个注册数据集的原始准备数据、冻结 JAR 检查点/sidecar 和阈值。七数据集全哈希、开发划分和 CUDA 推理预检通过；阈值未改，没有评估 test 记录。

修复后 smoke 与旧失败版的同九条轨迹比较通过：全部购买掩码、证据数组（含预测）、每步 NMAE/ρ 和费用均一致。代码修复只使原先因空数据源缓存而失败的匹配状态回放实际完成；未改变选择算法或轨迹指标。对比细节在 [smoke_comparison.json](smoke_comparison.json)。

## 结果观察

Full 只在 Movement 两个预算下同时优于 Random 的 NMAE/ρ。HAR 两个预算的 ρ 和原始最大组误差较低，但 NMAE 较高；Room 40% 和 Metro 20% 的 ρ 较低，但它们原始最大组误差仍更高。除 Movement 外，Random 的 NMAE 均更低。Full 与 Random 每个任务的费用相同。

预注册改变目标、取消 effect 候选筛选、改单步和使用 sampled-world reconstruction error 后，效果依数据集/预算而异。去除 effect 筛选和改 global 目标在 Room、Metro、Tetouan、Seoul 的一些面板降低了 NMAE；它们并不保证改善 ρ。Sampled-world 评分没有稳定的跨数据集优势。

匹配状态回放不支持 Full 的根动作有普遍优势：Random 来源的目标 20% 已购状态上，七个数据集的 Full 根动作平均 NMAE 都高于四批随机均值；Full 来源状态上只有 Movement 的两条记录一胜一负，其余六组均高于随机均值。取不超过目标费用的最后一个前缀，实际已购比例为 10.1%–20.0%，具体比例见分析表。差距的常见分解是 Full 动作直接购买误差消除相近或较高，但未购位置的重建改善较差；Tetouan 和 Seoul 的 Full 来源状态上直接项也落后。有限动作回放不能区分评分失准与解码器对自适应掩码的不稳健。

每个数据集只有两个开发记录；种子 0/1 是同一训练检查点下的选择重复，不是独立模型重复。请将这些读作开发集诊断，不是已证明的方法改进或优于 SOTA。完整按数据集、预算、指标和干预解释见 [ANALYSIS.md](ANALYSIS.md)，基础自动报告见 [pilot/report/REPORT.md](pilot/report/REPORT.md) 与 [pilot/report/MATCHED_STATE_REPORT.md](pilot/report/MATCHED_STATE_REPORT.md)。

## 可复核文件

- `smoke.json`、`pilot.json` 及各自输出中的 `manifest.json`：完整注册任务与输入哈希。
- `smoke-preflight.json`、`pilot-preflight.json`：数据、模型、sidecar、开发划分与 CUDA 检查。
- `smoke/` 和 `pilot/`：自动 `results.json`、逐轨迹指标、每步计划和购买账本 `prefix.json`、预测/真值/掩码数组、`records.csv`、`verification.json`；匹配状态目录保存先计划 `plan.json` 再评价的预测证据及账本。
- `*/report/`：`REPORT.md`、匹配状态报告、JSON 汇总及配对/源记录 CSV。`ANALYSIS.md` 和 `analysis/` 包含额外清楚标注数据集、预算、基线的数值比较。
- `provenance/`：固定提交、修复 diff、安装报告与版本、`nvidia-smi`、环境、全部准确命令/参数/stdout-stderr/耗时、运行前后身份审计和对旧结果的保留校验。
- `FAILURES.json`：两阶段记录的失败清单（空）。归档及还原重算见 [RESTORE.md](RESTORE.md)、`publication/archive_manifest.json` 和 `publication/restore_verification.json`。

归档不打包本地安装的依赖二进制、临时文件和缓存；准确依赖版本和 pip 安装报告保存在 provenance。原始检查点、数据没有复制进结果分支，其冻结路径和哈希保存在 manifest/preflight/身份审计中。 归档包装器曾因还原校验的临时目录冲突失败；该失败仅在发布导出阶段，实验结果不受影响。重试使用新还原目录，保留失败日志，并在成功后执行完整哈希、验证与报告复算。
