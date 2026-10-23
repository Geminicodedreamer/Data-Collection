"""Summarize the stopped smoke run without modifying any experiment output."""
import datetime
import json
import os
from pathlib import Path

root = Path(os.environ['JAR_V3_ROOT'])
read = lambda p: json.loads((root / p).read_text())
manifest = read('smoke.json')
verification = read('smoke/verification.json')
task = read('smoke/results.json')['results'][0]
rows = {row['selector']: row for row in task['rows']}
failure = read('smoke/matched_state_probes/results.json')['results'][0]
assert verification['verified_trajectories'] == 9 and verification['matched_state_probes']['failed_states'] == 1
assert failure['states'] == [] and task['probe_status'] == 'failed'
assert not (root / 'pilot').exists() and not (root / 'pilot.json').exists()
labels = ['install-dependencies', 'smoke-build', 'smoke-preflight', 'smoke-run', 'smoke-report']
commands = [read('provenance/' + label + '.command.json') for label in labels]
elapsed = {c['label']: c['elapsed_seconds'] for c in commands}
timing = dict(command_seconds=elapsed, total_active_command_seconds=sum(elapsed.values()),
    first_install_started_at=commands[0]['started_at'], smoke_report_finished_at=commands[-1]['finished_at'],
    install_to_smoke_report_wall_seconds=(datetime.datetime.fromisoformat(commands[-1]['finished_at']) -
        datetime.datetime.fromisoformat(commands[0]['started_at'])).total_seconds(),
    smoke_start_local='2026-10-24 07:15:31.721995 Asia/Shanghai',
    smoke_end_local='2026-10-24 07:15:35.712136 Asia/Shanghai',
    trajectory_execution_seconds={arm: row['execution_seconds'] for arm, row in rows.items()},
    gpu='NVIDIA A100-PCIE-40GB', physical_gpu_index=1,
    gpu_uuid='GPU-29217002-9548-52fc-06a1-7045f669b3a0', CUDA_VISIBLE_DEVICES='1', device='cuda:0',
    note='Wall time of the smoke process includes loading, nine trajectories, the failed probe invocation and verification. CPU scheduling and prior linear algebra are included; this is not GPU kernel time.')
(root / 'timing.json').write_text(json.dumps(timing, indent=2) + '\n')
status = dict(status='stopped_after_smoke_gate_failure',
    code_commit=read('provenance/environment.json')['source']['source_commit'],
    source_code_hash=read('provenance/environment.json')['source']['code_hash'],
    smoke=dict(trajectory_tasks_completed=1, trajectory_tasks_failed=0,
        trajectories_expected=9, trajectories_completed=9, trajectories_failed=0,
        verified_prefixes=45, probe_tasks_failed=1, probe_states_completed=0, probe_actions_completed=0,
        verification=verification, preflight='passed', experiment_exitcode=1, report_exitcode=1),
    pilot=dict(expected_paired_tasks=28, expected_trajectories=504, attempted_tasks=0,
        completed_trajectories=0, failed_trajectories=0, not_run_trajectories=504,
        manifest_built=False, reason='User stop condition: smoke verification did not pass.'),
    scientific_failure=failure['error'], source_modified=False, experimental_retries=0,
    cache_reuse=dict(previous_experiment_results=False, old_prediction_files=False,
        resume_flag=True, all_trajectory_attempts='attempt-0001',
        frozen_model_weights=True, in_process_model_cache=True,
        model_inference_cache_key='task.hash, state.hash',
        cache_hit_counts='not instrumented; no hit-rate claim',
        probe_problem='The CLI and canonical import have separate source caches.'),
    path_mapping='Original paths available; no --path-map or --data-root override needed.',
    unrun_datasets=['room_occupancy','occupancy_detection','metro_traffic','tetouan_power','seoul_bike','har'])
(root / 'run_status.json').write_text(json.dumps(status, indent=2) + '\n')
failures = dict(experimental_failures=[failure],
    failure_count_semantics='One probe task failed before states/actions were created. failed_states=1 is the verifier sentinel for an empty failed task, not one enumerated state.',
    termination='Pilot never built or started after the failed smoke gate.',
    operational_notes=[
        'smoke-run and smoke-report returned 1 for the same preserved probe failure; they are not two independent scientific failures.',
        'The first read-only audit helper invocations failed because their script directory did not expose the repository package. The helper import path was corrected; both attempts and logs are retained. No experimental code or output was changed or retried.',
        'The generated matched-state report has no action-level issue rows because failure occurred before state construction. The authoritative task exception and traceback are retained in smoke/matched_state_probes/results.json.'])
