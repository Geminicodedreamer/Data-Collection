# 归档还原与离线重算

归档 `raw-evidence.tar.gz` 包含本目录的 smoke/pilot manifest、预检、所有原始运行产物与报告、完整预测/购买证据、日志、环境和 provenance。Git 通过有序 part 保存该档，每片小于 80 MiB。`PART_SHA256SUMS` 校验各片，`ARCHIVE_SHA256SUMS` 校验合并档，`evidence_members.sha256` 校验全部原始成员。归档完成后的发布日志、还原校验和最终保留检查位于 `publication/`，由顶层 `SHA256SUMS` 覆盖。还原只会到新的空目录，不依赖被归档之外的预测数据。

在本目录运行：

```bash
sha256sum -c SHA256SUMS
sha256sum -c PART_SHA256SUMS
cat raw-evidence.tar.gz.part-* > /absolute/path/raw-evidence.tar.gz
(cd /absolute/path && sha256sum -c /absolute/results/jar-selection-value-v3-cli-fix-20261024/ARCHIVE_SHA256SUMS)
mkdir /absolute/new/restore-directory
tar -xzf /absolute/path/raw-evidence.tar.gz -C /absolute/new/restore-directory
cd /absolute/new/restore-directory
sha256sum -c /absolute/results/jar-selection-value-v3-cli-fix-20261024/evidence_members.sha256
```

执行归档保存的 `publication/restore_verification.json` 所记录的固定代码环境命令，可独立复算完整轨迹指标/购买账本、匹配状态动作和报告：

```bash
python -m collectbench.selection_value_diagnostics --verify-only --output /absolute/new/restore-directory/smoke
python -m collectbench.selection_value_report --results /absolute/new/restore-directory/smoke/results.json --manifest /absolute/new/restore-directory/smoke/manifest.json --output /absolute/new/restore-directory/smoke/recomputed-report
python -m collectbench.selection_value_diagnostics --verify-only --output /absolute/new/restore-directory/pilot
python -m collectbench.selection_value_report --results /absolute/new/restore-directory/pilot/results.json --manifest /absolute/new/restore-directory/pilot/manifest.json --output /absolute/new/restore-directory/pilot/recomputed-report
```

用 `diff -r` 比较各阶段原有 `report/` 与 `recomputed-report/`，应逐字节相同。report/verify 脚本预期 exit 0。策略从保存的轨迹数组与账本重算，不会再次执行购买或访问隐藏值；manifest 和环境身份仍绑定于本轮固定代码提交。原数据、检查点和 sidecar 在结果分支不做副本，其路径及 SHA-256 见冻结 manifest、预检和 `provenance/postrun_input_audit.json`。恢复后若要重新执行模型推理，应重新满足原数据和检查点身份核验。

`publication/restore_verification.json` 记录归档逐片、合并文件及成员校验， smoke/pilot 的独立 `verify-only`、重建报告和字节级差异结果。
