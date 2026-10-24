"""Render the study interpretation and raw quality-group table from saved metrics."""
import argparse
import json
from collections import defaultdict
from pathlib import Path

from common import aggregate, csv_write, read

p = argparse.ArgumentParser()
p.add_argument('--root', type=Path, required=True)
a = p.parse_args()
root = a.root
s = read(root / 'summary.json')
reg = read(root / 'registration.json')
means = {(r['dataset'], r['decoder_condition'], r['selector']): r for r in s['dataset_means']}
datasets = sorted({key[0] for key in means})
winner = s['selected_global_combination']
rank = {(r['decoder_condition'], r['selector']): r for r in s['global_ranking']}
paired = {(r['dataset'], r['decoder_condition'], r['contrast']): r for r in s['paired_means']}
adapt = {(r['dataset'], r['selector'], r['decoder_condition'], r['contrast']): r for r in s['adaptation_means']}
specs = {r['dataset']: r for r in reg['base_panel']['tasks']}
group_rows = []
for r in read(root / 'results.json')['results']:
    for name, loss in json.loads(r['group_losses_json']).items():
        threshold = specs[r['dataset']]['thresholds'][name]
        group_rows.append(dict(dataset=r['dataset'], decoder_condition=r['decoder_condition'],
            selector=r['selector'], sample_id=r['sample_id'], selection_seed=r['selection_seed'],
            adaptation_seed=r['adaptation_seed'], group=name, raw_group_loss=loss,
            threshold=threshold, group_ratio=loss / threshold))
group_means = aggregate(aggregate(group_rows,
    ['dataset', 'decoder_condition', 'selector', 'group', 'sample_id'],
    ['raw_group_loss', 'threshold', 'group_ratio']),
    ['dataset', 'decoder_condition', 'selector', 'group'], ['raw_group_loss', 'threshold', 'group_ratio'])
csv_write(root / 'analysis/quality_group_dataset_means.csv', group_means)

def m(d, c, arm):
    return means[d, c, arm]

def pair(r):
    return f"{r['fixed_nmae']:.6f} / {r['rho']:.6g}"

norm = winner['macro_normalized_nmae']
matched_random = rank[winner['decoder_condition'], 'random']['macro_normalized_nmae']
timing = s['timing']
cache = read(root / 'analysis/cache_audit.json')
profiles = read(root / 'study-status.json')['profiles']
states = sum(r['verification']['matched_state_probes']['verified_states'] for r in profiles)
actions = sum(r['verification']['matched_state_probes']['verified_actions'] for r in profiles)
lines = [
    '# ASTS 选点与 JAR 重建：受控协同实验结果', '',
    f"预登记规则选择的全局组合为 **原 ASTS 选点＋随机掩码续训 JAR**（`{winner['selector']} / {winner['decoder_condition']}`）。"
    f"宏平均归一化 NMAE 为 **{norm:.6f}**，相对原冻结 Random 的 1.0 降低 **{1-norm:.2%}**；"
    f"相对同一随机续训条件下 Random 的 {matched_random:.6f} 降低 **{1-norm/matched_random:.2%}**。"
    '后者是两个宏平均归一化分数的比值，分数据集数值见下表。', '',
    '最稳妥的机制结论是：原 ASTS 的最终布局在五个数据集降低平均 NMAE；JAR 残差反馈布局、条件协方差互补性和混合掩码续训均未形成一致收益。'
    '本轮没有选出“全部改动叠加”的赢家。', '',
    f"**执行完成：**正式轨迹 {s['pilot_trajectories']}/1568，smoke {s['smoke_trajectories']}/196，"
    f"失败／缺失轨迹 {s['failed_or_missing_records']}；{states} 个物理回放状态、{actions} 个动作行全部核验通过。"
    '这些状态跨模型条件重复，不能当作彼此独立的统计样本。', '',
    '## 代码、运行范围和公平性', '',
    f"- 固定代码：`{s['code']['source_commit']}`；源代码哈希：`{s['code']['code_hash']}`。",
    '- 代码分支：[`feat/asts-jar-hybrid-20261024`](https://github.com/Geminicodedreamer/Data-Collection/tree/feat/asts-jar-hybrid-20261024)。',
    '- 结果分支：[`results/asts-jar-synergy-20261024`](https://github.com/Geminicodedreamer/Data-Collection/tree/results/asts-jar-synergy-20261024/results/asts-jar-synergy-20261024)。',
    '- 七集、每集两个共同留出的开发记录、选择种子 0/1、40% 预算、八种选择器。冻结模型一次；随机／混合续训各用三个匹配种子。',
    '- 所有策略使用相同数据、初始空掩码、单位费用、冻结阈值、批次上限和 fresh-conditioned-worlds 协议。逐前缀的已购单位数、揭示条目数与实际费用完全相同。',
    '- 原 ASTS 直接策略的最终掩码与原生适配器一致。中间轨迹按原生 tile 扫描顺序拼接后分批；这不是原 ASTS 的在线策略。',
    '- 42 个新续训检查点、21 对训练日程，均为同一父模型的继续训练；每个 256 次更新。先验与收益头权重不变，但编码表示改变仍可能影响收益头输出。',
    '- 开发记录均排除 JAR、ASTS 实际及配置训练名单的并集。旧 Seoul 重叠预检在运行前停止，经用户授权登记新共同面板；旧记录、失败日志均保存。没有依据误差更换记录。',
    '- 两条记录不必属于两个独立人／时间块；独立单元标识保存在 records.csv。选择种子、续训种子、四个局部随机批次都不当作新独立数据样本。',
    '- 未调用新 INLA/R，未开展额外参数搜索、测试集评估或论文修改。', '',
    '## 等费用的最终误差', '',
    '每格为 **NMAE / ρ**，两者均越低越好。先平均每条记录的选择重复和全部适用续训重复，再等权平均两条记录。'
    '冻结对照隔离选点差异；最后两列使用相同随机续训条件，隔离最终布局差异。', '',
    '| 数据集 | 冻结 Random | 冻结 Full-JAR | 冻结 ASTS+JAR | 随机续训 Random | 选定组合 |',
    '|---|---:|---:|---:|---:|---:|',
]
for d in datasets:
    lines.append('| ' + d + ' | ' + ' | '.join(pair(m(d,c,arm)) for c,arm in
        [('frozen','random'),('frozen','jar_full'),('frozen','asts_jar'),
         ('random_control','random'),(winner['decoder_condition'],winner['selector'])]) + ' |')
