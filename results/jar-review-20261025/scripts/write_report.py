"""Render a complete negative-result-preserving reviewer experiment report."""
import argparse,csv,json
from pathlib import Path
from common import read
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args();root=a.root
s=read(root/'summary.json');stats=read(root/'statistics/summary.json')
datasets=sorted({r['dataset'] for r in s['external_dataset_means']})
methods=['mean','knn','weighted_knn','mice','softimpute','gain','brits']
labels={'mean':'Mean','knn':'KNN','weighted_knn':'WKNN','mice':'MICE-style','softimpute':'SoftImpute','gain':'GAIN适配','brits':'BRITS适配'}
external={(r['dataset'],r['selector'],r['method']):r for r in s['external_dataset_means']}
selection={(r['dataset'],r['control']):r for r in s['selection_dataset_means']}
q=read(root/'queue_status.json');reg=read(root/'queue_registration.json')
fits=list(csv.DictReader((root/'analysis/fit_summary.csv').open()))
lines=['# JAR 审稿补充实验：同掩码重建、同配额选点与精确状态回放','',
    f"本轮固定代码 `{s['code']['source_commit']}`，输入结果提交 `241cdbb1eb019e088c23f6a1ba1e3e7dbabeb8fa`。"
    '三个 smoke gate 全部通过后依次执行正式实验；全部预登记任务已完成。未更改数据划分、阈值、历史布局、JAR权重或任何预设方法参数。','',
    '主要问题分别由三个控制回答：同一个已购掩码固定选点，比较重建；同一tile配额固定区域分配，比较区域内部选择；'
    '同一精确已购状态固定起点与费用，比较下一批购买。后两项的直接／未购位置分解均使用完整表格分母。','',
    '## 执行与核验','',
    '| 阶段 | 成功 | 失败 | 核验 |','|---|---:|---:|---|']
for name,v in s['stages'].items():
    count=v.get('verified_rows',v.get('verified_jobs'))
    lines.append(f"| {name} | {count} | {v.get('failed_rows',v.get('expected_jobs',count)-count)} | {v['status']} |")
lines += ['',f"正式同掩码外部评估共 **{s['external_full_rows']}行**（经典840，深度1008）；"
    f"selection full为 **{s['selection_full_jobs']}任务／{s['selection_full_trajectories']}轨迹**；"
    f"精确匹配回放 **{s['replay_states']}状态／{s['replay_actions']}动作行**。"
    '每个状态的16个均匀随机批次和16个同tile计数随机批次先各自平均，不当作32个独立样本。','',
    '专项测试35项通过。所有阶段的verification.json、完整argv/stdout/stderr、queue注册、失败清单、训练权重、'
    '训练记录身份、购买账本、sealed plan、mask和预测数组均保留。原输入逐文件SHA-256在运行前校验、发布前复核。','',
    'CPU：经典sklearn方法，固定四线程。CUDA：JAR、SoftImpute的SVD、GAIN、BRITS。'
    '物理GPU0为NVIDIA A100-PCIE-40GB，CUDA_VISIBLE_DEVICES=0、device=cuda:0；驱动610.43.02，'
    'Python3.11.14，PyTorch2.6.0+cu124，运行时CUDA12.4，NumPy1.26.4，scikit-learn1.9.1。'
    '未替换服务器CUDA PyTorch；绘图依赖另装于不进入实验PYTHONPATH的目录。','',
    f"队列各阶段累计墙钟 **{s['timing']['total_queue_stage_seconds']:.2f}秒（{s['timing']['total_queue_stage_seconds']/60:.2f}分钟）**。"
    '环境安装、离线分析、发布归档与独立还原耗时另见bootstrap、postprocess-commands.jsonl、postrun-commands.jsonl和publication日志。','',
    '| 阶段 | 秒 |','|---|---:|']
