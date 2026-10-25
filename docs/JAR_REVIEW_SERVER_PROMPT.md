# 可直接交给服务器端助手的提示词

请执行 JAR 审稿补充实验。目标是回答三个问题：同一已购 mask 上 JAR 重建器相对外部方法的水平；历史选点相对相同 tile quota 随机选点的价值；精确相同已购数量/费用状态下下一批购买的 direct/remaining 收益。另重算现有结果的来源聚类统计。不得预设 JAR 必须获胜，不得修改阈值、数据分割、JAR 参数、历史布局或根据开发集挑超参数。

仓库 https://github.com/Geminicodedreamer/Data-Collection ，代码分支 `feat/jar-review-experiments-20261025`。先 fetch 该分支，在新的独立 checkout/worktree 中运行；不要覆盖当前工作区或旧结果，不合并 main。记录 `git rev-parse HEAD`，之后固定代码。阅读 `docs/JAR_REVIEW_EXPERIMENT_PLAN.md`、`REVIEW_DECODER_ADAPTATIONS.md`、`REVIEW_DEEP_ADAPTATIONS.md` 和 `REVIEW_STATISTICS.md`。

输入使用既有 `results/asts-jar-synergy-20261024` 的完整原始证据，结果提交固定为 `241cdbb1eb019e088c23f6a1ba1e3e7dbabeb8fa`。优先找到服务器上已经独立还原并验过 SHA-256 的归档。如果没有，在单独的结果 checkout 获取该提交的 `RESTORE.md`、分卷和校验表，按 RESTORE.md 校验分卷、合并包并还原。不要在代码 checkout 中改旧 JSON 里的绝对路径；新程序在内存中按 checkpoint 哈希定位。

`STUDY` 必须是还原后同时包含以下内容的目录：

- `registration.json`、`analysis/records.csv`；
- `pilot-random_control-s0/manifest.json` 以及 s1/s2；
- 每条轨迹的 `metrics.json`、`attempt-*/evidence.npz`；
- `inputs/models`、`inputs/datasets` 和 `training/adaptation`。

先确认七个数据集和三组续训权重均可用。默认数据根目录是 `$STUDY/inputs/datasets`；如使用旧服务器数据根目录，必须显式传 `--data-root`，并通过原始 full-data hash 检查。不要把只有 CSV 和报告的轻量结果目录当作完整输入。

使用已有可用的 CUDA Python 环境，补装 `requirements-review.txt`；保留匹配服务器 CUDA 的 PyTorch，不擅自替换成 CPU wheel。先记录 Python、pip freeze、nvidia-smi、GPU 名称/显存/驱动。选择空闲 GPU，单进程运行，CPU 线程设4或依服务器情况设2并固定；不要改动别人的 GPU 任务。

下面仅需替换三个路径/设备编号；从新代码 checkout 执行，适合放进 tmux：

```bash
export CUDA_VISIBLE_DEVICES=0
export OMP_NUM_THREADS=4
export MKL_NUM_THREADS=4
export OPENBLAS_NUM_THREADS=4
export NUMEXPR_NUM_THREADS=4
export PYTHONHASHSEED=0
export PYTHONNOUSERSITE=1
export PYTHONUNBUFFERED=1
STUDY=/absolute/path/to/restored-synergy
OUT=/absolute/path/to/new/jar-review-20261025
python -m pip install -r requirements-review.txt
python -m server.run_review_experiments \
  --study-root "$STUDY" --data-root "$STUDY/inputs/datasets" \
  --output "$OUT" --device cuda:0
```

默认顺序：现有统计重算 → 测试 → classical smoke → selection smoke → deep smoke → classical full → selection full → 三个独立 fit seed 的 deep full。所有 smoke gate 通过才继续。任何 gate 失败立即保留日志并停止，不修改模型或自动跳过困难记录。修复若涉及代码必须新提交、新输出目录重新注册。程序中同一配置的重跑可加 `--resume`，代码、运行环境和所有参数必须相同。

默认实验包括 Mean、KNN、加权 KNN、五次后验插补的 MICE-style、SoftImpute；另外 GAIN 和 BRITS 是明确标注的本地适配实现，不能写成作者官方代码。GAIN/BRITS full 是256更新、三个 fit seed；四更新的 deep smoke 只测试功能，禁止放入论文结果。训练曲线、失败或未收敛都要报告。经典 sklearn 方法在 CPU；JAR、SoftImpute SVD 和两种深度方法使用 CUDA。不要声称所有方法都用了 GPU。

预期 classical full 840行；selection full 84个任务、252条轨迹；deep full 每个外部 fit seed 336行，三次共1008行。运行重复不是独立样本。报告先在同一 record 内平均 selection/JAR continuation repeats，再区分 external-fit seed 与真实 source-unit 变异。不要将 nominal n=14 的 p值包装成独立显著性，现有记录只有10个来源单元且方法由该开发面板选出。

结束后逐个核对 `verification.json`、预期数量和失败记录，保留 queue 注册、完整 argv/stdout/stderr、环境、权重、购买账本、mask/预测数组、CSV/JSON、所有失败及 SHA-256。原始输入保持不变。对大证据压缩分卷，每份小于80MiB，写 RESTORE.md 和分卷/总包校验值；另在新目录还原并执行各程序 `--verify-only`、统计重算。不要只上传汇总报告。

请把新结果上传到新分支 `results/jar-review-20261025` 的 `results/jar-review-20261025/`，不合并 main，不修改论文。报告：代码/结果提交号；每个阶段成功/失败数；每数据集同 mask 外部重建比较；同 quota 选点的 NMAE 与 direct/remaining；精确匹配 replay；所有来源聚类与训练重复限制。负面结果照常保留。