lines += ['',
    '冻结 Full-JAR 仅在 movement_rss 的平均 NMAE 优于 Random（1/7）；其 ρ 在 HAR、movement、room 较低（3/7）。'
    '原 ASTS 的冻结 NMAE 优于 Random 为 5/7，ρ 为 3/7。选定组合相对同解码器 Random 也为 NMAE 5/7、ρ 3/7。'
    '不能把平均 NMAE 改善等同于全部质量组都改善。', '',
    'Room 的 columns_1/columns_3、metro 的 columns_1 保留原 1e-6 阈值。ρ 是每条轨迹的最大组损失／组阈值，'
    '此处展示的是这些最大比值的均值，不能用平均组损失反推。完整原始组误差在 records.csv 和 quality_group_dataset_means.csv。', '',
    '## 三项设计分别是否有效', '',
    '下表均是 treatment−control 的平均 NMAE，负值支持改动。JAR 反馈与规划／互补性列使用冻结解码器；'
    '续训两列固定原 ASTS 购买掩码。训练反馈布局固定原 ASTS 初始化、间距和边界，使用原训练记录上的冻结 JAR 缺失位置 NMAE 残差；'
    '它并非对原 INLA 残差目标和搜索过程的逐项复现。', '',
    '| 数据集 | JAR反馈布局−原ASTS | 原ASTS加JAR规划−直接ASTS | Full互补−Full | 反馈互补−反馈规划 | 随机续训−冻结 | 混合续训−随机续训 |',
    '|---|---:|---:|---:|---:|---:|---:|',
]
for d in datasets:
    vals = [paired[d,'frozen',c]['delta_fixed_nmae'] for c in
        ['feedback_direct','planning_original_ASTS','complementarity_Full','complementarity_feedback']]
    vals += [adapt[d,'asts_jar','random_control','continuation_vs_frozen']['delta_fixed_nmae'],
             adapt[d,'asts_jar','mask_mixture','mixture_vs_random_control']['delta_fixed_nmae']]
    lines.append('| ' + d + ' | ' + ' | '.join(f'{v:+.7f}' for v in vals) + ' |')
