"""Create paper tables and documentation from the transferred six-method data."""
from pathlib import Path
import collections,hashlib,json,math,statistics as st,sys

ROOT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
METHODS=['joint_acquisition','pga_dps','physense','dspo','sgp_aipp','dr_cell']
LABELS=dict(zip(METHODS,['JAR（本文）','PGA-DPS','PhySense','DSPO','SGP-AIPP','DR-Cell']))
LATEX_LABELS=dict(zip(METHODS,['JAR (Ours)','PGA-DPS','PhySense','DSPO','SGP-AIPP','DR-Cell']))
DATASETS=['room_occupancy','occupancy_detection','movement_rss','metro_traffic','tetouan_power','seoul_bike','har']
NAMES=dict(zip(DATASETS,['Room Occupancy','Occupancy Detection','Movement RSS','Metro Traffic','Tetouan Power','Seoul Bike','HAR']))
COUNTS=dict(zip(DATASETS,[4,4,8,4,4,4,18]))
rows=json.loads((ROOT/'results/records.json').read_text(encoding='utf-8'))
assert len(rows)==1104 and {r['method'] for r in rows}==set(METHODS)
assert all(r['paper_role']==('proposed' if r['method']=='joint_acquisition' else 'baseline') for r in rows)
for r in rows:
    assert r['master_seed']==0 and r['stop_status']=='budget_exhausted' and not r['oom'] and r['failure_phase'] is None
    assert math.isfinite(r['fixed_nmae'])
paper=ROOT/'paper';tables=paper/'tables';tables.mkdir(parents=True,exist_ok=True)
summary={};query_groups=collections.defaultdict(list)
report=['# JAR 实验结果：按预算整理',
    'JAR 为本文提出的方法；PGA-DPS、PhySense、DSPO、SGP-AIPP、DR-Cell 为五个对照方法。共 1104 条成功评估，四档预算各 276 条；每方法每预算 46 个测试样本，seed=0。',
    '主指标为全体目标条目的平均 NMAE（越低越好）；粗体为该数据集的最低误差。跨数据集总均值对七个数据集等权。']
for budget in [.2,.3,.4,.5]:
    tag=f'b{round(budget*100)}';a=[r for r in rows if r['budget_fraction']==budget];cells={}
    assert len(a)==276
    for ds in DATASETS:
        cells[ds]={}
        for m in METHODS:
            cases=[r for r in a if r['dataset']==ds and r['method']==m]
            assert len(cases)==COUNTS[ds]
            cells[ds][m]=dict(n=len(cases),nmae=st.mean(r['fixed_nmae'] for r in cases),
                sample_std=st.stdev(r['fixed_nmae'] for r in cases),quality_passes=sum(r['true_quality_pass'] for r in cases))
        best=min(METHODS,key=lambda m:cells[ds][m]['nmae'])
        for m in METHODS:cells[ds][m]['best']=m==best
    overall={m:dict(macro_nmae=st.mean(cells[d][m]['nmae'] for d in DATASETS),
        quality_passes=sum(r['true_quality_pass'] for r in a if r['method']==m),
        wins=sum(cells[d][m]['best'] for d in DATASETS),
        mean_eval_seconds=st.mean(r['end_to_end_seconds'] for r in a if r['method']==m)) for m in METHODS}
    ranking=sorted(METHODS,key=lambda m:overall[m]['macro_nmae'])
    summary[tag]=dict(cells=cells,overall=overall,ranking=ranking)
    lines=['| 数据集 | '+' | '.join(LABELS[m] for m in METHODS)+' |','|---|'+'---:|'*6]
    latex=[r'\begin{table*}[t]',r'\centering',f'\\caption{{Mean NMAE at a {round(budget*100)}\\% acquisition budget. Lower is better.}}',
        f'\\label{{tab:budget-{round(budget*100)}}}',r'\begin{tabular}{lrrrrrr}',r'\hline',
        'Dataset & '+' & '.join(LATEX_LABELS[m] for m in METHODS)+r' \\',r'\hline']
    for ds in DATASETS:
        markdown=[];tex=[]
        for m in METHODS:
            c=cells[ds][m];v=f"{c['nmae']:.4f}"
            markdown.append('**'+v+'**' if c['best'] else v)
            tex.append(r'\textbf{'+v+'}' if c['best'] else v)
        lines.append('| '+NAMES[ds]+' | '+' | '.join(markdown)+' |')
        latex.append(NAMES[ds]+' & '+' & '.join(tex)+r' \\')
    best=ranking[0];markdown=[];tex=[]
    for m in METHODS:
        v=f"{overall[m]['macro_nmae']:.4f}"
        markdown.append('**'+v+'**' if m==best else v);tex.append(r'\textbf{'+v+'}' if m==best else v)
    lines.append('| **七数据集等权均值** | '+' | '.join(markdown)+' |')
    latex += [r'\hline','Macro mean & '+' & '.join(tex)+r' \\',r'\hline',r'\end{tabular}',r'\end{table*}']
    table='\n'.join(lines)
    report.extend([f'## {round(budget*100)}% 预算',table,'总体排名：'+' → '.join(LABELS[m] for m in ranking)+'。'])
    (tables/f'{tag}.md').write_text(f'# {round(budget*100)}% 预算\n\n'+table+'\n',encoding='utf-8')
    (tables/f'{tag}.tex').write_text('\n'.join(latex)+'\n',encoding='utf-8')
    for r in a:
        for q in r.get('queries',[]):
            if q.get('status')=='evaluated' and q.get('error') is not None:
                key=(budget,r['dataset'],r['method'],json.dumps(q['query'],sort_keys=True))
                query_groups[key].append(q['error'])

