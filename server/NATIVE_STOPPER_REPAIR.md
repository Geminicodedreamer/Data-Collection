# r6: native fixed-quality stopper dispatch repair

Actual formal r5 E1 runs failed with ValueError: Unknown historical reconstruction kind. The actual stack reached runner.py's native quality-estimate branch and CandidateGenerator.update, then HistoricalModel.predict_and_sample. Native DSPO decoding had completed, but workflows.run had overwritten candidates.reconstructor with the native decoder label "native" even though the frozen stopper checkpoint and candidate_generator identity explicitly specify probabilistic.

The repair changes only candidate dispatch for native methods in fixed_quality mode to probabilistic. The native decoder label, acquisition stages, native algorithms, trained weights, optimizer settings, seeds, panels and budget caps remain unchanged. Shared-method dispatch and native fixed-budget behavior are unchanged. No test metrics were used; only error paths and configuration types were inspected.

All six r5 SGP fits are complete with 672 finite field/feature loss records and verified weight hashes/training origins. These and every other completed training artifact retain their original source. r6 changes evaluation orchestration only: a new frozen validation protocol and new evaluation output namespace are required by the existing code/protocol hash contract. Old r5 protocols, failed/finished/in-flight E1 runs, logs and database snapshot are retained; their results are superseded for the canonical r6 evaluation cohort. No old result is relabeled as new.

The same registered jobs 6-19 resume under r6; jobs 1-5 stay completed. There remain exactly 19 jobs and 2649 registered evaluation trajectories, seed 0, budgets 0.2/0.4 and the original training/validation/test panels. There are no additional smoke, pilot, E0 or unit-test tasks.