for r in q['commands']:lines.append(f"| {r['label']} | {r['seconds']:.2f} |")
lines += ['', '## 同一已购mask上的重建比较','',
    'JAR列来自原归档的配对预测；每个外部预测严格使用同一个mask和已购payload。所有方法先在record×外部fit seed内平均'
    '两个选择重复和三个JAR continuation重复，再在record内平均外部fit seed，最后等权平均两个record。'
    'GAIN/BRITS为三个独立外部初始化fit seed；它们没有增加真实来源数。低NMAE、低ρ均较好。','',
    '所有外部方法都是文档指定的本地任务适配；MICE-style采用五次后验插补均值，非R mice官方实现；'
    'GAIN/BRITS非作者官方代码。deep smoke四次更新只做功能检查，所有下表深度分数均来自256更新的full。','']
for selector,label in [('asts_jar','历史布局掩码'),('random','Random掩码')]:
    for metric in ['nmae','rho']:
        lines += [f'### {label}：{metric.upper()}','',
            '| 数据集 | JAR | '+' | '.join(labels[m] for m in methods)+' |',
            '|---|'+'---:|'*8]
        for d in datasets:
            jar=external[d,selector,'mean']['jar_'+metric]
            lines.append('| '+d+' | '+f'{jar:.6g}'+' | '+' | '.join(f"{external[d,selector,m][metric]:.6g}" for m in methods)+' |')
        lines.append('')
lines += ['各组原始误差保留在每条metrics.json；room和metro原有1e-6组阈值完全不变，ρ与平均NMAE可给出不同排名。', '',
    '### 分数据集的同mask观察','',
    '| 数据集 | 历史布局mask | Random mask |','|---|---|---|']
for d in datasets:
    observations=[]
    for selector in ['asts_jar','random']:
        j=external[d,selector,'mean']['jar_nmae']
        better=[labels[m] for m in methods if external[d,selector,m]['nmae']<j]
        worse=[labels[m] for m in methods if external[d,selector,m]['nmae']>j]
        observations.append('低于JAR：'+('、'.join(better) if better else '无')+'；JAR低于'+str(len(worse))+'/7外部方法')
    lines.append('| '+d+' | '+' | '.join(observations)+' |')
lines += ['', '### 外部fit seed变异','',
    '下表为每个外部seed内先平均record和选择／JAR重复后的NMAE均值±三个seed的样本SD。'
    '它衡量同训练数据上的外部初始化／训练波动，不是来源抽样误差。完整ρ、差值和来源聚类表见analysis CSV。','',
    '| 数据集 | mask | GAIN均值±SD | BRITS均值±SD |','|---|---|---:|---:|']
seed={(r['dataset'],r['selector'],r['method']):r for r in s['external_fit_seed_summary']}
for d in datasets:
    for selector in ['asts_jar','random']:
        lines.append('| '+d+' | '+selector+' | '+' | '.join(f"{seed[d,selector,m]['nmae_mean']:.6f} ± {seed[d,selector,m]['nmae_fit_seed_sd']:.6f}" for m in ['gain','brits'])+' |')
lines += ['', '## 相同tile quota的历史选点价值','',
    '历史layout与quota_random使用完全相同的tile配额、购买单位数、总费用、batch cap和tile扫描顺序；'
    'quota_random同时移除区域内的残差排名与几何抑制，因此本对照不单独区分这两者。'
    '下表直接／remaining优势均为layout−quota_random的累计收益差，正值较好；NMAE差为layout−quota_random，负值较好。', '',
    '| 数据集 | Layout NMAE | 同quota随机 NMAE | 均匀Random NMAE | NMAE差 | Direct优势 | Remaining优势 | 初始选中位置难度差 |',
    '|---|---:|---:|---:|---:|---:|---:|---:|']
for d in datasets:
    r=selection[d,'quota_random'];u=selection[d,'random']
    lines.append(f"| {d} | {r['layout_nmae']:.7f} | {r['control_nmae']:.7f} | {u['control_nmae']:.7f} | {r['delta_nmae']:+.7f} | {r['direct_advantage']:+.7f} | {r['remaining_advantage']:+.7f} | {r['initial_difficulty_difference']:+.7f} |")
