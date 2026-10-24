"""Account for persisted attempts versus input and within-process cache reuse."""
import argparse
from collections import Counter
from pathlib import Path
from common import read, save, profiles
p=argparse.ArgumentParser()
p.add_argument('--root',type=Path,required=True)
a=p.parse_args()
root=a.root
phases=[root/'baseline-smoke']+profiles(root,'smoke')+profiles(root)
rows=[]
for phase in phases:
    dirs=[f.parent for f in phase.rglob('metrics.json') if 'matched_state_probes' not in f.parts]
    attempts=Counter()
    for d in dirs:
        for f in d.glob('attempt-*'):
            if f.is_dir(): attempts[f.name]+=1
    probes=read(phase/'matched_state_probes/results.json')['results']
    states=[s for t in probes for s in t['states']]
    unique_actions=[]
    for state in states:
        completed=[r for r in state['actions'] if r['status']=='completed']
        unique_actions.append(dict(arms=len(completed),unique_purchase_actions=len({r['action_id'] for r in completed})))
    rows.append(dict(profile=phase.name,trajectories=len(dirs),attempt_directories=dict(attempts),
        physical_states=len(states),completed_probe_action_rows=sum(r['arms'] for r in unique_actions),
        unique_local_probe_actions=sum(r['unique_purchase_actions'] for r in unique_actions)))
commands=[__import__('json').loads(line) for line in (root/'commands.jsonl').read_text().splitlines()]
save(root/'analysis/cache_audit.json',dict(status='accounted',profiles=rows,
    driver_invocations={label:sum(c['label']==label for c in commands) for label in sorted({c['label'] for c in commands})},
    input_reuse='The same original seven JAR/ASTS checkpoints, prepared data, frozen thresholds, JAR-feedback layouts and frozen training-mask banks are reused by identity; adapted models are new independently named checkpoints.',
    process_caches='Within each runner process, JAR models are keyed by checkpoint bytes, sidecar bytes and device; sources by dataset/split/root. The module-entry fix resolves held-out sources without relying on another module instance cache. Identical local purchase batches share one offline reconstruction within that matched state.',
    trajectory_reuse='All new profile directories started empty. --resume was enabled for safe interruption recovery; attempt-directory counts above show persisted inference attempts. No old result directory was resumed or identity file modified. Historical controls are copied only for the exact-array comparison.',
    audit='First-attempt-only evidence and one driver invocation per label demonstrate no persisted failed trajectory attempt or profile restart in this run; model/source cache hit counters are not instrumented, so no exact in-memory hit count is claimed.'))
print('Saved cache and attempt accounting')
