# SGP-AIPP：独立完整源码工程

本目录包含完整的作者公开仓库，以及恢复核心结构后的 14 数据集入口。
代码、配置和运行入口独立，不导入公共代码目录或兄弟算法。
14 个数据集统一保留在 ../sparse_reconstruction/datasets/processed，
本目录不再保存基准数据副本。project.json 的 data_root 配置默认共享数据根目录；
run.py、experiment.py、verify.py 都支持 --data-root 指定其他数据位置，
也可以设置 SPARSE_DATA_ROOT 环境变量。数据校验元信息见 dataset_manifest.json。

直接加载完整作者 sgptools 包，调用 GPflow/TensorFlow 的 ContinuousSGP、AugmentedSGPR、IPPTransform、OSGPR_VFE 与原优化器；默认使用 Attentive 非平稳核，支持 NeuralSpectral/RBF，并逐次以真实采集数据更新流式后验和重新规划。

## 目录

- upstream/：固定 commit 的完整官方快照，不修改；逐文件哈希见 upstream.lock.json。
- native/：官方实验可运行副本；本地路径补丁见 native_patches.json。
- baseline.py 与方法模型文件：14 数据集的完整核心实现。
- runtime/：本项目自己的加载器、预算、训练辅助、CLI 和评测。
- dataset_manifest.json：共享输入数据的文件大小和 SHA-256；不包含数值数据。
- project.json：本项目配置，包括共享数据根目录 data_root。
- config.json：正式配置；不再默认只取 8 个训练块拟合。
- run.py：单数据集训练/选点；experiment.py：训练、重载及完整测试评估。
- original.py：原论文实验入口；original_recipes.json：本地入口和原任务数据说明。
- verify.py、validation.json：语法、源码、数据及隔离入口检查。
- FIDELITY.md：源码对应关系、适配变更及验证边界。
- legacy_adapted.zip：本次替换前的简化版本备份，不参与运行。

## 环境与入口

建议每种方法使用独立的 Python 3.10/3.11 环境。先进入本目录：

~~~powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python run.py describe
~~~

Linux/macOS 对应使用 .venv/bin/python。ASTS 还需 R-INLA；可显式执行
Rscript setup_r.R 安装到本目录 .R/library。该安装命令不会训练模型。
SGP-AIPP 使用 TensorFlow/GPflow；安装耗时与神经方法环境相互独立。

~~~powershell
python run.py fit --dataset har --rate 0.2 --seed 0 --checkpoint runs/har.json
python run.py select --dataset har --checkpoint runs/har.json --output runs/har.npz
python experiment.py --datasets movement_rss seoul_bike --rates 0.2 --seeds 0
~~~

experiment.py 不截断训练/测试记录，按 config.json 的正式轮数训练，
重新加载权重后评估全部 test 记录。生成每条预测、日志、训练历史和 metrics.json。
指定 --datasets 可选择任一现有数据集；不指定时遍历全部 14 个。
共享数据路径应指向包含 datasets/processed 的根目录，例如
D:/codeforinfra/qmix/sparse_reconstruction；搬移代码后用 --data-root 覆盖。
experiment.py 会把该路径传递给训练、重载及评测过程。
--config 或 run.py fit --set KEY=JSON_VALUE 用于显式修改配置。
不同方法、数据集、采样率分别训练；新格式不兼容旧简化版权重。

## 原论文任务

~~~powershell
python original.py --list
python original.py --recipe aipp --dry-run
python original.py --recipe aipp
~~~

完整官方源码和原配置均已保存。原论文的 MRI/物理场/地理数据与这 14 个
数据集是不同任务，未公开打包的数据仍需依原仓库说明准备到本目录相应位置。
ASTS 的原始 Rdata 已随官方仓库保存。原入口需要的额外依赖见
requirements-native.txt；GPU/分布式及 RBF 编译要求沿用原分支说明。
原生实验的训练并没有在本次工作中执行。

## 14 数据集协议

electricity、har、bsds500、beijing_air、household_power、appliances_energy、
mhealth、metro_traffic、daily_sports、occupancy_detection、room_occupancy、
seoul_bike、tetouan_power、movement_rss。

加载器保留原 train/val/test、训练拟合的归一化、自然缺失、RGB 分组、
多通道时间点分组及可变长度记录。不缩放图像；使用非重叠补零块控制内存，
默认未分组 (32,8)、分组时序 (128,1)、RGB (16,16)。
最大余数分配保证整条记录的精确采样预算。测试选点器只能通过预算化的
ObservationOracle.acquire 读取观测值；测试真值仅在独立评测器使用。

## 检查与当前状态

~~~powershell
python -m pip install -r requirements-check.txt
python verify.py --hash-data
~~~

检查所有 Python/R 语法、官方源码 SHA-256、数据文件 SHA-256、14 个
metadata/index/normalization 合同；仅复制代码和配置到临时位置后，
使用 python -I 和显式 --data-root 运行 describe，验证不借用父目录代码导入路径。
验证不导入深度学习模型、不加载数值数据数组、不执行训练/推理。
官方代码的历史转义字符 SyntaxWarning 会原样记录，不视为 SyntaxError。
完整源码、核心移植和代码目录独立性已交付；原论文指标与新版本数值性能尚未验证。
