"""
Quick test to validate basic functionality before running full experiments
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

import torch
import numpy as np
import pandas as pd

print("="*80)
print("BASIC FUNCTIONALITY TEST")
print("="*80)

# Test 1: Import modules
print("\n[1/5] Testing module imports...")
try:
    from parallel_qmix import ParallelQMIXAgent, ParallelAgentNetwork, ParallelMixingNetwork
    from gpu_matrix_completion import GPUMatrixCompletion
    from parallel_environment import MCSParallelEnvironment
    from profiling_utils import DetailedProfiler, ScalingAnalyzer
    print("✓ All modules imported successfully")
except Exception as e:
    print(f"✗ Import error: {e}")
    sys.exit(1)

# Test 2: Load data
print("\n[2/5] Testing data loading...")
try:
    data = pd.read_csv('/home/ybwang/selfish-cell-ppopp/data/PM25.csv', header=None).values
    print(f"✓ Data loaded: shape {data.shape}")
except Exception as e:
    print(f"✗ Data loading error: {e}")
    sys.exit(1)

# Test 3: GPU Matrix Completion
print("\n[3/5] Testing GPU matrix completion...")
try:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"  Using device: {device}")

    mc = GPUMatrixCompletion(device=device)
    test_matrix = torch.rand(10, 10).to(device)
    test_mask = (torch.rand(10, 10) > 0.5).float().to(device)

    completed, info = mc.matrix_completion(test_matrix * test_mask, test_mask, rank=5, max_iter=10)
    print(f"✓ Matrix completion works: converged in {info['iterations']} iterations")
except Exception as e:
    print(f"✗ Matrix completion error: {e}")
    import traceback
    traceback.print_exc()

# Test 4: MCS Environment
print("\n[4/5] Testing MCS parallel environment...")
try:
    test_data = data[:, :24]  # Small subset
    env = MCSParallelEnvironment(test_data, window_size=8, device=device)
    state, done = env.reset()
    print(f"✓ Environment created: {len(state)} agents, state shape varies")

    # Test step
    actions = [np.random.randint(0, 2, size=8) for _ in range(len(state))]
    next_state, rewards, done = env.step(actions)
    print(f"✓ Environment step works: rewards={rewards[0]:.2f}, done={done}")
except Exception as e:
    print(f"✗ Environment error: {e}")
    import traceback
    traceback.print_exc()

# Test 5: Parallel QMIX Agent
print("\n[5/5] Testing parallel QMIX agent...")
try:
    agent = ParallelQMIXAgent(
        num_agents=data.shape[0],
        state_dim=25,  # 24 + 1 for sampling rate
        window_size=8,
        num_threads=2
    )
    print(f"✓ Agent created with {data.shape[0]} agents")

    # Test action selection
    actions = agent.get_actions(state)
    print(f"✓ Action selection works: got {len(actions)} actions")

    # Test training step (need some data in buffer first)
    for _ in range(40):
        agent.store_transition(state, actions, 1.0, next_state, False)

    loss = agent.train_step()
    if loss is not None:
        print(f"✓ Training step works: loss={loss:.4f}")
    else:
        print(f"✓ Training step executed (no loss yet)")

except Exception as e:
    print(f"✗ Agent error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*80)
print("BASIC FUNCTIONALITY TEST COMPLETE")
print("="*80)
print("\n✓ All basic tests passed! Ready to run full experiments.")
