"""Sequential formal experiments; state and child processes survive SSH disconnects."""
from __future__ import annotations
import argparse, collections, fcntl, json, os, signal, sqlite3, subprocess, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

BASE=Path("/data4/ltfeng/collection-single-20261021-r1")
CODE=Path("/home/ltfeng/Agent-Level-Parallelism-single-20261021-r6")
DB=BASE/"queue"/"queue.sqlite3"

def connect():
    c=sqlite3.connect(DB,timeout=60)
    c.row_factory=sqlite3.Row
    c.execute("pragma journal_mode=WAL")
    return c

def write_json(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+".tmp")
    with tmp.open("w") as f:
        json.dump(value,f,indent=2);f.flush();os.fsync(f.fileno())
    tmp.replace(path)

def snapshot(c,active=None):
    counts=dict(c.execute("select status,count(*) from jobs group by status").fetchall())
    running=[dict(x) for x in c.execute("select id,name,phase,pid,started,log_path from jobs where status='running'")]
    value=dict(updated=time.time(),supervisor_pid=os.getpid(),counts=counts,running=running,
               total=sum(counts.values()),database=str(DB))
    if active:value["active"]=active
    write_json(BASE/"queue"/"status.json",value)
    return value

def perform(spec):
    if spec["action"]=="sequence":
        for index,child_spec in enumerate(spec["steps"]):
            print("STAGE",index+1,"OF",len(spec["steps"]),child_spec["action"],flush=True)
            code=perform(child_spec)
            if code:return code
        return 0
    if spec["action"]=="native_fit_grid":
        from native_fit_grid import perform_grid
        return perform_grid(spec)
    if spec["action"]=="checkpoint_reuse":
        from collectbench.utils import file_hash
        for catalog_path in spec["catalogs"]:
            catalog=json.loads(Path(catalog_path).read_text())
            if catalog.get("failures") or len(catalog["entries"])!=6:
                raise ValueError("Incomplete reusable native catalog: "+catalog_path)
            for entry in catalog["entries"]:
                if file_hash(entry["checkpoint"])!=entry["checkpoint_hash"]:
                    raise ValueError("Reused checkpoint changed")
                if not entry["metadata"].get("training_source"):
                    raise ValueError("Missing original training provenance")
        write_json(spec["output"],dict(catalogs=spec["catalogs"],original_metadata_preserved=True,
                   verified=time.time(),reason="Unchanged PGA-DPS/PhySense fitting and inference implementation"))
        print("REUSED_FITTED_CHECKPOINTS",6*len(spec["catalogs"]),flush=True)
        return 0
    if spec["action"]=="seed_report":
        counts=collections.Counter();queries=0;tasks=0
        for name in spec["manifests"]:
            manifest=json.loads(Path(name).read_text())
            for item in manifest["tasks"]:
                path=Path(name).parent/item["directory"]
                row=json.loads((path/"run.json").read_text());tasks+=1
                counts[row["stop_status"]]+=1
                if (path/"analysis.json").exists():
                    analysis=json.loads((path/"analysis.json").read_text())
                    queries+=len(analysis.get("queries",[]))
        write_json(spec["output"],dict(seed=spec["seed"],completed_trajectories=tasks,
                   statuses=dict(counts),query_results=queries,query_source="Registered AVG/SUM/COUNT from the same E1/E2 deliveries; no rerun or additional test feedback",
                   manifests=spec["manifests"],finished=time.time()))
        print("SEED_FINISHED",spec["seed"],"TRAJECTORIES",tasks,flush=True)
        return 0
    if spec["action"]=="merge_tune":
        catalogs=[json.loads(Path(p).read_text()) for p in spec["catalogs"]]
        out=Path(spec["output"]);out.mkdir(parents=True,exist_ok=True)
        merged=dict(schema="collectbench-model-catalog-v1",
                    entries=[e for x in catalogs for e in x["entries"]],
                    failures=[e for x in catalogs for e in x.get("failures",[])])
        write_json(out/"model_catalog.json",merged)
        command=spec["argv"]
    elif spec["action"]=="aggregate_family":
        manifests=[json.loads(Path(p).read_text()) for p in spec["manifests"]]
        tasks=[]
        for p,m in zip(spec["manifests"],manifests):
            for row in m["tasks"]:
                row=dict(row)
                row["directory"]=str((Path(p).parent/row["directory"]).resolve())
                tasks.append(row)
        first=manifests[0]
        write_json(spec["manifest"],dict(schema="collectbench-run-manifest-v1",tasks=tasks,
                   source=first.get("source"),expected_tasks=len(tasks),
                   child_manifests=spec["manifests"]))
        command=spec["argv"]
    else:command=spec["argv"]
    print("COMMAND "+json.dumps(command),flush=True)
    from gpu_dispatch import run_command
    result=run_command(command,CODE,BASE,sys.argv[2] if len(sys.argv)>2 else None)
    if result.returncode:return result.returncode
    manifest=spec.get("run_manifest")
    if manifest:
        m=json.loads(Path(manifest).read_text());bad=[]
        counts=collections.Counter()
        for item in m["tasks"]:
            path=Path(manifest).parent/item["directory"]/"run.json"
            row=json.loads(path.read_text())
            counts[row["stop_status"]]+=1
            if row["stop_status"]=="invalid_run":bad.append(dict(run_id=row["run_id"],reason=row.get("stop_reason")))
        print("RUN_STATUSES "+json.dumps(dict(counts)),flush=True)
        if bad:
            write_json(Path(manifest).with_name("invalid_runs.json"),bad)
            print("IMPLEMENTATION_FAILURES "+json.dumps(bad[:5]),flush=True)
            return 70
        if counts.get("training_failed",0):
            return 78
    return 0

