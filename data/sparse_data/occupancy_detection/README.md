# 办公室占用检测（occupancy_detection）

本目录独立包含此数据集的原始文件、清洗结果、全部实际观测掩码、质量记录和示例。来源批次：v3。
参考数组：20560 × 4；样本数：158；训练/验证/测试：110/16/32。

- values.npy：完整连续参考数值；valid_mask.npy：可抽样/评分的有效位置。
- index.jsonl：每个样本的划分和行/通道切片；normalization.json：只由训练参考拟合的归一化参数。
- metadata.json：通道、划分、有效性和来源说明，consolidated_layout提供本目录的文件路径。
- raw/：官方原始ZIP和source.json来源/作者/许可/SHA-256记录。
- masks/：observed_masks.npy实际掩码、conditions.json条件表、unit_counts.npy逐样本单元数和metadata.json位序说明。
- quality/：此数据集的质量验证、异常候选、重复检查、划分记录和预览图。
- examples/：三种模式下保留20%观测的NPZ示例。

## 读取样本和掩码

以下示例的工作目录为当前数据集子目录；i是index.jsonl行号，condition_index是conditions.json条件索引。

```python
import json
from pathlib import Path
import numpy as np
folder = Path(".")
rows = [json.loads(line) for line in (folder/"index.jsonl").read_text(encoding="utf-8").splitlines()]
i, condition_index = 0, 0
r = rows[i]
selection = (slice(r["start"], r["stop"]), slice(r["channel_start"], r["channel_stop"]))
values = np.load(folder/"values.npy", mmap_mode="r")[selection]
valid = np.load(folder/"valid_mask.npy", mmap_mode="r")[selection]
meta = json.loads((folder/"masks/metadata.json").read_text(encoding="utf-8"))
packed = np.load(folder/"masks/observed_masks.npy", mmap_mode="r")
counts = np.load(folder/"masks/unit_counts.npy")
units = np.unpackbits(packed[i, condition_index], bitorder="little", count=int(counts[i])).astype(bool)
observed = np.broadcast_to(units[:, None], values.shape) if meta["grouped_channels"] else units.reshape(values.shape)
target = valid & ~observed
observed_values = np.where(observed, values, 0)
```

完整values用于监督/评分；稀疏模型输入必须结合observed_mask，未观测输入置零。RSS参考轨迹保持原始长度，掩码尾部存储补零不代表额外观测。

## 数据协议与来源

- 划分：Chronological approximately 70/10/20 over original sorted observations; windows never cross split boundaries or acquisition gaps
- 有效性：Finite readings; humidity 0..100; light and CO2 nonnegative; negative Celsius temperatures remain valid
- 参考值：Parsed original numeric measurements; no interpolation, smoothing, clipping or resampling
- 官方划分处理：Official files retained via source row mapping; reconstruction split is chronological across all three files, not the original classification split. datatest predates datatraining.

来源：[Occupancy Detection](https://archive.ics.uci.edu/dataset/357)。作者：Candanedo, L. (2016)。[DOI 10.24432/C5X01N](https://doi.org/10.24432/C5X01N)。许可：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。
本次整合复制原始数据、参考数组、有效掩码和观测掩码，数值内容保持一致；调整了元数据文件路径，并为第二批五个数据集补充了从原始索引计算的unit_counts.npy，便于所有子目录使用相同读取方式。
