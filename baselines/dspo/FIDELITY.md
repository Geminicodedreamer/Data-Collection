# DSPO implementation correspondence

| Component | Official source | Active benchmark source |
|---|---|---|
| original MLP | upstream/model/mlp.py | model.py 直接加载 MLP |
| alternating optimizer | upstream/cylinder2D/DSPO_mlp_cy.py | baseline.py / fit |
| implicit observations | upstream/utils/ImplicitLayer.py | rbf_fd.py |
| RBF-FD | upstream/utils/RBFFD_grad.py | rbf_fd.py |
| revised Adam | upstream/cylinder2D/DSPO_optimizer_cy.py | baseline.py 的位置更新 |

## Restored core

恢复作者 MLP 分支的完整交替循环：每轮多 epoch 重建网络训练、PHS3+多项式 RBF-FD 插值与隐式观测导数、观测损失梯度到位置的链式求导、revised Adam 边界反射、最佳状态回退。已经移除一步展开内循环近似。

## Necessary changes for the current fourteen datasets

RBF-FD 在 benchmark 入口使用相同 PHS3、局部 stencil 和多项式增广系统的 NumPy/SciPy 求解，避免依赖上游机器专用二进制；原始 RBF/Cython 全部保留在 native/。一维场只保留非恒定坐标轴，不强行构造退化的二维多项式系统。内外场均来自官方训练集中的不相交记录；MLP 输入添加一个预算槽以支持边缘块的最大余数配额。原论文 Cylinder 的全部网络分支保留。

所有方法保留训练/验证/测试边界、真实预算、自然缺失及分组观察单位。
标准块是内存边界，跨块的物理相关性不在当前协议中；原地理坐标和机器人
动力学也不能从这些索引数组中恢复。完整原任务代码另有入口，不将两种任务混称。

## Provenance and results

固定版本和所有原始文件哈希见 upstream.lock.json；共享输入数据哈希见
dataset_manifest.json。vendor/ 或 native/ 中的必要兼容补丁与原始快照分开。
旧实现保存在 legacy_adapted.zip，旧服务器成绩不代表当前版本。
本次验证限于代码、语法、数据合同和隔离元信息入口；没有重新训练、推理，
也没有声称复现作者发表的数值结果。


## Single-seed revision r1: edge-stencil geometry

The actual Beijing training edge tile had four distinct columns: its degree-five polynomial basis was rank deficient despite 128 valid nodes. Each stencil now selects the highest configured-or-lower degree with a full-column-rank training-coordinate basis. PHS3, neighbors, regularization, inner/outer folds and objective are unchanged. Effective-degree counts are recorded in training history. Remaining singular systems still fail explicitly. The earlier failed attempt and source are retained in the compact queue; no test values or metrics determine this adaptation.
