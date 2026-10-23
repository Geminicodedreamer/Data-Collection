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
from sgptools.kernels.attentive import Attentive as ReferenceAttentive
from sgptools.kernels.neural_spectral import NeuralSpectral
from sgptools.core.osgpr import init_osgpr
from sgptools.core.transformations import IPPTransform
from sgptools.methods import ContinuousSGP
from sgptools.utils.gpflow import get_model_params, optimize_model


class Attentive(ReferenceAttentive):
    """Keep the reference covariance while enforcing its variance domain."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # The vendored implementation stores covariance amplitude as an
        # unconstrained Variable. L-BFGS can make it negative and destroy PSD.
        # A positive Parameter preserves the same covariance for valid values.
        initial = float(self._free_amplitude.numpy())
        self._free_amplitude = gpflow.Parameter(initial, transform=gpflow.utilities.positive())


    @tf.autograph.experimental.do_not_convert
    def get_representations(self, X):
        # Evaluate the SAME normalized softplus attention in log space.
        # Direct softplus(logits)/norm(softplus(logits)) becomes 0/0
        # for finite, very negative logits in actual registered training.
        logits = X
        for weight, bias in zip(self.nn._weights[:-1], self.nn._biases[:-1]):
            logits = self.nn.activation_fn(tf.matmul(logits, weight) + bias)
        logits = tf.matmul(logits, self.nn._weights[-1]) + self.nn._biases[-1]
        # Below log(machine epsilon), log(softplus(x)) equals x to
        # float64 precision. Clamp ONLY the unselected log branch so
        # its derivative cannot evaluate log(0) during tf.where backprop.
        threshold = tf.cast(np.log(np.finfo(np.float64).eps), logits.dtype)
        log_z = tf.where(logits < threshold, logits,
                        tf.math.log(tf.nn.softplus(tf.maximum(logits, threshold))))
        scaled = tf.exp(log_z - tf.reduce_max(log_z, axis=1, keepdims=True))
        return scaled / tf.sqrt(tf.reduce_sum(tf.square(scaled), axis=1, keepdims=True))


def noise_for_new_likelihood(value):
    # Gaussian's positive transform has an exclusive lower bound. A fitted
    # value can round to that bound when converted back to a scalar, although
    # its original unconstrained parameter was finite. Preserve the boundary
    # value to one representable ULP when constructing the next field's model.
    value = float(value)
    lower = float(gpflow.config.default_likelihood_positive_minimum())
    return float(np.nextafter(value, np.inf)) if value == lower else value


def make_kernel(config):
    if config["kernel"] == "attentive":
        return Attentive(num_dim=2, hidden_sizes=config["kernel_hidden_sizes"])
    if config["kernel"] == "neural_spectral":
        return NeuralSpectral(input_dim=2)
    if config["kernel"] == "rbf":
        return gpflow.kernels.SquaredExponential(lengthscales=config["length_scale"])
    raise ValueError("kernel must be attentive, neural_spectral or rbf")


def kernel_state(kernel):
    parameters = {name: np.asarray(value).tolist()
                  for name, value in gpflow.utilities.parameter_dict(kernel).items()}
    state = dict(parameters=parameters)
    if isinstance(kernel, Attentive):
        # A finite softplus parameter can round to zero. Preserve its exact
        # unconstrained value instead of taking inverse-softplus(0) on load.
        state["amplitude_unconstrained"] = float(kernel._free_amplitude.unconstrained_variable.numpy())
    return state


def restore_kernel(config, state):
    kernel = make_kernel(config)
    parameters = dict(state.get("parameters", state))
    raw = state.get("amplitude_unconstrained")
    if raw is not None:
        parameters = {key: value for key, value in parameters.items()
                      if not key.endswith("._free_amplitude")}
    gpflow.utilities.multiple_assign(kernel, {key: np.asarray(value) for key, value in parameters.items()})
    if raw is not None:
        kernel._free_amplitude.unconstrained_variable.assign(raw)
    return kernel
