# 逐数据集诊断

固定同一重建器后，完整 JAR 的选点在 room、occupancy、metro、tetouan、seoul 和 HAR 上均比 ASTS 带来更高的平均固定分母 NMAE；两种重建器的比较方向一致。movement 上 JAR 选点优于 ASTS，但仍不及 Random。完整规划没有在全部数据集、全部误差指标上稳定优于单步或冻结顺序。

以下结论基于 [REPORT.md](REPORT.md) 的共同样本面板：除 HAR 为 17/18 个源样本外，其余均覆盖原计划样本。每个源样本先平均三个选择种子，再对源样本等权平均。HAR 被排除的一个源样本及其全部成功/失败记录仍在原始结果和所有可用配对表中；这是成功完成条件下的描述性比较，不将 138 次选择重复视为独立训练，也不将重叠窗口视为独立样本。

## 选点与重建

记 E(S,D) 为选点 S、重建 D 的误差。对角差 E(Full,JAR)−E(ASTS,INLA) 可以沿两条路径分解：

- 选点差 E(Full,JAR)−E(ASTS,JAR)，加上 ASTS 相同 paid mask 下的重建差 E(ASTS,JAR)−E(ASTS,INLA)。
- 选点差 E(Full,INLA)−E(ASTS,INLA)，加上 Full 相同 paid mask 下的重建差 E(Full,JAR)−E(Full,INLA)。

两条路径及其交互项都保存在 [attribution_decomposition.csv](attribution_decomposition.csv)。重建收益随购买位置变化，不能给出唯一的“选点占比/重建占比”。下表负数表示左侧误差较低，单位为固定分母 NMAE。

| 数据集 | Full−ASTS，同 JAR | Full−ASTS，同 INLA | JAR−INLA，同 ASTS mask | JAR−INLA，同 Full mask |
|---|---:|---:|---:|---:|
| room | +0.114980 | +0.532337 | −0.008005 | −0.425362 |
| occupancy | +0.027771 | +0.226579 | −0.017889 | −0.216697 |
| movement | −0.058861 | −0.080342 | +0.007947 | +0.029428 |
| metro | +0.090110 | +0.225206 | −0.010079 | −0.145175 |
| tetouan | +0.069000 | +0.248945 | +0.001426 | −0.178519 |
| seoul | +0.077547 | +0.197405 | +0.005384 | −0.114474 |
| HAR | +0.032270 | +0.066767 | +0.028851 | −0.005647 |

**room_occupancy。** 主要差距出现在选点：四个源样本在两种共同重建器下均由 ASTS 选点胜出。JAR 重建在自身购买位置上将平均误差从 INLA 的 0.621601 降至 0.196238，但仍高于 ASTS/JAR 的 0.081258。换用 INLA 无法消除选点差距。完整规划相对单步/冻结顺序降低平均 NMAE，但其 ρ 反而更高，需结合下面的阈值下限审计理解。

**occupancy_detection。** 同样以选点差距为主：四个源样本的 ASTS 选点在两种重建器下均更好。JAR 重建在三类购买位置上均降低平均 NMAE，其中 Full mask 上从 0.275903 降到 0.059206；仍高于 ASTS/JAR 的 0.031435。Full 与 Myopic 的 NMAE 几乎相同（差 +0.000160），对 Frozen 只有较小的均值收益，源样本胜负各半。

**movement_rss。** JAR 选点相对 ASTS 的改善存在于两种重建器下，分别降低 0.058861/0.080342；但相对 Random 分别增加 0.011757/0.009032，八个源样本均未优于 Random。INLA 在三类 mask 上的平均 NMAE 均较低，Random/INLA 是八个条件中的最低均值（0.205969）。完整规划的平均 NMAE 比 Myopic、Frozen 均略高，虽然原始最大组误差略低；本轮没有平均 NMAE 的规划收益证据。

**metro_traffic。** 四个源样本的 ASTS 选点在两种共同重建器下都更好；Full/JAR 为 0.179963，ASTS/JAR 为 0.089853。JAR 重建降低了 Full mask 上的误差，但并未弥补选点差距。Full 比 Myopic 的平均 NMAE 高 0.028390，四个源样本都更差；比 Frozen 低 0.049717，四个源样本都更好。ρ 的排序与这两项 NMAE 比较均相反，不能混作同一个“规划收益”。

**tetouan_power。** ASTS 选点在两种重建器下均优于 Full，四个源样本方向一致。ASTS mask 上两种重建器的平均 NMAE 很接近（JAR 多 0.001426），Full mask 上 JAR 则优于 INLA（少 0.178519），说明重建器与购买位置有明显交互。Full 比 Myopic 的 NMAE 低 0.007278，却比 Frozen 高 0.018936；四个源样本均由 Frozen 胜出，且 Full 的最大组误差与 ρ 对两个规划对照都更高。

