# 可直接发给服务器 chat 的提示词

请在 `Geminicodedreamer/Data-Collection` 运行 **JAR 选点价值受控诊断 v3**，完成后上传独立结果分支。目标是查清 Full-JAR 为什么输给 Random，以及在相同已购状态下，选中的点是否确实带来重建收益；不预设 JAR 必须赢。

使用远端 `fix/jar-selection-value-v3` 分支，运行前记录完整代码提交：

```bash
git fetch origin refs/heads/fix/jar-selection-value-v3:refs/remotes/origin/fix/jar-selection-value-v3
git rev-parse origin/fix/jar-selection-value-v3
```

创建独立 checkout/worktree，保留现有数据、模型、未提交改动及旧结果，不使用 `reset --hard` 或 `clean`。以刚获取的提交作为本轮固定代码；运行中不更新代码。阅读该提交的 `docs/JAR_SELECTION_VALUE_DIAGNOSIS.md`。

复用 `results/configuration/jar_configs.json` 和 `frozen_protocols.json` 指定的 JAR 检查点和原始准备数据。路径改变时，对 build 命令显式添加 `--path-map OLD=NEW`，必要时添加 `--data-root /实际准备数据根目录`；不要换模型、阈值或样本。无需 ASTS、INLA 或 R，不重训。

先安装项目要求的 Python 包并确认 CUDA 版 PyTorch 可用，保存 `nvidia-smi`、Python/PyTorch/CUDA 版本和完整 stdout/stderr。然后依次执行：

```bash
python server/selection_value_diagnostics.py build --profile smoke --results results --manifest artifacts/jar-selection-value-v3/smoke.json
python server/selection_value_diagnostics.py check --manifest artifacts/jar-selection-value-v3/smoke.json --device cuda:0 --report artifacts/jar-selection-value-v3/smoke-preflight.json
python -m collectbench.selection_value_diagnostics --manifest artifacts/jar-selection-value-v3/smoke.json --output artifacts/jar-selection-value-v3/smoke --device cuda:0 --resume
python -m collectbench.selection_value_report --results artifacts/jar-selection-value-v3/smoke/results.json --manifest artifacts/jar-selection-value-v3/smoke/manifest.json --output artifacts/jar-selection-value-v3/smoke/report
```

Smoke 应完成九条轨迹及匹配状态回放，自动核验通过后再运行：

```bash
python server/selection_value_diagnostics.py build --profile pilot --results results --manifest artifacts/jar-selection-value-v3/pilot.json
python server/selection_value_diagnostics.py check --manifest artifacts/jar-selection-value-v3/pilot.json --device cuda:0 --report artifacts/jar-selection-value-v3/pilot-preflight.json
python -m collectbench.selection_value_diagnostics --manifest artifacts/jar-selection-value-v3/pilot.json --output artifacts/jar-selection-value-v3/pilot --device cuda:0 --resume
python -m collectbench.selection_value_diagnostics --verify-only --output artifacts/jar-selection-value-v3/pilot
python -m collectbench.selection_value_report --results artifacts/jar-selection-value-v3/pilot/results.json --manifest artifacts/jar-selection-value-v3/pilot/manifest.json --output artifacts/jar-selection-value-v3/pilot/report
```

Pilot 固定为七个数据集 × 两个开发记录 × 两个选择种子 × 两个预算（20%、40%）× 九个策略，共 **504 条完整轨迹**；另有初始态和目标已购 20% 状态的匹配选点回放。使用 val/train_nested 开发记录，不使用测试集调参。先单进程使用一块 GPU；禁止静默回退 CPU。中断后只在代码、运行环境和 manifest 完全一致时续跑同一目录。

所有策略固定同一解码器、初始状态、费用、阈值和批次上限。匹配状态的所有选点先保存，再揭示真实值；真实收益只进入离线评价。每步报告 NMAE、ρ、原始组误差、购买位置和费用，收益分解为直接消除误差与未购位置重建变化。四个随机批次是局部随机参照，不把候选数量当独立样本。保持所有负结果和失败记录，不更换失败样本或放宽核验。

注意新驱动器使用共同的 fresh-conditioned-worlds 采样协议，取消旧候选拒绝门；这是显式新对照协议，不能把旧 Table 4 的结果当本轮复现结果混在一起。

若 smoke 核验或 CUDA 预检失败，保存日志并停止长实验，报告原因。Pilot 某些任务失败时保留全部已完成证据，生成包含失败清单的报告；不要擅改算法来让实验通过。不要开启额外参数搜索、重训、测试集运行或修改论文。完成后停止，等待结果分析。

将本轮 manifest、预检、日志、`REPORT.md`、CSV/JSON、全部轨迹预测/购买账本、`matched_state_probes` 的计划/预测证据和自动核验报告上传到新分支 `results/jar-selection-value-v3-<日期>`，目录使用同名。保留历史结果，不合并 main。大证据档可拆成小于 80 MiB 的有序归档分片，附每片及合并档 SHA-256 和还原说明；上传前验证可还原、可重算。

最后给我代码提交、结果提交、结果链接、完成/失败数量、GPU 和耗时，并按数据集回答：

1. 相同费用下 Full/Random 的 NMAE 和 ρ 谁更好？
2. 改目标、去掉 effect 筛选、改单步、改为预测世界误差评分，分别带来什么变化？
3. 完全相同状态下，选点是否优于随机批次？改善来自直接购买，还是传播到未购位置？
4. 哪些结果支持修正评分，哪些更像掩码/解码器失配，哪些仍无法判断？

不得把开发集局部改善称为已经证明最终方法优于 SOTA。