def supervise():
    BASE.joinpath("logs").mkdir(exist_ok=True)
    lock=open(BASE/"queue"/"supervisor.lock","a")
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    c=connect()
    # A killed supervisor cannot silently duplicate a still-running child.
    for row in c.execute("select id,pid from jobs where status='running'").fetchall():
        try:os.kill(row["pid"],0)
        except (ProcessLookupError,TypeError):
            c.execute("update jobs set status='interrupted',finished=? where id=?",(time.time(),row["id"]))
        else:raise RuntimeError("Existing child still active; inspect PID "+str(row["pid"]))
    c.commit()
    child=None;stopping=False
    def stop(signum,frame):
        nonlocal stopping
        stopping=True
        if child and child.poll() is None:
            os.killpg(child.pid,signal.SIGTERM)
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
    print("SUPERVISOR_STARTED",os.getpid(),time.ctime(),flush=True)
    while not stopping:
        statuses={r["id"]:r["status"] for r in c.execute("select id,status from jobs")}
        ready=None;changed=False
        for row in c.execute("select * from jobs where status='pending' order by priority,id").fetchall():
            dep=json.loads(row["dependencies"])
            if any(statuses.get(x) in ("failed","blocked","interrupted") for x in dep):
                c.execute("update jobs set status='blocked',finished=? where id=?",(time.time(),row["id"]))
                changed=True
                continue
            if all(statuses.get(x) in ("succeeded","completed_with_failures") for x in dep):
                ready=row;break
        if changed:c.commit()
        if ready is None:
            state=snapshot(c)
            if state["counts"].get("pending",0)==0:
                print("QUEUE_FINISHED "+json.dumps(state["counts"]),flush=True);break
            time.sleep(15);continue
        job=dict(ready);log=Path(job["log_path"]);log.parent.mkdir(parents=True,exist_ok=True)
        env=dict(os.environ,PYTHONUNBUFFERED="1",PYTHONHASHSEED="0",
                 CUDA_VISIBLE_DEVICES="0",OMP_NUM_THREADS="16",MKL_NUM_THREADS="16",
                 OPENBLAS_NUM_THREADS="16",NUMEXPR_NUM_THREADS="16",
                 TF_NUM_INTRAOP_THREADS="16",TF_NUM_INTEROP_THREADS="2",
                 TF_FORCE_GPU_ALLOW_GROWTH="true",TF_USE_LEGACY_KERAS="1",
                 TMPDIR=str(BASE/"tmp"),XDG_CACHE_HOME=str(BASE/"cache"),
                 MPLCONFIGDIR=str(BASE/"cache"/"matplotlib"),
                 TORCH_HOME=str(BASE/"cache"/"torch"),KERAS_HOME=str(BASE/"cache"/"keras"),
                 COLLECTBENCH_DATA_ROOT=str(BASE/"datasets"),
                 R_LIBS_USER="/data4/ltfeng/qmix/r-env/lib/R/library")
        if "_train_dspo" in job["name"]:
            for variable in ("OMP_NUM_THREADS","MKL_NUM_THREADS","OPENBLAS_NUM_THREADS","NUMEXPR_NUM_THREADS"):
                env[variable]="1"
        env["PATH"]="/data4/ltfeng/qmix/r-env/bin:"+env["PATH"]
        with log.open("a",buffering=1) as output:
            output.write("\nJOB_START "+json.dumps(dict(id=job["id"],name=job["name"],time=time.time()))+"\n")
            child=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),"execute",str(job["id"])],
                                   cwd=CODE,env=env,stdout=output,stderr=subprocess.STDOUT,start_new_session=True)
            c.execute("update jobs set status='running',pid=?,started=?,attempts=attempts+1 where id=?",
                      (child.pid,time.time(),job["id"]));c.commit()
            print("JOB_RUNNING",job["id"],job["name"],"PID",child.pid,flush=True)
            while child.poll() is None and not stopping:
                snapshot(c,dict(id=job["id"],name=job["name"],pid=child.pid,log_path=str(log)))
                time.sleep(10)
            if stopping:
                try:child.wait(timeout=20)
                except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait()
            rc=child.returncode
            status="interrupted" if stopping else ("succeeded" if rc==0 else ("completed_with_failures" if rc==78 else "failed"))
            c.execute("update jobs set status=?,return_code=?,finished=? where id=?",
                      (status,rc,time.time(),job["id"]));c.commit()
            output.write("JOB_END "+json.dumps(dict(status=status,return_code=rc,time=time.time()))+"\n")
            print("JOB_ENDED",job["id"],status,rc,flush=True)
        child=None;snapshot(c)
    snapshot(c)

