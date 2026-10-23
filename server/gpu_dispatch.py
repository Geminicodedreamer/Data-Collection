"""Select an idle physical GPU before starting an existing formal CUDA command."""
from pathlib import Path
import json,os,subprocess,time

GPU_METHODS={'pga_dps','physense','dspo'}

def requires_gpu(command):
    if '--suite' not in command:return False
    from collectbench.config import load_suite
    suite=load_suite(command[command.index('--suite')+1])
    return str(suite.get('device','cpu')).startswith('cuda') and bool(GPU_METHODS.intersection(suite.get('methods',[])))

def gpu_inventory():
    result=subprocess.run(['nvidia-smi','--query-gpu=index,uuid,memory.free,memory.total,utilization.gpu','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=15,check=True)
    active=subprocess.run(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=15,check=True)
    processes={}
    for line in active.stdout.splitlines():
        values=[s.strip() for s in line.split(',')]
        if len(values)==2 and values[0].startswith('GPU-'):
            processes.setdefault(values[0],[]).append(int(values[1]))
    rows=[]
    minimum=int(os.environ.get('COLLECTBENCH_GPU_MIN_FREE_MB','8192'))
    for line in result.stdout.splitlines():
        values=[s.strip() for s in line.split(',')]
        if len(values)!=5:continue
        index,uuid,free,total,util=values
        row=dict(index=int(index),uuid=uuid,free_mb=int(free),total_mb=int(total),utilization=int(util),compute_pids=processes.get(uuid,[]))
        row['eligible']=not row['compute_pids'] and row['free_mb']>=minimum and row['utilization']<=20
        rows.append(row)
    return sorted(rows,key=lambda r:(not r['eligible'],r['utilization'],-r['free_mb'],r['index']))

def run_command(command,cwd,base,job_id=None):
    if not requires_gpu(command):return subprocess.run(command,cwd=cwd)
    queue=Path(base)/'queue';status=queue/'gpu_status.json'
    def publish(value):
        value.update(updated=time.time(),job_id=job_id,dispatcher_pid=os.getpid())
        temporary=status.with_name(status.name+'.tmp');temporary.write_text(json.dumps(value,indent=2));temporary.replace(status)
    last_notice=0.
    while True:
        try:
            inventory=gpu_inventory();available=[r for r in inventory if r['eligible']]
            error=None
        except (OSError,ValueError,subprocess.SubprocessError) as exc:
            inventory=[];available=[];error=str(exc)
        if available:break
        publish(dict(state='waiting_for_gpu',inventory=inventory,error=error))
        if time.time()-last_notice>=300:
            print('GPU_WAIT no idle GPU with at least 8192 MB free; existing tasks are untouched',flush=True);last_notice=time.time()
        time.sleep(30)
    selected=available[0]
    decision=dict(state='assigned',selected_gpu=selected,inventory=inventory,argv=command,
                  selection_reason='Idle GPU, sufficient free memory, then lower utilization and more free memory')
    publish(decision)
    with (queue/'gpu_assignments.jsonl').open('a') as stream:stream.write(json.dumps(decision)+'\n')
    print('GPU_ASSIGNED physical_index=%s uuid=%s free_mb=%s'%(selected['index'],selected['uuid'],selected['free_mb']),flush=True)
    env=dict(os.environ,CUDA_VISIBLE_DEVICES=selected['uuid'])
    result=subprocess.run(command,cwd=cwd,env=env)
    publish(dict(state='finished',selected_gpu=selected,return_code=result.returncode))
    return result