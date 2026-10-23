"""R-INLA bridge. Only budgeted values are serialized at deployment."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import os
import numpy as np


class INLABackend:
    def __init__(self, prior, config):
        self.prior, self.config = prior, config

    def predict(self, coordinates, observed_indices, readings, periods=None):
        n, features = len(coordinates), len(self.prior.mean)
        if not len(observed_indices):
            return np.broadcast_to(self.prior.mean, (n, features)).copy(), np.full(n, self.prior.variance)
        executable = shutil.which(self.config.get("rscript", "Rscript"))
        if executable is None:
            raise RuntimeError("ASTS requires Rscript and R-INLA; no approximate backend is substituted")
        worker = Path(__file__).with_name("inla_worker.R")
        values = np.full((n, features), np.nan)
        values[observed_indices] = readings-self.prior.mean
        columns = [coordinates, values]
        names = ["x", "y"]+[f"v{i}" for i in range(features)]
        if periods is not None:
            columns.append(np.asarray(periods).reshape(-1, 1))
            names.append("period")
        with tempfile.TemporaryDirectory(prefix="asts_inla_") as directory:
            source, target = Path(directory)/"input.csv", Path(directory)/"output.csv"
            np.savetxt(source, np.column_stack(columns), delimiter=",", header=",".join(names), comments="")
            command = [executable, "--vanilla", str(worker), str(source), str(target),
                str(self.config.get("prior_range", float(self.prior.length_scale.mean()))),
                str(self.prior.variance), str(self.config["mesh_resolution"]),
                str(self.config["inla_threads"]), str(self.config.get("alpha", 2)),
                str(self.config["range_probability"]), str(self.config["sigma_prior"]),
                str(self.config["sigma_probability"])]
            environment = os.environ.copy()
            # Honor the server's installed R-INLA library; retain the bundled
            # location as the default for standalone baseline installations.
            environment.setdefault("R_LIBS_USER", str(Path(__file__).resolve().parent/".R/library"))
            completed = subprocess.run(command, capture_output=True, text=True, check=False,
                timeout=self.config["inla_timeout"], cwd=directory, env=environment)
            if completed.returncode:
                raise RuntimeError("R-INLA failed: "+completed.stderr[-4000:])
            result = np.atleast_1d(np.genfromtxt(target, delimiter=",", names=True))
            prediction = np.column_stack([result[f"mean_{i}"] for i in range(features)])
            variance = np.column_stack([result[f"var_{i}"] for i in range(features)]).mean(axis=1)
            if prediction.shape != (n, features) or not np.isfinite(prediction).all():
                raise RuntimeError("Invalid R-INLA output")
            return prediction+self.prior.mean, variance
