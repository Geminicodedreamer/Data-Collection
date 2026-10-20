# 稀疏还原数据集

当前版本：source-completion-20261020。14个同名子目录，共33,859个样本。
所有数据集均使用masks/存放实际观测掩码及其说明；有效记录、跨站联合样本和原生尾段已同步。

| 数据集 | 训练 | 验证 | 测试 | 掩码位置 |
|---|---:|---:|---:|---|
| electricity | 1,016 | 21 | 42 | masks/observed_masks.npy |
| har | 5,903 | 1,449 | 2,947 | masks/observed_masks.npy |
| bsds500 | 200 | 100 | 200 | masks/observed_masks.npy |
| beijing_air | 146 | 20 | 43 | masks/observed_masks.npy |
| household_power | 1,006 | 142 | 283 | masks/observed_masks.npy |
| appliances_energy | 95 | 14 | 29 | masks/observed_masks.npy |
| mhealth | 5,865 | 1,828 | 1,833 | masks/observed_masks.npy |
| metro_traffic | 174 | 32 | 63 | masks/observed_masks.npy |
| daily_sports | 5,700 | 1,140 | 2,280 | masks/observed_masks.npy |
| occupancy_detection | 113 | 16 | 33 | masks/observed_masks.npy |
| room_occupancy | 277 | 42 | 76 | masks/observed_masks.npy |
| seoul_bike | 36 | 5 | 12 | masks/observed_masks.npy |
| tetouan_power | 254 | 37 | 73 | masks/observed_masks.npy |
| movement_rss | 104 | 106 | 104 | masks/observed_masks.npy |

每个子目录保留原始values.npy或images/布局、JSONL索引、JSON元数据和训练归一化；观测掩码统一为masks/observed_masks.npy，关联masks/metadata.json、conditions.json与unit_counts.npy。
45条件保持原有保留率×模式×种子顺序，实际位打包仍为uint8和little位序。

北京空气的常规样本含全部12站×11变量，共132列。HAR仍以6个测量轴为默认目标，补存的三轴body_acc.npy为官方派生辅助信号。MHEALTH纳入活动0与尾段，不跨受试者或活动段。电力values保留370用户，valid_mask与实际掩码保持原有348训练支持用户口径，全部370用户的源有效性另存source_valid_mask.npy。

## 读取一个样本

使用索引在全部index.jsonl中的行号读取masks；筛选划分后不要重新编号。尾段与RSS按实际长度读取，数值本身不做补零或插值。

~~~python
from pathlib import Path
import json
import numpy as np

def load_sample(data_root, name, split='test', sample_number=0, condition_index=9):
    folder = Path(data_root) / name
    meta = json.loads((folder/'metadata.json').read_text(encoding='utf-8'))
    rows = [json.loads(s) for s in (folder/'index.jsonl').read_text(encoding='utf-8').splitlines() if s.strip()]
    i, r = [(i,r) for i,r in enumerate(rows) if r['split'] == split][sample_number]
    if name == 'bsds500':
        values = np.load(folder/r['values_file'])
        valid = np.ones(values.shape, dtype=bool)
    elif name == 'har':
        values = np.load(folder/'values.npy', mmap_mode='r')[r['array_index']]
        valid = np.isfinite(values)
    else:
        sel = (slice(r['start'],r['stop']), slice(r.get('channel_start',0),r.get('channel_stop',None)))
        values = np.load(folder/'values.npy', mmap_mode='r')[sel]
        valid = np.load(folder/'valid_mask.npy', mmap_mode='r')[sel]
    counts = np.load(folder/'masks/unit_counts.npy')
    packed = np.load(folder/'masks/observed_masks.npy', mmap_mode='r')
    grouped = meta['grouped_channels']
    unit_shape = values.shape[:-1] if grouped else values.shape
    units = np.unpackbits(packed[i,condition_index],bitorder='little',count=int(counts[i])).reshape(unit_shape).astype(bool)
    observed = np.broadcast_to(units[...,None],values.shape).copy() if grouped else units
    observed &= valid
    target = valid & ~observed
    norm = json.loads((folder/'normalization.json').read_text(encoding='utf-8'))
    if name == 'bsds500':
        normalized = values.astype(np.float32)/norm['divisor']
    else:
        cols = slice(r.get('channel_start',0),r.get('channel_stop',None))
        normalized = ((values-np.asarray(norm['mean'])[cols])/np.asarray(norm['std'])[cols]).astype(np.float32)
    x = np.where(observed, normalized, np.float32(0))
    return dict(sample_id=r['sample_id'],values=values,valid_mask=valid,observed_mask=observed,target_mask=target,x=x)
~~~

完整values只用于监督/评价。自然缺测继续保留，不填造真值；所有评价位置均为valid_mask AND NOT observed_mask。当前校验见SYNC_VALIDATION.json，受管理文件清单见SYNC_MANIFEST.json。旧质量附件的适用版本见各子目录quality/HISTORICAL_ARTIFACTS.md。
