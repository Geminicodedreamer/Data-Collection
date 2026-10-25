# 论文实验部分写作材料

## 方法与比较范围

本文提出的方法为 JAR（Joint Acquisition and Reconstruction）。五个对照为 PGA-DPS、PhySense、DSPO、SGP-AIPP、DR-Cell。JAR 学习重建与采集决策，并在统一付费观测接口和质量分组约束下进行固定预算评估。算法与训练配置以逐条 execution_spec.json 和所引用的训练元数据为准。

DR-Cell 为独立复现及分组单元固定预算适配版本；论文应保留这一实现说明。每个数据集训练一套 DR-Cell 模型，训练 200 轮，完成训练后冻结权重用于四档预算，训练回合以训练集 MAE 目标或有效单元全采集结束，不以第一档评估预算限制训练。

## 数据集与划分

七个数据集为 Room Occupancy、Occupancy Detection、Movement RSS、Metro Traffic、Tetouan Power、Seoul Bike、HAR。每方法每预算的测试样本数依次为 4、4、8、4、4、4、18，共 46。样本清单在 settings/test_panel.json；数据来源、官方划分、样本索引、归一化与字段说明在 datasets/。本包不含原始数值数据集。

Movement RSS 的一个采购单元同时返回四个 RSS 通道，HAR 同时返回六个通道；其他数据的单位定义以各数据集 metadata.json 和实际 unit_map_hash 为准。比较基于相同目标条目、采购单元、分组、归一化、预算成本及冻结阈值，导出时已逐项核验。

## 实验协议

预算为完整采购成本的 20%、30%、40%、50%。每档六方法共 276 条评估，四档合计 1104 条。实际花费受离散采购单元约束，可略低于上限。所有对照均使用原生完整付费单元，不能将一个组内的多个通道算作多次独立采购。

训练仅使用登记的训练样本；冻结阈值和模型选择来自原训练/验证协议。最终测试结果不参与参数选择。40% 中除 DR-Cell 外的五方法复用历史成功产物；其数据与评估契约已核验一致。历史产物与本轮产物的代码/环境/检查点可能不同，不能笼统声称四档使用同一权重；逐项来源见 training/model_provenance.json、execution_spec.json 及原始 source_commit/code_hash。

50% HAR 的 JAR 修复了预算耗尽后仍进行未来候选拒绝检查的结束边界，重跑 18 条全部成功。全部采购记录和原先成功的 17 条预测/误差保持一致，证据在 audit/JAR_HAR50/。

## 指标与统计

主指标 fixed_nmae 为所有目标条目的 abs(prediction-reference)/task.scales 均值，包括已付费观测写回；remaining_nmae 仅计算未采购条目。分组 rho 为各 group_loss/epsilon 的最大值；true_quality_pass 要求 rho 不大于 1 加数值容差。指标实现留存在 reference_evaluator/，冻结契约见 settings/evaluation_contracts.json。

论文总均值应先对每个数据集内的样本求平均，再对七个数据集等权。HAR 有 18 个测试样本，不能直接将所有 46 个样本合并平均后称为数据集等权结果。AVG、SUM、COUNT 查询的绝对误差见 results/query_summary.json；单位不同的数据集不能直接合并原始查询误差。

当前仅 seed=0；样本标准差不是多随机种子标准差，不能据此声称算法差异统计显著。单条评估耗时保留在结果中，但不同方法及历史预算的硬件与执行环境存在差异；训练成本、排队和进程启动开销也不能与评估 end_to_end_seconds 混为一谈。

## 表格与可视化数据

RESULTS_BY_BUDGET.md 为完整结果表，OVERALL_RESULTS.md 为总体均值，tables/b20.tex 至 b50.tex 可作为论文 LaTeX 表格片段。results/summary_for_paper.json 提供均值、样本标准差、排名、达标数和耗时；每条 delivery.npz 是小型最终预测，包含目标预测、目标索引、来源标记等，可用于后续重建展示。未付费真值没有作为决策输入。