**seoul_bike。** ASTS 选点在两种重建器下均胜出，四个源样本方向一致。Full mask 上 JAR 比 INLA 好，但 ASTS mask 上二者均值接近。Full 相对 Myopic 的平均 NMAE 降低 0.063379，相对 Frozen 降低 0.003739，均在三个源样本上胜出、一个上落后；ρ 对这两个对照也改善。Frozen 对照下的原始最大组误差仍较低，因此不能将所有指标概括为一致提升。Full 相对 ASTS/JAR 虽有更低 ρ，平均 NMAE 和原始最大组误差却更高。

**HAR。** 选点和重建都存在差距。ASTS 相同位置上 JAR 比 INLA 多 0.028851 NMAE，17 个共同源样本全部如此；同 JAR 重建时 Full 选点又比 ASTS 多 0.032270。Full mask 上 JAR 对 INLA 的平均差为 −0.005647，但源样本仅 3 胜、14 负，均值改善来自少数样本，不能称为普遍重建优势。Full 相对 Myopic 降低 0.014925，16/17 个源样本改善；相对 Frozen 增加 0.013977，只有 7/17 个改善。另有一个源样本发生冻结候选容差拒绝，详见失败表。

## 完整规划是否有收益

胜/平/负按每个源样本的三个种子平均 NMAE 比较；不是显著性检验。

| 数据集 | Full−Myopic | 源样本胜/平/负 | Full−Frozen | 源样本胜/平/负 | ρ 的均值方向 |
|---|---:|---|---:|---|---|
| room | −0.020779 | 2/1/1 | −0.033545 | 3/0/1 | 对两者均更高 |
| occupancy | +0.000160 | 2/0/2 | −0.004545 | 2/0/2 | 对两者均更高 |
| movement | +0.001617 | 3/0/5 | +0.006718 | 3/0/5 | 对两者均更高 |
| metro | +0.028390 | 0/0/4 | −0.049717 | 4/0/0 | 低于 Myopic，高于 Frozen |
| tetouan | −0.007278 | 3/0/1 | +0.018936 | 0/0/4 | 对两者均更高 |
| seoul | −0.063379 | 3/0/1 | −0.003739 | 3/0/1 | 对两者均更低 |
| HAR | −0.014925 | 16/0/1 | +0.013977 | 7/0/10 | 低于 Myopic，高于 Frozen |

已成功保存的 136 个 Full/Frozen 选点配对全部首批一致，134 个最终 mask 不同；两例最终 mask 相同均来自 room。冻结顺序的实际购买批次逐项等于其预先生成的批次，真实返回值未改变购买顺序。137 个 Full/Myopic 配对中，95 个首批一致、9 个最终 mask 一致。详见 [selection_sequence_summary.csv](selection_sequence_summary.csv) 和逐任务表。这里显示完整规划确实改变了后续购买位置，收益方向仍需由上表判断。

## 阈值审计与排序反转

[threshold_audit.json](../threshold_audit.json) 审计了 14 份注册协议条目。room 与 metro 参考误差各使用 8 个验证样本，在 loose/medium/strict 三个参考预算等级（20%/40%/60%）复算，共各 24 次；沿用训练集归一化，阈值复算使用的测试样本数为 0。每个数据集的 27 个组×等级中位数加原 `1e-6` 下限，均复现冻结阈值。诊断配置与历史调参配置的摘要不同（`matches_historical_tuning_config=false`），因此这不是逐字节重放历史配置。原始逐试验结果和来源 ID 均已保留，本轮没有调整阈值。

medium 阶段 room 的 `columns_1`、`columns_3`，metro 的 `columns_1` 命中下限。因为 ρ=max_g(loss_g/epsilon_g)，这些组的小误差会被放大。以下是已完成实验的购买分配描述，不用于重新拟合阈值。

| 下限组占全部付费条目的比例 | Random | ASTS | Full | Myopic | Frozen |
|---|---:|---:|---:|---:|---:|
| room（两个组） | 45.53% | 50.00% | 87.54% | 94.75% | 100.00% |
| metro（一个组） | 20.25% | 12.54% | 30.49% | 24.10% | 50.00% |

room 中所有 96 条指标的 ρ 均由下限组主导。Full/JAR 的 ρ 为 54408.46，低于 ASTS/JAR 的 165891.48，但最大组原始误差为 0.453645，高于 ASTS/JAR 的 0.178936，固定分母 NMAE 也更高。Frozen 将全部预算投向这两个组，整体 NMAE 比 Full 更差，而 ρ 更低。

