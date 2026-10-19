# ASTS implementation correspondence

| Component | Official source | Active benchmark source |
|---|---|---|
| full ASTS functions | upstream/asts.R | baseline.py 与 original/run_asts.R |
| native original data | upstream/origin.data.Rdata | original/run_asts.R |
| GA comparison | upstream/ga_inla.R | 保留原始伴随比较代码 |
| INLA-SPDE / AR1 | inla_worker.R | inla_backend.py |

## Restored core

恢复随机抑制初始化、距离/边界约束、alpha/range/间距参数网格、多次随机重启、训练期累计残差选择、原生 R-INLA Matérn-SPDE、空间坐标协变量、Laplace 推断；R worker 接受有效 period 时使用 AR1 分组。没有 GP 近似替代。

## Necessary changes for the current fourteen datasets

benchmark 使用训练拟合的归一化值，替代只适用于正 PM 值的 log 变换；索引几何替代 UTM。因独立记录没有可验证的共同月份，benchmark 不伪造 AR1 时序；原数据入口保留真实月份的完整 AR1。残差选点只能看训练场，部署不读取完整测试目标。归一化几何的 range/距离网格与原 UTM 参数不同；二维 Matérn 网格使用 alpha>1。原生入口修复原脚本的函数定义顺序、循环计数、未移除已选验证站点、PM 字段命名及文件名大小写。

所有方法保留训练/验证/测试边界、真实预算、自然缺失及分组观察单位。
标准块是内存边界，跨块的物理相关性不在当前协议中；原地理坐标和机器人
动力学也不能从这些索引数组中恢复。完整原任务代码另有入口，不将两种任务混称。

## Provenance and results

固定版本和所有原始文件哈希见 upstream.lock.json；共享输入数据哈希见
dataset_manifest.json。vendor/ 或 native/ 中的必要兼容补丁与原始快照分开。
旧实现保存在 legacy_adapted.zip，旧服务器成绩不代表当前版本。
本次验证限于代码、语法、数据合同和隔离元信息入口；没有重新训练、推理，
也没有声称复现作者发表的数值结果。