def main():
    p=argparse.ArgumentParser();p.add_argument("action",choices=["run","status","list","execute","retry"])
    p.add_argument("job_id",nargs="?",type=int);a=p.parse_args()
    if a.action=="run":supervise()
    elif a.action=="execute":
        row=connect().execute("select spec from jobs where id=?",(a.job_id,)).fetchone()
        sys.exit(perform(json.loads(row["spec"])))
    elif a.action=="status":
        c=connect()
        print(json.dumps(dict(counts=dict(c.execute("select status,count(*) from jobs group by status")),
              running=[dict(x) for x in c.execute("select id,name,pid,started,log_path from jobs where status='running'")],
              next=[dict(x) for x in c.execute("select id,name,phase from jobs where status='pending' order by priority,id limit 8")]),indent=2))
    elif a.action=="list":
        for r in connect().execute("select id,phase,status,name from jobs order by priority,id"):print(*r,sep="\t")
    elif a.action=="retry":
        c=connect();r=c.execute("select status from jobs where id=?",(a.job_id,)).fetchone()
        if r is None or r["status"] not in ("failed","interrupted"):raise ValueError("Only explicitly repaired jobs may be retried")
        # Previous logs and completed run artifacts are retained.
        c.execute("update jobs set status='pending',pid=null,return_code=null where id=?",(a.job_id,))
        c.execute("update jobs set status='pending' where status='blocked'")
        c.commit()
if __name__=="__main__":main()