metro 的 Frozen 买完 `columns_1` 的所有条目，因付费值精确回填，该组误差为零。其平均 ρ 降至 3.459479，Full 则为 7046.607649；但 Frozen 的固定分母 NMAE 为 0.229680，高于 Full 的 0.179963。这解释了本轮排序反转的直接算术来源，也显示购买分配与下限组高度相关；未经单独冻结并重新运行的阈值干预，不能进一步断言更换阈值后的性能。

具体分配、原始组误差和 ρ 主导组分别见 [group_paid_allocation_summary.csv](group_paid_allocation_summary.csv)、[source_record_group_losses.csv](source_record_group_losses.csv)、[rho_drivers.csv](rho_drivers.csv)。

## 完整性、失败与缓存

正式运行于 2026-10-23 12:31:50–12:52:44（Asia/Shanghai），通过 tmux 启动 19 个互不重叠分片，每个命令均使用 `--device cuda --resume`，由 `CUDA_VISIBLE_DEVICES=0/1` 指定当时空闲的 A100。INLA 使用现有 CPU/R 环境。源样本与种子的任务定义保持原 manifest 不变；同一源样本的三个选择种子固定到同一 GPU。

`tests/collection` 为 67 passed，CUDA preflight 通过；独立 `smoke_r2` 七个数据集 seed 0 各一个任务，7/7、56/56 指标通过。真实 R-INLA 的本地拟合、进程证据、所有购买成本、交叉 paid mask、付费值回填和指标重算均已检查。正式输出的 [full_verification.json](../full_verification.json) 为 `integrity_passed=true`；`passed=false` 和控制器退出码 1 来自以下科学失败，不能据此写成全成功。

| 样本 | 选择种子 | 失败选点 | 失败阶段 | 已付成本 / 成功对照成本 | 缺失指标数 |
|---|---:|---|---|---:|---:|
| har_08522 | 0 | Frozen | candidate_generation | 51 / 51 | 1 |
| har_08522 | 1 | Full | candidate_generation | 39 / 51 | 2 |
| har_08522 | 1 | Myopic | candidate_generation | 39 / 51 | 1 |
| har_08522 | 1 | Frozen | candidate_generation | 39 / 51 | 1 |

四项均为 `model_mismatch: Paid observations repeatedly reject the frozen candidate tolerance`，不是超时、OOM 或 INLA 故障；未放宽容差或补跑来替换失败。seed 0 的 Frozen 已购满可负担的 51 个单位，仍在后续候选生成检查时被拒绝，按运行器规则保留失败。低成本中止结果未混入成功的等成本比较。失败的 traceback、events、ledger、checkpoint 和中间交付均在原目录及上传的 raw evidence 中。

所有成功选点在各自配对任务内成本完全相同；预算因整数购买单位向下取整，并非每个数据集的绝对成本相同。所有可用 crossover 的 JAR/INLA mask 与付费观测 payload 完全一致。1099 条指标均由保存的预测和原始参考值重新计算，paid values 的回填逐值相等。运行后再次核验 14 个 checkpoint、14 个 sidecar、七个数据集的全部 76 个注册文件以及原生 INLA 程序/依赖，45 项汇总检查全部匹配，见 [postrun_identity.json](../provenance/postrun_identity.json)。

正式 413 条成功 INLA 重建中，313 条执行新重建，100 条命中已有 paid-mask 缓存（92 条 ASTS、8 条 Full）。缓存键包含任务、paid values、mask、ASTS checkpoint、配置及源码身份；每条缓存预测及其哈希均复核，缓存行 `decoding_seconds=null`，读取耗时另记。smoke 与正式缓存独立；没有使用缓存重跑选点、没有删除失败，也不把本诊断的混合缓存耗时作为运行时间基准。

最初的 smoke 因共享 `libpardiso8.so` 对当前账户不可读而产生 7 个失败任务、21 条 INLA 失败行，全部保留。随后仅从官方同版本 INLA 26.08.07 安装包提取可读依赖副本，核验官方 MD5 和依赖 SHA256，在新 `smoke_r2` 目录执行成功。服务器原有 R/INLA 主程序未替换；原不可读依赖无法取哈希，这一限制已记录在 [inla_dependency_repair.json](../provenance/inla_dependency_repair.json)。

代码提交为 `3500035e21c2cef3be51494371f9d6cb95de61ce`，运行源码摘要为 `948123c8f5a2307ad4f71942897eee73afed316b9ec63a30fd45b4ccb924be30`。已有模型、阈值和算法未修改，未重新训练，论文未修改。