quality=['| 预算 | '+' | '.join(LABELS[m] for m in METHODS)+' |','|---|'+'---:|'*6]
macro=['| 预算 | '+' | '.join(LABELS[m] for m in METHODS)+' |','|---|'+'---:|'*6]
for tag,info in summary.items():
    quality.append('| '+tag[1:]+'% | '+' | '.join(f"{info['overall'][m]['quality_passes']}/46" for m in METHODS)+' |')
    macro.append('| '+tag[1:]+'% | '+' | '.join(f"{info['overall'][m]['macro_nmae']:.4f}" for m in METHODS)+' |')
report.extend(['## 全部分组质量约束达标数','\n'.join(quality),
    '运行成功表示结果产物完整；质量达标要求同时满足所有冻结分组阈值。两者应分别报告。'])
(paper/'RESULTS_BY_BUDGET.md').write_text('\n\n'.join(report)+'\n',encoding='utf-8')
(paper/'OVERALL_RESULTS.md').write_text('# 七数据集等权平均 NMAE\n\n'+'\n'.join(macro)+'\n',encoding='utf-8')
(ROOT/'results/summary_for_paper.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
queries=[dict(budget_fraction=k[0],dataset=k[1],method=k[2],query=json.loads(k[3]),
    evaluated_samples=len(v),mean_absolute_error=st.mean(v),sample_std_error=st.stdev(v) if len(v)>1 else None)
    for k,v in sorted(query_groups.items())]
(ROOT/'results/query_summary.json').write_text(json.dumps(queries,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

training=json.loads((ROOT/'training/model_provenance.json').read_text(encoding='utf-8'))
training_index=[]
for item in training:
    for file in item['metadata_files']:
        obj=json.loads((ROOT/file).read_text(encoding='utf-8'))
        if 'training_seconds' in obj:
            training_index.append(dict(checkpoint_sha256=item['checkpoint_sha256'],uses=item['uses'],metadata=file,
                training_seconds=obj['training_seconds'],training_config=obj.get('training_config',obj.get('config')),
                epochs=obj.get('epochs'),training_fields=obj.get('training_fields'),
                torch_device=obj.get('torch_device'),completion_device=obj.get('completion_device')))
(ROOT/'training/training_index.json').write_text(json.dumps(training_index,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
settings='''# 论文实验部分写作材料

## 方法与比较范围

本文提出的方法为 JAR（Joint Acquisition and Reconstruction）。五个对照为 PGA-DPS、PhySense、DSPO、SGP-AIPP、DR-Cell。JAR 学习重建与采集决策，并在统一付费观测接口和质量分组约束下进行固定预算评估。算法与训练配置以逐条 execution_spec.json 和所引用的训练元数据为准。

DR-Cell 为独立复现及分组单元固定预算适配版本；论文应保留这一实现说明。每个数据集训练一套 DR-Cell 模型，训练 200 轮，完成训练后冻结权重用于四档预算，训练回合以训练集 MAE 目标或有效单元全采集结束，不以第一档评估预算限制训练。

## 数据集与划分

七个数据集为 Room Occupancy、Occupancy Detection、Movement RSS、Metro Traffic、Tetouan Power、Seoul Bike、HAR。每方法每预算的测试样本数依次为 4、4、8、4、4、4、18，共 46。样本清单在 settings/test_panel.json；数据来源、官方划分、样本索引、归一化与字段说明在 datasets/。本包不含原始数值数据集。

Movement RSS 的一个采购单元同时返回四个 RSS 通道，HAR 同时返回六个通道；其他数据的单位定义以各数据集 metadata.json 和实际 unit_map_hash 为准。比较基于相同目标条目、采购单元、分组、归一化、预算成本及冻结阈值，导出时已逐项核验。

## 实验协议

预算为完整采购成本的 20%、30%、40%、50%。每档六方法共 276 条评估，四档合计 1104 条。实际花费受离散采购单元约束，可略低于上限。所有对照均使用原生完整付费单元，不能将一个组内的多个通道算作多次独立采购。

训练仅使用登记的训练样本；冻结阈值和模型选择来自原训练/验证协议。最终测试结果不参与参数选择。40% 中除 DR-Cell 外的五方法复用历史成功产物；其数据与评估契约已核验一致。历史产物与本轮产物的代码/环境/检查点可能不同，不能笼统声称四档使用同一权重；逐项来源见 training/model_provenance.json、execution_spec.json 及原始 source_commit/code_hash。

50% HAR 的 JAR 修复了预算耗尽后仍进行未来候选拒绝检查的结束边界，重跑 18 条全部成功。全部采购记录和原先成功的 17 条预测/误差保持一致，证据在 audit/JAR_HAR50/。

## 指标与统计

主指标 fixed_nmae 为所有目标条目的 abs(prediction-reference)/task.scales 均值，包括已付费观测写回；remaining_nmae 仅计算未采购条目。分组 rho 为各 group_loss/epsilon 的最大值；true_quality_pass 要求 rho 不大于 1 加数值容差。指标实现留存在 reference_evaluator/，冻结契约见 settings/evaluation_contracts.json。

论文总均值应先对每个数据集内的样本求平均，再对七个数据集等权。HAR 有 18 个测试样本，不能直接将所有 46 个样本合并平均后称为数据集等权结果。AVG、SUM、COUNT 查询的绝对误差见 results/query_summary.json；单位不同的数据集不能直接合并原始查询误差。

当前仅 seed=0；样本标准差不是多随机种子标准差，不能据此声称算法差异统计显著。单条评估耗时保留在结果中，但不同方法及历史预算的硬件与执行环境存在差异；训练成本、排队和进程启动开销也不能与评估 end_to_end_seconds 混为一谈。

## 表格与可视化数据

RESULTS_BY_BUDGET.md 为完整结果表，OVERALL_RESULTS.md 为总体均值，tables/b20.tex 至 b50.tex 可作为论文 LaTeX 表格片段。results/summary_for_paper.json 提供均值、样本标准差、排名、达标数和耗时；每条 delivery.npz 是小型最终预测，包含目标预测、目标索引、来源标记等，可用于后续重建展示。未付费真值没有作为决策输入。
'''
(paper/'PAPER_EXPERIMENTS.md').write_text(settings,encoding='utf-8')
readme='''# JAR 论文实验结果包

JAR 为本文提出的方法，另含五个对照方法。四档预算、七个数据集、六方法共 1104 条成功结果，所有主表均以 JAR（本文）列示。

建议从以下文件开始：

- paper/RESULTS_BY_BUDGET.md：四档预算的完整结果与质量达标表。
- paper/PAPER_EXPERIMENTS.md：数据集、实验协议、指标、统计口径与复现说明。
- paper/tables/：分预算 Markdown 表和 LaTeX 表格片段。
- results/records.json：完整逐条指标；summary_for_paper.json 为主表数据；query_summary.json 为查询误差。
- runs/：1104 条最终运行产物，包括预测、成本账本、事件、指标和实际执行设置。
- training/：训练历史、超参数、数据清单和检查点哈希等元数据，不含权重。
- datasets/、settings/、reference_evaluator/：数据说明、统一评估契约及指标实现。
- audit/：完成与 JAR 修复证据。

执行 `python verify_package.py` 可核验从服务器迁移的文件哈希与结果数；`python tools/verify_all.py` 可一并核验本机论文材料。`python tools/rebuild_paper_assets.py` 可重建结果表和实验说明。EXPORT_MANIFEST.json 记录来源和精简元数据转换；LOCAL_VERIFICATION.json 记录本机验收。SOURCE_AND_SCOPE.md 解释导出范围和来源标识。

不含模型参数、训练断点、原始数值数据集或逐轮快照。服务器原结果保留未改写。本包为论文分析与写作材料，不是无需原始数据和模型即可重跑训练的完整执行环境。
'''
(ROOT/'README.md').write_text(readme,encoding='utf-8')
print(json.dumps(dict(results=1104,queries=len(queries),training_entries=len(training_index),budgets=4,proposed='JAR',paper_directory=str(paper)),ensure_ascii=False))