lines += ['',
    '1. **JAR 反馈布局有局部作用，不能整体替代原 ASTS。**冻结条件下 HAR、metro、movement、room 的平均 NMAE 降低，'
    'occupancy、Seoul、Tetouan 升高；Seoul 的退化尤其明显。反馈布局的全局归一化分数 1.072043，原 ASTS 为 0.942016。'
    '高训练残差位置并不保证开发记录的最终重建收益。', '',
    '2. **批次互补性有条件价值。**在 Full-JAR 中改善五集，但 metro 的 NMAE 从 0.128864 增至约 0.227563；'
    '其全局分数从 1.791896 改善到 1.619846，仍劣于 Random。反馈布局规划中只在 HAR 改善平均 NMAE。'
    '这支持继续研究候选冗余，尚不能把该折扣启发式作为通用有效部件。', '',
    '3. **混合掩码的专门收益未得到支持。**在同一个原 ASTS 最终掩码上，混合续训相对匹配随机续训仅在 Seoul 降低平均 NMAE，'
    '其余六集升高；metro 的增量很小。全局分数 0.930093 高于随机续训的 0.922982。'
    '随机续训本身相对冻结改善五集，movement 和 room 变差，因此额外训练与掩码混合必须分开归因。', '',
    '原 ASTS 候选接入 JAR 规划后，只在 movement 降低平均 NMAE，其他六集增加。候选顺序确实能改变结果，'
    '但现有风险评分／规划也可能把原本较好的最终布局改差。这里没有穷举全部候选真实收益，不能精确分摊候选覆盖和候选内评分各占多少损失。', '',
    '## 完全相同状态下的一批购买', '',
    '所有动作先从同一已购状态规划并封存，再揭示真实值。四个随机批次先在本地平均。'
    '收益恒等式为 总 NMAE 改善＝直接购买消除的误差＋未购位置的带符号重建变化。'
    '以下是选定组合相对该状态随机批次的优势；after 差值越负越好，direct／remaining 优势越正越好。'
    '初始态去重一次；Random 和 Full 来源的目标20%状态分别报告，实际比例见 CSV。', '',
    '| 数据集 | 状态来源 | 目标已购 | after NMAE差 | 直接购买优势 | 未购位置优势 |',
    '|---|---|---:|---:|---:|---:|',
]
for r in s['matched_state_means']:
    if (r['decoder_condition'],r['selector']) == (winner['decoder_condition'],winner['selector']):
        lines.append(f"| {r['dataset']} | {r['state_origin']} | {r['requested_fraction']:.0%} | "
            f"{r['delta_fixed_nmae']:+.7f} | {r['delta_direct_removal']:+.7f} | {r['delta_remaining_change']:+.7f} |")
