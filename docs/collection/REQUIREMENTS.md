# 方案到代码的实现映射

| 要求 | 代码与配置 |
|---|---|
| 14 数据集、当前/旧路径、原索引、尾段、自然缺测 | collectbench/data.py、development.py、legacy_runtime/ |
| 物理位打包掩码、little 位序、原行号、填充检查 | SparseDataset.stored_mask、preflight_dataset |
| 固定可购买目标与固定质量分母、重叠组、原始真值写回 | contracts.py、quality.py |
| 单位/异价/公开相关费用、模拟更大组购、原子支付、缓存与用途账本 | costs.py、data.build_task、oracle.py |
| 连续共同质量 LP、残差及对偶方向检查 | methods/quality_acquisition/feasibility.py |
| 最小冲突、高阶冲突、冲突外真实候选 | conflicts.py、cover_bound.py |
| 安全覆盖对偶下界、硬预算 Bellman、正确缓存 | cover_bound.py、exact.py |
| 动作裁剪、深度限制、全部分支期望与超时回退 | approximate.py |
| 训练历史、低秩/概率/简单重建、连续条件化与失配返回 | candidates.py、workflows.reference_reconstruction |
| 随机/便宜/分层/方差/disagreement/误差改善/一步质量 | methods/heuristics.py |
| 原文 HEC 目标、共同连续输出、区域构造费用 | methods/hec_adapter.py |
| 主动多矩阵采样的明确改名适配 | baseline_adapters/matrix_allocation.py、heuristics.py |
| 五个原作者核心、训练方式及能力声明 | baseline_adapters/native.py、baselines/*/collection_adapter.json |
| PGA/SGP 实际采购轮次和可用预测 | 两个 baseline.iter_select、native_rounds 产物 |
| Q/B/X 协议、单记录全局费用上限与合法终态 | config.py、runner.py、synthetic.py |
| 有界 MAE 与 exceedance 分离、冻结核验、跨组/版本/检查错误预算 | verification.py、e7_*.yaml |
| 重复缓存样本、昂贵抽样停止、组购费用和写回前损失 | oracle.py、verification.py |
| 故意无效的重复区间诊断隔离 | diagnostics.py |
| train/tune/run 隔离、嵌套来源划分、独立随机流 | workflows.py、development.py、worker.py |
| 断点续跑、随机状态、账本恢复、失败保留 | runner.py、checkpoint.py、traces.py、execution.py |
| 长期存活 worker、环境隔离、模型缓存 | worker.py、execution.py、environments/ |
| 确定性模型复用、真实训练费用与模型/环境清单 | workflows.train、aggregate 的 inventory 输出 |
| 固定目标/剩余/原量纲误差、失败费用与实际成功率 | quality.py、metrics.py、artifacts.py |
| 自然独立单元、主随机流依赖、宏平均、条件成功费用比 | statistics.py、artifacts.py |
| 全来源 schema、哈希链、记录完整性与预注册覆盖 | artifacts.py、traces.py |
| 元数据冻结 AVG/SUM/COUNT、逐值来源与版本 | metrics.evaluate_queries、delivery.npz |
| CSV/TSV、PGFPlots、原始非单调预算曲线 | artifacts.export_tex、plotting.py |
| E0–E11、组件消融、预算/成本/组购/重叠/偏离/规模/历史扫描 | experiments/collection/suites/ |
| 九类必要合同与数学性质验收源码 | tests/collection/test_*.py |

方案中的实际 smoke、数值验收、pilot、训练记录和正式实验属于运行工作。本次依据用户明确要求只构建系统代码，未执行这些运行工作，也没有生成相应成功记录。原始方案保存在同目录 IMPLEMENTATION_SPEC.md。
