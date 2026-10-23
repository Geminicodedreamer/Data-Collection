# Formal sequential queue

Code: /home/ltfeng/Agent-Level-Parallelism-20261021
Storage: /data4/ltfeng/collection-20261021
Python: /data4/ltfeng/qmix/venv/bin/python

The queue contains full E1-E11 formal jobs and their training/validation dependencies. E0, smoke, pilot and unit tests are excluded by explicit user instruction. All 14 existing datasets are reused through a versioned data view; the original data are preserved.

Status: `python server/formal_queue.py status`
Full ordered list: `python server/formal_queue.py list`
Detached session: `tmux attach -t collection-formal-20261021`
Per-job logs: /data4/ltfeng/collection-20261021/logs
Queue database: /data4/ltfeng/collection-20261021/queue/queue.sqlite3
Manifest: /data4/ltfeng/collection-20261021/queue/queue_manifest.json
Supervisor log: /data4/ltfeng/collection-20261021/queue/supervisor.log

Only one job executes at a time, with 16 CPU threads and physical GPU 0 for CUDA methods. GPU 1 is left available. A scientific timeout/OOM/numerical failure is retained as a result. An execution error fails its job and blocks dependent jobs; independent jobs continue. No automatic retry loop modifies scientific outcomes. After an explicit infrastructure repair, `retry JOB_ID` resets that job while retaining logs and completed runs. `run` resumes the database without rerunning succeeded jobs. Interrupted jobs require explicit recovery.

Do not edit frozen algorithm code in place: code/data/protocol hashes bind each run. Runtime repairs that affect frozen code require a new versioned catalog/protocol and evaluation outputs. Queue scripts and generated configurations are outside the algorithm hash scope.