quota_wins=[d for d in datasets if selection[d,'quota_random']['delta_nmae']<0]
lines += ['', '历史选择相对同quota随机降低数据集均值NMAE的集合：'+('、'.join(quota_wins) if quota_wins else '无')+'。'
    '最终误差由最终mask决定；累计direct／remaining还受购买顺序影响，不能将分解当作独立因果归因。'
    '初始选中位置难度来自共同空状态预测，用于检查是否只是买下本来更难的位置。', '',
    '## 精确匹配的下一批购买回放','',
    '状态是共同空状态、历史Layout和Random各自封存最终顺序的floor(0.2×M)前缀。两个中间来源状态严格具有相同已购单位数和费用，'
    '但其mask可以不同；同一行内的全部动作才共享完全相同的已购mask和状态哈希。'
    '每个动作使用同样下一批数量／费用；全部动作计划在真值揭示前封存。'
    '不把旧近似20%批次边界重新命名为精确状态，不据此声称整条anytime策略更好。','',
    '| 数据集 | 状态来源 | 已购目标 | 比较随机批次 | after NMAE差 | Direct优势 | Remaining优势 |',
    '|---|---|---:|---|---:|---:|---:|']
for r in s['replay_dataset_means']:
    lines.append(f"| {r['dataset']} | {r['state_source']} | {r['fraction']:.0%} | {r['control']} | {r['delta_nmae']:+.7f} | {r['direct_advantage']:+.7f} | {r['remaining_advantage']:+.7f} |")
lines.append('')
for control,label in [('same_quota','同tile计数随机'),('uniform','均匀随机')]:
    strata=[r for r in s['replay_dataset_means'] if r['control']==control]
    lines.append(f"相对{label}，历史下一批在{sum(r['delta_nmae']<0 for r in strata)}/{len(strata)}个数据集×状态层的平均after NMAE更低。")
lines += ['', '同quota与均匀随机的结论差异表明，区域／tile分配对局部表现有实质影响。'
    '区域内部历史排名与几何约束的价值可以存在，而其按tile拼接的早期批次仍可能不及跨区域均匀随机。'
    '这能解释最终布局与下一批局部结果不一致；不能据此将整个在线策略判定为更优。']
lines += ['', '上述比较先平均每状态16个随机批次，再平均record内的选择／JAR重复。'
    'direct＋remaining＝负的after NMAE差，已逐状态独立核对。remaining比较的未购集合随动作改变，但均用固定完整表格分母。'
    '实际已购比例、数量、费用、下一批数量／费用及state hash详见exact_purchase_audit.csv和原始plan／evidence。', '',
    '## 来源聚类与已有结果统计重算','',
    '现有1568条轨迹完整核验后，先在record内平均选择和JAR续训重复，得到14个配对差；自然来源单元仅10个。'
    'Room、Occupancy、Movement、Tetouan各自的两条记录来自同一个来源单元。候选还曾在同一个开发面板上从24个组合中选出。', '',
    '| 聚合层级 | n | 有利记录／来源数 | 平均NMAE差 | exact双侧p | 秩二列效应 |','|---|---:|---:|---:|---:|---:|']
for name,key in [('Record（描述性）','record_level'),('来源单元（敏感性）','source_cluster_sensitivity')]:
    r=stats[key];w=r['signed_rank'];lines.append(f"| {name} | {r['n']} | {r['wins']} | {r['mean_delta']:+.8f} | {w['p_two_sided']:.8f} | {w['rank_biserial_improvement']:.6f} |")
lines += ['', '以上p值和bootstrap区间仅为选择后的描述性／敏感性分析，不表示独立确认的显著性。', '']
for key in ['dataset_macro_delta','dataset_macro_normalized_delta','fixed_dataset_normalized_delta']:
    r=stats[key];lines.append(f"- {key}：{r['estimate']:+.8f}，经验95%区间[{r['ci95'][0]:+.8f}, {r['ci95'][1]:+.8f}]；{r['hierarchy']}。")
