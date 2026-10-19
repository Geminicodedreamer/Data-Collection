# PGA-DPS implementation correspondence

| Component | Official source | Active benchmark source |
|---|---|---|
| DPS sampler | upstream/MRI_Reconstruction/DPSLayerMemory.py | model.py 调用原始类 |
| PGA-DPS / Proximal | upstream/MRI_Reconstruction/myModel.py | model.py 的 PGADPSModel / Proximal |
| adversarial objective | upstream/MRI_Reconstruction/trainModel.py | baseline.py 的 fit |
| discriminator | upstream/MRI_Reconstruction/discriminatorModel.py | vendor/discriminator.py |

## Restored core

恢复了作者 DPS 采样层、无放回 Gumbel 分组选择、先验 logits、逐轮独立 SampleNet、LSTM、逐轮三步近端重建器，以及 MRI 分支的判别器、对抗损失、特征匹配和独立 logits 学习率。

## Necessary changes for the current fourteen datasets

现有数据使用直接观测，MRI Fourier 观测算子在 benchmark 入口中替换为分组掩码乘法。输入输出通道按数据集扩展；小于 7 的维度只在 SampleNet 内补零。原始 Fourier、分类、HSI 分支均保留，可通过 original.py 运行；它们不是直接观测实验的同一任务。

所有方法保留训练/验证/测试边界、真实预算、自然缺失及分组观察单位。
标准块是内存边界，跨块的物理相关性不在当前协议中；原地理坐标和机器人
动力学也不能从这些索引数组中恢复。完整原任务代码另有入口，不将两种任务混称。

## Provenance and results

固定版本和所有原始文件哈希见 upstream.lock.json；共享输入数据哈希见
dataset_manifest.json。vendor/ 或 native/ 中的必要兼容补丁与原始快照分开。
旧实现保存在 legacy_adapted.zip，旧服务器成绩不代表当前版本。
本次验证限于代码、语法、数据合同和隔离元信息入口；没有重新训练、推理，
也没有声称复现作者发表的数值结果。