(root / 'FAILURES.json').write_text(json.dumps(failures, indent=2) + '\n')
comparisons = [
    ('改单步', 'jar_myopic', 'jar_full'),
    ('两步改 global/epsilon 目标', 'jar_global', 'jar_full'),
    ('一步改全表 NMAE 目标', 'jar_global_myopic', 'jar_myopic'),
    ('去掉 effect 筛选，改方差筛选', 'jar_no_impact', 'jar_full'),
    ('同一步 rho 目标改预测世界误差', 'world_error_rho', 'jar_myopic'),
    ('同一步 NMAE 目标改预测世界误差', 'world_error_global', 'jar_global_myopic'),
]
lines = [
    '本轮在 smoke 核验失败后停止。以下仅解释 Movement 的一个验证记录、seed 0、40% 预算；七数据集 pilot 未运行。', '',
    '九条轨迹的费用均为 22，初始状态、冻结模型与数据身份一致。NMAE 和 rho 均为越低越好。', '',
    '| 数据集 | 本轮证据 | Full/Random 比较及可回答范围 |',
    '|---|---|---|',
    '| Room | 未运行 | 无本轮指标，问题 1–4 均无法判断 |',
    '| Occupancy | 未运行 | 无本轮指标，问题 1–4 均无法判断 |',
    '| Movement | 仅 smoke：movement_rss_106，val，seed 0，40% | Random NMAE 0.255779 优于 Full 0.257179；Full rho 2.11992 优于 Random 2.38407 |',
    '| Metro | 未运行 | 无本轮指标，问题 1–4 均无法判断 |',
    '| Tetouan | 未运行 | 无本轮指标，问题 1–4 均无法判断 |',
    '| Seoul | 未运行 | 无本轮指标，问题 1–4 均无法判断 |',
    '| HAR | 未运行 | 无本轮指标，问题 1–4 均无法判断 |', '',
    'Movement 的完整轨迹干预差值如下。差值是干预策略减基线策略；负数表示对应误差更低。每行只比较文档注册的对应环节。', '',
    '| 干预 | 干预策略 / 基线策略 | ΔNMAE | Δrho | Δ最大原始组误差 |',
    '|---|---|---:|---:|---:|',
]
for label, arm, baseline in comparisons:
    values = [rows[arm][key] - rows[baseline][key] for key in ('fixed_nmae','rho','max_group_loss')]
    lines.append('| ' + ' | '.join([label, arm + ' / ' + baseline] + [f'{v:+.8f}' for v in values]) + ' |')
lines += ['',
    '在这一个记录上，改全局目标和改方差筛选后的 NMAE 更低；改单步的 NMAE 略高、rho 更低。预测世界评分在 rho 目标下进一步降低 rho，但 NMAE 和最大原始组误差更高；在全表 NMAE 目标下，NMAE 仅降低约 0.000483，rho 也降低。不能概括为替换评分后所有指标一致改善。', '',
    '完全相同状态的选点比较没有可用数据：回放在构造状态、保存方案和揭示真值前失败，完成状态数和完成动作数均为 0。四个随机批次也未产生结果，不能用完整轨迹冒充匹配状态实验。', '',
    '完整轨迹提供了可核验的误差分解：Full 累计直接消除 0.194877，未购位置改善 0.245973；Random 分别为 0.202336、0.239914。Full 的直接消除少 0.007459，而未购改善多 0.006059，两者相抵使最终 NMAE 高 0.001400。两条轨迹经过不同的已购状态，这只是实际路径的分解，不能证明同一状态下 Full 选点优于随机。', '',
    '对机制的判断仍有限。目标和筛选干预给出值得后续验证的线索；预测世界评分没有统一方向。Full 的四批中有一批令未购位置误差增加，Random 也有一批，且两者累计未购改善都为正。这不足以把差距归因于掩码/解码器失配，也不能判断 effect head 过拟合。匹配状态证据缺失，候选筛选和候选内评分的普遍作用仍无法确定。', '',
    '本轮采用 fresh_conditioned_worlds_no_rejection_gate 新对照协议，未混入旧 Table 4、旧测试集或 v2 指标。未调阈值、换样本、重训或扩大运行。本轮结果不构成最终方法优于 SOTA 的证据。', '']
(root / 'ANALYSIS.md').write_text('\n'.join(lines))
print(json.dumps(dict(status=status['status'], smoke_trajectories=9, failed_probe_tasks=1, pilot_started=False, timing=timing), indent=2))