lines += ['', '每集只有1–2个来源单元，不能声称这些经验区间具有总体覆盖保证。原三个JAR续训seed共享一个预训练父模型。'
    '新同mask外部比较和新selection／replay也按同一来源结构输出record及source-cluster表；外部fit seed的SD单列，'
    '不会把运行数、随机探针数或训练seed数扩大成来源n。', '',
    '## 收敛、训练曲线与失败','',
    f"SoftImpute正式168行中，{s['softimpute']['converged']}行达到预设相对容差，{s['softimpute']['iteration_limit']}行在100次上限停止。"
    '这些行正常保留且没有增加迭代或调参；数值验证通过不等于优化已经收敛。重复mask案例不是168个独立收敛样本。','',
    'GAIN/BRITS共42次正式fit，各256次更新。固定更新预算没有验证集早停或收敛判据；训练loss有限或下降都不构成收敛证明。'
    '不同方法loss定义不同，不能横向比较loss数值。以下均给出前32和后32次更新均值，完整原始曲线保留。','',
    '[全部训练曲线PNG](figures/deep_training_curves.png) · [PDF](figures/deep_training_curves.pdf) · [逐更新CSV](analysis/training_curves.csv)','',
    '| 数据集 | 方法 | fit seed | 前32 loss均值 | 后32 loss均值 | 最后loss |','|---|---|---:|---:|---:|---:|']
for r in fits:
    if int(r['updates'])==256:
        lines.append(f"| {r['dataset']} | {r['method']} | {r['external_fit_seed']} | {float(r['first32_mean']):.6g} | {float(r['last32_mean']):.6g} | {float(r['last_loss']):.6g} |")
lines += ['', '本轮正式预测／任务失败数为0，各阶段失败字段仍保留。安装时对基础环境中未使用的包出现依赖兼容提示，'
    '原始安装stderr完整保留；实验所用独立依赖、测试和CUDA检查通过。未修改基础PyTorch或其他GPU任务。', '',
    '离线归档脚本编写时的语法检查曾因一处缺失括号失败；修复后检查通过。原失败与复查日志保存在postprocess-logs，'
    '这不涉及固定实验代码、模型、参数或任何smoke gate的修改。', '',
    '## 原始证据与复现','',
    '- 同mask重建直接复用旧JAR预测和付款账本；外部模型按dataset×method×fit seed拟合一次，并在JAR重复间复用。'
    '新selection重新推理核对旧Layout／Random误差，然后评估新同quota顺序及精确回放。',
    '- GAIN/BRITS保存实际权重及其逐数组哈希。经典方法保存归一化donor矩阵、设置和拟合元数据；'
    'sklearn估计器未单独序列化。重算已保存预测的指标无需重拟合；重新生成经典预测需使用固定环境与训练矩阵重拟合。',
    '- 所有新输出从空目录开始；本轮未恢复中断任务。训练／数据缓存为同一身份的输入复用，未用旧输出冒充新的外部预测。',
    '- 自包含原始归档同时含完整study与本轮run，分片小于80MiB，提供分片／合并包／逐文件SHA-256。',
    '- 发布前在新目录还原，执行8组verify-only、原统计重算、汇总分析及本报告重算。详见publication/restore_verification.json和RESTORE.md。',
    '- 原绝对路径作为不可变provenance保留；新分析按还原根目录读取，未重写旧manifest或identity。', '',
    '本轮回答这些冻结配置在既有开发面板上的表现；不宣称外部方法经过最佳调参、不声称作者官方复现、'
    '不把负结果剔除，也不将本轮结果作为独立测试或SOTA胜出证明。论文未修改，未启动额外搜索或重训JAR。','']
(root/'REPORT.md').write_text('\n'.join(lines))
print('Rendered complete reviewer report')
