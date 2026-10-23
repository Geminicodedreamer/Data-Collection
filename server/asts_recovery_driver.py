"""Resume the interrupted registered ASTS job after an observed server reboot."""
from pathlib import Path
import os,sys,json,time,traceback
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from single_queue import BASE,connect,perform

def main():
    c=connect();row=c.execute('select * from jobs where id=5').fetchone()
    if row['status']!='repairing':raise RuntimeError('ASTS recovery is not pending or is already dispatched')
    started=time.time();pid=os.getpid()
    c.execute("update jobs set status='running',pid=?,started=?,finished=null,return_code=null,attempts=attempts+1 where id=5 and status='repairing'",(pid,started));c.commit()
    env=dict(PYTHONUNBUFFERED='1',PYTHONHASHSEED='0',CUDA_VISIBLE_DEVICES='0',OMP_NUM_THREADS='16',MKL_NUM_THREADS='16',OPENBLAS_NUM_THREADS='16',NUMEXPR_NUM_THREADS='16',TF_NUM_INTRAOP_THREADS='16',TF_NUM_INTEROP_THREADS='2',TF_FORCE_GPU_ALLOW_GROWTH='true',TF_USE_LEGACY_KERAS='1',TMPDIR=str(BASE/'tmp'),XDG_CACHE_HOME=str(BASE/'cache'),MPLCONFIGDIR=str(BASE/'cache/matplotlib'),TORCH_HOME=str(BASE/'cache/torch'),KERAS_HOME=str(BASE/'cache/keras'),COLLECTBENCH_DATA_ROOT=str(BASE/'datasets'),R_LIBS_USER='/data4/ltfeng/qmix/r-env/lib/R/library')
    os.environ.update(env);os.environ['PATH']='/data4/ltfeng/qmix/r-env/bin:'+os.environ['PATH']
    with Path(row['log_path']).open('a',buffering=1) as stream:
        os.dup2(stream.fileno(),1);os.dup2(stream.fileno(),2)
        print('ASTS_INFRASTRUCTURE_RECOVERY_START',json.dumps(dict(time=started,pid=pid,reason='Server reboot; original registered job 5; completed cells retained; training still uses original r3 source')),flush=True)
        try:rc=perform(json.loads(row['spec']))
        except BaseException:traceback.print_exc();rc=1
        status='succeeded' if rc==0 else ('completed_with_failures' if rc==78 else 'failed')
        c.execute('update jobs set status=?,return_code=?,finished=? where id=5',(status,rc,time.time()));c.commit()
        print('ASTS_INFRASTRUCTURE_RECOVERY_END',json.dumps(dict(time=time.time(),status=status,return_code=rc)),flush=True)
if __name__=='__main__':main()
