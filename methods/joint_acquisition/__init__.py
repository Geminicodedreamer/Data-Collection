"""Joint acquisition and reconstruction (JAR), an experimental research method.

Torch is imported lazily by the model registry, so existing methods retain their
original dependencies. This package does not use a multi-agent controller.
"""

MODEL_KINDS = ("joint", "joint_no_local", "joint_reconstruction_only")
METHODS = (
    "joint_acquisition", "jar_myopic", "jar_no_impact", "jar_global",
    "jar_random", "jar_cost", "jar_variance", "jar_frozen_order",
)
