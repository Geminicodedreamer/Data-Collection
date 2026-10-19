"""Direct use of the vendored GPflow SGP-Tools implementation."""
from pathlib import Path
import importlib.util
import sys
import os
import numpy as np

os.environ.setdefault("TF_USE_LEGACY_KERAS", "1")

ROOT = Path(__file__).resolve().parent
package_root = ROOT/"upstream/sgptools"
existing = sys.modules.get("sgptools")
if existing is not None and not Path(existing.__file__).resolve().is_relative_to(package_root):
    raise ImportError("An external sgptools is already loaded; use a separate process")
if existing is None:
    spec = importlib.util.spec_from_file_location("sgptools", package_root/"__init__.py",
        submodule_search_locations=[str(package_root)])
    module = importlib.util.module_from_spec(spec)
    sys.modules["sgptools"] = module
    spec.loader.exec_module(module)

import gpflow
import tensorflow as tf
from sgptools.kernels.attentive import Attentive
from sgptools.kernels.neural_spectral import NeuralSpectral
from sgptools.core.osgpr import init_osgpr
from sgptools.core.transformations import IPPTransform
from sgptools.methods import ContinuousSGP
from sgptools.utils.gpflow import get_model_params, optimize_model


def make_kernel(config):
    if config["kernel"] == "attentive":
        return Attentive(num_dim=2, hidden_sizes=config["kernel_hidden_sizes"])
    if config["kernel"] == "neural_spectral":
        return NeuralSpectral(input_dim=2)
    if config["kernel"] == "rbf":
        return gpflow.kernels.SquaredExponential(lengthscales=config["length_scale"])
    raise ValueError("kernel must be attentive, neural_spectral or rbf")


def kernel_state(kernel):
    return {name: np.asarray(value).tolist()
            for name, value in gpflow.utilities.parameter_dict(kernel).items()}


def restore_kernel(config, state):
    kernel = make_kernel(config)
    gpflow.utilities.multiple_assign(kernel, {key: np.asarray(value) for key, value in state.items()})
    return kernel
