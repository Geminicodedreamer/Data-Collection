# 质量约束数据采集系统 CollectBench

本项目根据《实验计划与代码改造》构建统一的数据采购、重建、质量规划、独立核验和评测系统。默认入口是 `python -m collectbench`。原作者基线及其来源锁定文件继续保留。

已上传的实验结果位于 `results/`。新增的 JAR 选点／重建交叉实验、在线决策对照、GPU 用法及可直接交给服务器 chat 的提示词见 [诊断实验运行指南](server/ACQUISITION_DIAGNOSTICS.md)。该入口复用现有模型与冻结阈值，不必重新训练全部基线。下面的统一入口保留原 CollectBench 工作流。

## 安装与目录

使用 Python 3.10 或以上版本，在仓库根目录执行：

```powershell
python -m pip install -e .
```

当前数据根目录为 `data/sparse_data`，包含 14 个数据集。可通过 `--data-root` 或 `COLLECTBENCH_DATA_ROOT` 指定其他位置；该路径始终是数据集目录的共同父目录。旧目录结构通过 suite 的 `data_layout: legacy` 显式选择。

- `collectbench/`：合同、数据、收费 oracle、核验、执行、恢复、统计和产物校验。
- `methods/quality_acquisition/`：共同质量 LP、最小冲突、覆盖对偶下界、精确 Bellman、有限前瞻及历史候选模型。
- `methods/heuristics.py`、`methods/hec_adapter.py`：同模型选择器与 HEC 原文目标参考实现。
- `methods/baseline_adapters/`：五个文献基线、固定预算计划与公共停止器。
- `experiments/collection/suites/`：E0–E11、原生预算比较、核验及敏感性配置。
- `methods/joint_acquisition/`：JAR 联合重建与效果预测、条件规划、单步及冻结顺序对照。
- `tests/collection/`：合同、数学性质、JAR、诊断配对和阈值审计测试。
- `docs/collection/`：架构、合同证明依据、要求映射与操作说明。

## 统一入口

以下是完整训练与评测接口；已训练模型的诊断实验请使用上面的独立指南。

```powershell
python -m collectbench preflight --data-root data/sparse_data --suite experiments/collection/suites/e0.yaml
python -m collectbench train --suite experiments/collection/suites/pilot.yaml
python -m collectbench tune --suite experiments/collection/suites/pilot.yaml --freeze-output artifacts/pilot_protocol.json
python -m collectbench run --suite experiments/collection/suites/e4_exact.yaml --resume
```

全部数据主协议需要先训练全部数据的模型，并基于开发/验证数据冻结配置：

```powershell
python -m collectbench train --suite experiments/collection/suites/e1_main.yaml
python -m collectbench tune --suite experiments/collection/suites/e1_main.yaml --freeze-output artifacts/frozen_protocol.json
python -m collectbench run --suite experiments/collection/suites/e1_main.yaml --protocol artifacts/frozen_protocol.json --resume
python -m collectbench run --suite experiments/collection/suites/e2_budget.yaml --protocol artifacts/frozen_protocol.json --resume
python -m collectbench run --suite experiments/collection/suites/e7_audit.yaml --protocol artifacts/frozen_protocol.json --resume
python -m collectbench aggregate --manifest artifacts/collection/main_run_manifest.json
python -m collectbench export-tex --manifest artifacts/collection/main_run_manifest.json --output artifacts/collection/figures
```

每个 suite 使用不同的 manifest 文件名。代码、数据或预注册任务清单发生改变时，恢复操作会拒绝混用旧运行。费用与质量合同变体使用独立 run ID。

## 文献基线与独立环境

PGA-DPS、PhySense、DSPO 使用 PyTorch；SGP-AIPP 使用 TensorFlow/GPflow；ASTS 使用 R-INLA。环境定义在 `experiments/collection/environments/`，各方法原有 requirements 和 `FIDELITY.md` 保留。应从仓库根目录创建这些环境。ASTS 的 R 部分使用 `baselines/asts/setup_r.R`。

在 suite 的 `environment_paths` 中填入相应环境的 Python 可执行文件。可参考 `configs/environments.example.json`。主进程通过长期存活 worker 调度，不会为每条记录重新加载相同 checkpoint。

```powershell
python -m collectbench train --suite experiments/collection/suites/e1_native.yaml
python -m collectbench tune --suite experiments/collection/suites/e1_native.yaml --freeze-output artifacts/native_protocol.json
python -m collectbench run --suite experiments/collection/suites/e1_native.yaml --protocol artifacts/native_protocol.json --resume
python -m collectbench run --suite experiments/collection/suites/e2_native_budget.yaml --protocol artifacts/native_protocol.json --resume
```

PGA-DPS 与 SGP-AIPP 提供实际逐轮重建迭代器，适配层保存对应的已付费轮次预测。统一 Q 轨道在完整原生预算阶段交付，使用冻结的公共候选模型检查该解码器的输出，再进入独立核验。静态模型没有被标成任意时刻可交付。不同预算模型按采购并集收费。

## 合同与交付

目标固定为有效且可购买的条目；整组存在无效通道时，该原生采购单位不进入目标。已购真值原样覆盖输出，分组误差的分母保持固定。自然缺测位置保留不可用来源标记。

每个任务输出 `delivery.npz`、`ledger.json`、`events.jsonl`、`checkpoint.npz`、`run.json`；离线评价另写 `analysis.json`。认证成功时输出与最终预测、观察状态和合同版本绑定的 `certificate.json`。

`delivery.npz` 的来源编码为：0 不属于可评价目标，1 估计值，2 初始化采购，3 主动采购，4 核验采购。费用归属取首次付款用途，重复读取不重复收费。

全部数值数据均支持经验质量评价。严格 MAE 认证只用于显式有界域，BSDS500 使用原生 RGB 域；全部数据可使用独立冻结的 exceedance 合同。该合同与 MAE 分开冻结、运行和汇总。有限候选模型内可行不等于现实认证。

详细接口和统计依据见 [系统说明](docs/collection/SYSTEM.md)，要求对应关系见 [实现映射](docs/collection/REQUIREMENTS.md)。

## 来源与旧入口

本地基线提交是 `1ad948ba0e303aaf940aa5aff88d83cbedbe8c33`，方案引用的提交是 `33e14a2114efd361763ba7a388d8a54f2d05438c`。执行产物保存实际 commit、完整代码哈希、数据哈希和环境；不会将本地代码冒充引用快照。数据元数据与存储清单位于 `experiments/collection/source_inventory.json`。

旧 README 保存在 `docs/legacy/README.original.md`。旧 QMIX 加速脚本和 `mini_experiment.py` 不属于新流水线，汇总器只接受新 schema 和显式 manifest。
