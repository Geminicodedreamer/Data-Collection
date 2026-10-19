# PhySense implementation correspondence

| Component | Official source | Active benchmark source |
|---|---|---|
| full transformer | upstream/Sea-Temperature/models/physense_for_sea_crossattn_walk.py | vendor/physense.py |
| flow matching | upstream/Sea-Temperature/runners/exp_senseiver_rect_flow_sea.py | baseline.py / flow_loss |
| placement optimization | upstream/Sea-Temperature/runners/exp_senseiver_rect_flow_sea_walk.py | baseline.py / fit |
| field interface | model.py | ConditionalFlow |

## Restored core

使用作者完整的 12 层 Transformer、交叉注意力/自注意力、AdaLN、时间嵌入、参考点距离位置编码与最终输出层；恢复 logit-normal 时间的 rectified-flow matching 预训练和冻结重建器后的投影位置优化。

## Necessary changes for the current fourteen datasets

vendor 文件只参数化尺寸/通道，并把硬编码 CUDA 位置张量改为可迁移的 buffer；注意力层没有缩小。场被补零至原 3×3 patch 的倍数，损失仍排除填充/缺失项。14 个数据集没有共享物理日历，real-time context 固定为零；位置使用局部索引。完整海温、流场、汽车分支在 native/ 中，原论文物理数据需按原 README 准备在本目录。

所有方法保留训练/验证/测试边界、真实预算、自然缺失及分组观察单位。
标准块是内存边界，跨块的物理相关性不在当前协议中；原地理坐标和机器人
动力学也不能从这些索引数组中恢复。完整原任务代码另有入口，不将两种任务混称。

## Provenance and results

固定版本和所有原始文件哈希见 upstream.lock.json；共享输入数据哈希见
dataset_manifest.json。vendor/ 或 native/ 中的必要兼容补丁与原始快照分开。
旧实现保存在 legacy_adapted.zip，旧服务器成绩不代表当前版本。
本次验证限于代码、语法、数据合同和隔离元信息入口；没有重新训练、推理，
也没有声称复现作者发表的数值结果。
