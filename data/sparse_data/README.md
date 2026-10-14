# 稀疏还原数据集使用说明

本包仅包含电力、人体运动、自然图像三个整理后的数据集，以及本使用说明。完整参考值保存一份，稀疏观测以已经生成的位掩码保存，不需要原版生成脚本、原始下载包或审查报告。

## 1. 数据规模与划分

| 数据集 | 一个样本的参考形状 | 训练 | 验证 | 测试 |
|---|---|---:|---:|---:|
| electricity | 672 × 370，一周的多用户用电时序 | 1,016 | 20 | 41 |
| har | 128 × 6，2.56 秒的六通道运动信号 | 5,903 | 1,449 | 2,947 |
| bsds500 | 321 × 481 × 3 或 481 × 321 × 3，完整 RGB 原图 | 200 | 100 | 200 |

电力参考数组保留全部 370 列，有效掩码按现有主评测协议保留训练期已有有效观测的 348 个用户。无效位置不得用于误差评价。HAR 按受试者划分，图像保留官方划分；电力窗口不跨时间划分边界，训练窗口有重叠，验证和测试窗口不重叠。

## 2. 目录与文件

```text
sparse_reconstruction_data/
  README.md
  conditions.json
  electricity/
    values.npy
    valid_mask.npy
    timestamps.npy
    observed_masks.npy
    index.jsonl
    metadata.json
    normalization.json
  har/
    values.npy
    observed_masks.npy
    index.jsonl
    metadata.json
    normalization.json
  bsds500/
    images/train/*.npy
    images/val/*.npy
    images/test/*.npy
    observed_masks.npy
    index.jsonl
    metadata.json
    normalization.json
```

- `values.npy`：未归一化的完整参考值。电力形状为 `[140256, 370]`，HAR 为 `[10299, 128, 6]`，均使用 float64。图像分别存储原尺寸 RGB uint8 数组。
- `valid_mask.npy`：电力参考值的有效位置，已排除既有质量规则对应位置及无训练观测用户。HAR 和图像的有效掩码为全真，见各自元数据。
- `timestamps.npy`：电力原始时间标签，15 分钟间隔；保持发布者提供的葡萄牙本地时钟表示，不能直接当作 UTC。
- `index.jsonl`：每行一个样本，包含 ID、划分、原始数组索引或时间切片、图像文件位置及 `mask_array_index`。
- `metadata.json`：字段、形状、通道、观测单位、来源与许可等必要信息。
- `normalization.json`：训练集拟合的均值和标准差，或图像固定的 255 缩放因子。
- `observed_masks.npy`：真实保存的稀疏观测位掩码，形状为 `[样本数, 45, 打包字节数]`，dtype 是 uint8。它不是直接的 0/1 掩码。

## 3. 稀疏条件和掩码

`conditions.json` 列出 45 种条件：5 种保留率（10%、20%、40%、60%、80%）× 3 种模式（random、regular、block）× 3 个种子（0、1、2）。保留率以有效观测单位为分母，数量取 `floor(rate*n+0.5)` 并限制为 1 到 n-1，因此实际保留率会有离散取整差异。

读取 `observed_masks[mask_array_index, condition_index]` 后，需要使用 `np.unpackbits(..., bitorder='little', count=观测单位数)` 解码，忽略最后一个字节中的填充位，再按行优先顺序重塑：

- 电力：解码为 `[672, 370]`，每个用户每个时间点为一个观测单位。
- HAR：解码为 `[128]`，同一个时间点的 6 个通道一起保留。
- 图像：解码为 `[H, W]`，同一个像素的 RGB 一起保留。

HAR 和图像需把解码掩码广播到完整通道维度。目标位置为 `valid_mask & ~observed_mask`。筛选测试/验证行后，仍须使用原记录的 `mask_array_index`，不能给子集重新从零编号后去读取掩码。

## 4. 最小读取示例

仅需 Python 和 NumPy：

```text
pip install numpy
```

下面的通用函数可以直接复制到你的项目中。数据通过内存映射读取，避免一次性加载全部大型掩码文件。

