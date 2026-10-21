"""Deliberately invalid repeated-interval diagnostic; never an admissible verifier."""
import numpy as np
from .verification import FrozenVerifier
from .oracle import ObservationOracle
from .quality import evaluate
from .statistics import binomial_interval

class _RepeatedFixedTimeDiagnostic(FrozenVerifier):
    def upper_bounds(self,fixed_draws=None):
        original=self.kind
        try:
            self.kind="fixed"
            return super().upper_bounds(self.total_draws)
        finally:
            self.kind=original

def repeated_interval_diagnostic(task,reference,prediction,trials,max_draws,seed):
    """Report an unsafe boundary crossing, not a certificate or legal terminal run."""
    false_crossings,crossings,costs=0,0,[]
    for i in range(trials):
        oracle=ObservationOracle(task,reference)
        verifier=_RepeatedFixedTimeDiagnostic(task,prediction,oracle.state(),1,np.random.default_rng(seed+i))
        outcome=verifier.run(oracle,max_draws=max_draws)
        crossed=outcome["status"]=="certified"
        metric=evaluate(outcome["prediction"],reference,task,oracle.state())
        crossings+=int(crossed);false_crossings+=int(crossed and not metric["true_quality_pass"])
        costs.append(oracle.cost_total)
        # Intentionally discard the internal object. It is never serialized as a certificate.
        outcome["certificate"]=None
    return dict(schema="collectbench-unsafe-diagnostic-v1",admissible_for_certification=False,
                procedure="repeated ordinary fixed-time intervals without look correction",trials=trials,alpha=task.quality_contract.alpha,
                crossings=crossings,false_crossings=false_crossings,
                false_crossing_interval=binomial_interval(false_crossings,trials),
                mean_cost=float(np.mean(costs)),interpretation="conditional audit randomization; diagnostic only")
