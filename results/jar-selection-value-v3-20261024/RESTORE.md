本归档保留失败，不会把原始失败转换成通过。固定代码提交为 `c6c0971d12ea0ac32dd0fe159f6b8b1e036cbd2d`；Python/NumPy 等版本见 `provenance/environment.json` 和安装约束。离线核验仅使用保存的数组重算指标，无需重新购买、模型推理或原始数据目录。

在本结果目录执行：

```bash
sha256sum -c SHA256SUMS
sha256sum -c ARCHIVE_SHA256SUMS
mkdir /absolute/new/restore-directory
tar -xzf raw-evidence.tar.gz -C /absolute/new/restore-directory
cd /absolute/new/restore-directory
sha256sum -c /absolute/results/jar-selection-value-v3-20261024/evidence_members.sha256
```

归档无需分片；`ARCHIVE_SHA256SUMS` 给出完整归档 SHA-256，`publication/archive_manifest.json` 给出字节数、逐成员哈希和文件数。未归档安装后的依赖二进制与缓存，其版本、安装报告及约束完整保留。

在固定代码的独立 checkout、依赖可用的 Python 环境下执行：

```bash
python -m collectbench.selection_value_diagnostics --verify-only --output /absolute/new/restore-directory/smoke
python -m collectbench.selection_value_report --results /absolute/new/restore-directory/smoke/results.json --manifest /absolute/new/restore-directory/smoke/manifest.json --output /absolute/new/restore-directory/smoke/recomputed-report
diff -r /absolute/new/restore-directory/smoke/report /absolute/new/restore-directory/smoke/recomputed-report
```

前两个命令预期都退出 **1**，因为原始匹配状态任务失败；应同时检查核验 JSON 精确为 `verified_with_failed_runs`、9 条轨迹、45 个前缀、0 条轨迹失败，以及匹配状态完成 0、`failed_states=1`。最后的 `diff` 应退出 0。仅检查退出码 1 并不足以确认还原正确。

自动还原脚本 `scripts/verify_archive.py` 逐项检查归档 SHA、成员 SHA、重新生成的核验 JSON 与原始文件一致、全部报告逐字节一致，并保存实际命令、stdout/stderr 和耗时。调用时设置 `JAR_V3_REPO` 为固定代码 checkout：

```bash
export JAR_V3_REPO=/absolute/fixed-code-checkout
python /absolute/results/jar-selection-value-v3-20261024/scripts/verify_archive.py /absolute/results/jar-selection-value-v3-20261024 /absolute/new/restore-directory
```

该脚本要求还原目录尚不存在，写入新的 `publication/restore_verification.json` 和验证日志；用于新的验证时应先复制结果目录，保留上传版本原始哈希。它不会重跑轨迹、启动 pilot 或绕过 smoke 停止条件。