lines += ['',
    '选定组合只在 movement 初始态和 metro 的 Random 来源20%态这两个数据集×状态层的均值上胜过随机批次；'
    '其余层不支持“一批 ASTS 点普遍更有价值”。许多层直接购买优势为正，却被未购位置的不利重建变化抵消。'
    '原生最终布局在五集更好与这种局部结果可以同时成立：当前 ASTS 中间批次是 tile 拼接包装，最终配额覆盖与早期批次覆盖不同。'
    '不能将包装后的局部回放解释为原 ASTS 在线算法的全部表现。', '',
    '冻结 Full-JAR 的全部21个数据集×状态层均值中，未购位置相对随机的优势都为负；17层直接购买优势为正。'
    '仅 movement 的 Full 来源20%层取得较低的 after NMAE。完整原始对照见 matched_state_dataset_means.csv。'
    '这表明仅追逐买下位置的高误差不够，未购位置的响应是主要检查方向；它尚不能单独证明原因一定是训练掩码失配。', '',
    '## 分数据集观察', '',
    '| 数据集 | 支持的观察与仍未解决的问题 |',
    '|---|---|',
    '| HAR | 原 ASTS、反馈布局都降低冻结 NMAE，Full 规划反而损失 NMAE；ρ 排名不同。随机续训略有收益，混合没有增益；匹配状态的未购响应仍弱于随机。 |',
    '| Metro | 反馈布局显著降低 NMAE但增大ρ；原ASTS优于Full的NMAE。Full互补折扣明显伤害NMAE；两种续训都降低原ASTS误差，混合仅改善ρ。阈值支配与NMAE目标差异必须保留。 |',
    '| Movement | 原ASTS不及Random，原Full略好；ASTS候选加规划、Full互补性均有收益。续训未救回直接ASTS布局。该集支持保留动态规划的局部价值，不能由其他六集否定它。 |',
    '| Occupancy | 原ASTS较好，Full明显较差；JAR反馈布局和额外规划未提高平均NMAE。Full互补可回收部分损失；固定ASTS上混合续训无优势，局部未购响应仍不理想。 |',
    '| Room | Full显著降低ρ却大幅增加NMAE，目标冲突最明显。原ASTS接近Random，反馈布局变化很小；两种续训的NMAE均更差。不能用ρ改善声称整体重建更好。 |',
    '| Seoul | 原ASTS胜Random，JAR反馈布局大幅退化；Full互补能收回部分Full损失，仍未超原ASTS。混合在固定ASTS上略优随机续训，但局部未购响应较差，无法推广为全局胜出。 |',
    '| Tetouan | 原ASTS改善NMAE和ρ；反馈布局与原ASTS加规划都较差。随机续训带来较明显收益，混合比随机续训差，故不能归功于掩码混合。 |', '',
    '这些证据支持把**候选几何、评分目标和未购位置响应**分开研究。Room 的目标冲突直接支持检查评分目标；'
    '原 ASTS 加现有规划多集变差也支持校准评分。固定掩码下的续训效应和局部未购响应与解码器／掩码交互相容，'
    '但混合掩码未稳定胜出，尚不足以把原因锁定为掩码失配。完整多步在线策略优越性、最终测试性能以及相对 SOTA 的优势都仍未确定。', '',
    '## 核验、失败、缓存与复现', '',
    '- tests/collection：265 passed，50.78秒；11个profile全部非空轨迹和匹配状态核验通过。',
    '- 独立训练审计重建10,752个训练掩码，检查21对256步日程、42检查点权重及全部反馈布局残差／贪心选择。',
    '- 所有新profile从空目录开始，均只有attempt-0001、每个驱动步骤一次调用；未复用旧轨迹。--resume仅启用同身份中断保护，未改identity。',
    '- 复用相同原JAR／ASTS、数据、阈值、反馈布局和训练掩码库。进程内模型／数据缓存与同状态重复购买动作去重复用存在，但未记录精确内存命中次数。详细动作去重数量见cache_audit.json。',
    '- 历史共同面板52条Random／Full对照的全部证据数组、购买掩码、NMAE和ρ完全相同；新Seoul记录不冒充旧记录复现。',
    '- 本轮0失败／0终止轨迹；旧Seoul训练重叠的预检失败及此前环境安装日志完整归档。没有删除负结果。',
    '- 运行结束后重算126个原输入的SHA-256，与运行前快照及固定源代码身份一致。',
    '- 所有manifest、checkpoint/sidecar、完整准备数据、训练证据、计划、购买账本、预测、动作回放、原始组误差、stdout/stderr均在原始证据归档。',
    '- publication/restore_verification.json记录发布前独立还原、逐文件SHA-256及11个profile重新核验／重报表；RESTORE.md给出还原和重算命令。', '',
    f"GPU：物理1号 NVIDIA A100-PCIE-40GB（`GPU-29217002-9548-52fc-06a1-7045f669b3a0`），"
    '`CUDA_VISIBLE_DEVICES=1`、`--device cuda:0`；Python3.11.14，Torch2.6.0+cu124，CUDA12.4，NumPy1.26.4。', '',
    f"实验驱动墙钟 **{timing['driver_wall_seconds']:.2f}秒（{timing['driver_wall_seconds']/60:.2f}分钟）**，"
    f"{timing['started_utc']} 至 {timing['finished_utc']}。"
    f"反馈布局{timing['layout_fit']:.2f}秒、训练掩码库{timing['mask_bank']:.2f}秒、42次续训合计{timing['adaptation']:.2f}秒、"
    f"smoke运行{timing['smoke_runs']:.2f}秒、正式运行{timing['pilot_runs']:.2f}秒。"
    '测试、分析、归档还原和上传另记各自命令耗时。', '',
    '## 后续候选的使用范围', '',
    '保留预登记胜出的“原 ASTS＋随机掩码续训 JAR”作为后续独立确认的单一全局候选；'
    '这是三个续训种子的组合级比较，未按开发误差再选一个幸运检查点。'
    '本轮给出了各部件有用和无效的边界，可以据此组织后续研究叙事；不能把这两个开发记录上的选择结果写成最终方法已优于 SOTA。'
    '论文尚未修改，也未启动进一步实验。', '',
    '机器可读入口：[summary.json](summary.json)、[results.json](results.json)、[records.csv](records.csv)。'
    '完整24组合和机制数值：[MEASUREMENTS.md](analysis/MEASUREMENTS.md)。', '',
]
(root / 'REPORT.md').write_text('\n'.join(lines))
print('Rendered REPORT.md and quality_group_dataset_means.csv')
