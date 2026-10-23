"""Resume the existing registered SGP repair job without interrupting ASTS."""
from pathlib import Path
import json,os,sys,time,signal
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from single_queue import BASE,connect,perform

def main():
    c=connect();row=c.execute('select * from jobs where id=4').fetchone()
    if row['status']!='repairing':raise RuntimeError('SGP repair is already dispatched or no longer authorized')
    pid=os.getpid();started=time.time();log=Path(row['log_path'])
    c.execute("update jobs set status='running',pid=?,started=?,finished=null,return_code=null,attempts=attempts+1 where id=4 and status='repairing'",(pid,started));c.commit()
    env=dict(PYTHONUNBUFFERED='1',PYTHONHASHSEED='0',CUDA_VISIBLE_DEVICES='0',OMP_NUM_THREADS='16',MKL_NUM_THREADS='16',OPENBLAS_NUM_THREADS='16',NUMEXPR_NUM_THREADS='16',TF_NUM_INTRAOP_THREADS='16',TF_NUM_INTEROP_THREADS='2',TF_FORCE_GPU_ALLOW_GROWTH='true',TF_USE_LEGACY_KERAS='1',TMPDIR=str(BASE/'tmp'),XDG_CACHE_HOME=str(BASE/'cache'),MPLCONFIGDIR=str(BASE/'cache/matplotlib'),TORCH_HOME=str(BASE/'cache/torch'),KERAS_HOME=str(BASE/'cache/keras'),COLLECTBENCH_DATA_ROOT=str(BASE/'datasets'),R_LIBS_USER='/data4/ltfeng/qmix/r-env/lib/R/library')
    os.environ.update(env)
    with log.open('a',buffering=1) as stream:
        os.dup2(stream.fileno(),1);os.dup2(stream.fileno(),2)
        print('SGP_REPAIR_FORMAL_START',json.dumps(dict(time=started,pid=pid,source='r5',authorized='User requested fixing numerical failures first; existing job 4, no new job')),flush=True)
        try:rc=perform(json.loads(row['spec']))
        except BaseException as error:
            import traceback;traceback.print_exc();rc=1
        status='succeeded' if rc==0 else 'failed'
        c.execute('update jobs set status=?,return_code=?,finished=? where id=4',(status,rc,time.time()));c.commit()
        print('SGP_REPAIR_FORMAL_END',json.dumps(dict(time=time.time(),status=status,return_code=rc)),flush=True)
if __name__=='__main__':main()