```python
from pathlib import Path
import json
import numpy as np


def load_sample(data_root, dataset, split="test", sample_number=0,
                rate=0.2, pattern="random", seed=0):
    root = Path(data_root)
    folder = root / dataset
    metadata = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
    conditions = json.loads((root / "conditions.json").read_text(encoding="utf-8"))["conditions"]
    condition_index = next(
        c["index"] for c in conditions
        if c["retention_rate"] == rate and c["pattern"] == pattern and c["seed"] == seed
    )
    records = [json.loads(line) for line in
               (folder / "index.jsonl").read_text(encoding="utf-8").splitlines()
               if line.strip()]
    record = [r for r in records if r["split"] == split][sample_number]

    if dataset == "electricity":
        refs = np.load(folder / "values.npy", mmap_mode="r", allow_pickle=False)
        eligibility = np.load(folder / "valid_mask.npy", mmap_mode="r", allow_pickle=False)
        start, stop = record["start"], record["stop"]
        values = np.asarray(refs[start:stop])
        valid = np.asarray(eligibility[start:stop])
        unit_shape = values.shape
    elif dataset == "har":
        refs = np.load(folder / "values.npy", mmap_mode="r", allow_pickle=False)
        values = np.asarray(refs[record["array_index"]])
        valid = np.ones(values.shape, dtype=bool)
        unit_shape = (values.shape[0],)
    elif dataset == "bsds500":
        values = np.load(folder / record["values_file"], allow_pickle=False)
        valid = np.ones(values.shape, dtype=bool)
        unit_shape = values.shape[:2]
    else:
        raise ValueError("dataset must be electricity, har or bsds500")

    packed = np.load(folder / "observed_masks.npy", mmap_mode="r", allow_pickle=False)
    unit_mask = np.unpackbits(
        packed[record["mask_array_index"], condition_index],
        bitorder="little", count=int(np.prod(unit_shape))
    ).reshape(unit_shape).astype(bool)
    if metadata["observed_masks"]["channel_grouped"]:
        observed = np.broadcast_to(unit_mask[..., None], values.shape).copy()
    else:
        observed = unit_mask
    observed &= valid
    target = valid & ~observed

    normalization = json.loads((folder / "normalization.json").read_text(encoding="utf-8"))
    if dataset == "bsds500":
        normalized_truth = values.astype(np.float32) / normalization["divisor"]
    else:
        mean = np.asarray(normalization["mean"])
        std = np.asarray(normalization["std"])
        normalized_truth = ((values - mean) / std).astype(np.float32)
    x = np.where(observed, normalized_truth, np.float32(0))

    return {
        "sample_id": record["sample_id"],
        "x": x,
        "observed_values": np.where(observed, values, 0),
        "values": values,
        "valid_mask": valid,
        "observed_mask": observed,
        "target_mask": target,
        "normalization": normalization,
    }
```

将 `data_root` 改为解压后 `sparse_reconstruction_data` 的实际路径：

```python
sample = load_sample(
    data_root="./sparse_reconstruction_data",
    dataset="har", split="test", sample_number=0,
    rate=0.2, pattern="random", seed=0
)
print(sample["sample_id"], sample["x"].shape)
print("observed values:", sample["observed_mask"].sum())
print("evaluation values:", sample["target_mask"].sum())
```

## 5. 训练与评价

模型输入使用 `x` 和 `observed_mask`，完整 `values` 仅作为监督/评价目标，不能把完整真值作为输入。填充零不代表真实观测到零，因此必须同时传入观测掩码。图像的数组布局是 HWC，模型若要求 CHW，需要同时调整数值和掩码布局。

若模型输出归一化值，先恢复到原始单位，再只在 `target_mask` 上评价：

```python
# prediction_normalized 是你的模型输出，与 sample["x"] 形状相同。
params = sample["normalization"]
if "divisor" in params:
    prediction_original = prediction_normalized * params["divisor"]
else:
    prediction_original = (
        prediction_normalized * np.asarray(params["std"])
        + np.asarray(params["mean"])
    )
mask = sample["target_mask"]
mae = np.abs(prediction_original - sample["values"])[mask].mean()
```

比较不同方法时，使用相同的数据划分、条件索引和已保存掩码。不同领域的单位和量级不同，应分别报告误差。完整参考中真实峰值、运动波形和自然图像细节保持原样，统计疑点没有被自动替换或插值。
