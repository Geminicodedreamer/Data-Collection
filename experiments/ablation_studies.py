#!/usr/bin/env python3
"""
Ablation Study Script for PPO Optimizations

This script measures the impact of various optimization techniques:
1. Vectorized replay buffer
2. GPU matrix completion
3. Parallel environment rollouts
4. Batch size effects

Usage:
    python ablation_studies.py --config configs/base_config.yaml --output results/ablation/
"""

import argparse
import json
import time
import os
import sys
from pathlib import Path
from typing import Dict, List, Tuple, Any
from dataclasses import dataclass, asdict
import numpy as np

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    import torch
    import torch.multiprocessing as mp
except ImportError:
    print("Warning: PyTorch not available, some features will be disabled")
    torch = None


@dataclass
class AblationConfig:
    """Configuration for ablation study experiments"""
    env_name: str = "CartPole-v1"
    num_trials: int = 5
    num_episodes: int = 100
    hidden_size: int = 64
    learning_rate: float = 3e-4
    gamma: float = 0.99
    output_dir: str = "results/ablation"

    # Ablation flags
    use_vectorized_buffer: bool = True
    use_gpu_matrix: bool = True
    num_parallel_envs: int = 4
    batch_size: int = 64


@dataclass
class AblationResult:
    """Results from a single ablation experiment"""
    experiment_name: str
    config: Dict[str, Any]
    wall_time: float
    throughput: float  # steps per second
    memory_usage: float  # MB
    avg_reward: float
    std_reward: float
    gpu_utilization: float = 0.0

    def to_dict(self) -> Dict:
        return asdict(self)


class SimpleReplayBuffer:
    """Non-vectorized replay buffer baseline"""

    def __init__(self, capacity: int):
        self.capacity = capacity
        self.buffer = []
        self.position = 0

    def push(self, state, action, reward, next_state, done):
        if len(self.buffer) < self.capacity:
            self.buffer.append(None)
        self.buffer[self.position] = (state, action, reward, next_state, done)
        self.position = (self.position + 1) % self.capacity

    def sample(self, batch_size: int):
        indices = np.random.choice(len(self.buffer), batch_size, replace=False)
        batch = [self.buffer[i] for i in indices]
        states, actions, rewards, next_states, dones = zip(*batch)
        return (
            np.array(states),
            np.array(actions),
            np.array(rewards),
            np.array(next_states),
            np.array(dones)
        )

    def __len__(self):
        return len(self.buffer)


class VectorizedReplayBuffer:
    """Vectorized replay buffer for improved performance"""

    def __init__(self, capacity: int, state_dim: int, action_dim: int):
        self.capacity = capacity
        self.position = 0
        self.size = 0

        # Pre-allocate arrays
        self.states = np.zeros((capacity, state_dim), dtype=np.float32)
        self.actions = np.zeros((capacity, action_dim), dtype=np.float32)
        self.rewards = np.zeros(capacity, dtype=np.float32)
        self.next_states = np.zeros((capacity, state_dim), dtype=np.float32)
        self.dones = np.zeros(capacity, dtype=np.bool_)

    def push(self, state, action, reward, next_state, done):
        self.states[self.position] = state
        self.actions[self.position] = action
        self.rewards[self.position] = reward
        self.next_states[self.position] = next_state
        self.dones[self.position] = done

        self.position = (self.position + 1) % self.capacity
        self.size = min(self.size + 1, self.capacity)

    def sample(self, batch_size: int):
        indices = np.random.choice(self.size, batch_size, replace=False)
        return (
            self.states[indices],
            self.actions[indices],
            self.rewards[indices],
            self.next_states[indices],
            self.dones[indices]
        )

    def __len__(self):
        return self.size


class MatrixCompletionCPU:
    """CPU-based matrix completion baseline"""

    @staticmethod
    def complete_matrix(sparse_matrix: np.ndarray, mask: np.ndarray,
                       max_iter: int = 100, tol: float = 1e-4) -> np.ndarray:
        """Simple iterative matrix completion using alternating least squares"""
        m, n = sparse_matrix.shape
        rank = min(10, min(m, n) // 2)

        # Initialize factors
        U = np.random.randn(m, rank).astype(np.float32)
        V = np.random.randn(n, rank).astype(np.float32)

        for iteration in range(max_iter):
            # Update U
            for i in range(m):
                mask_i = mask[i]
                if mask_i.sum() > 0:
                    V_masked = V[mask_i]
                    y_i = sparse_matrix[i, mask_i]
                    U[i] = np.linalg.lstsq(V_masked, y_i, rcond=None)[0]

            # Update V
            for j in range(n):
                mask_j = mask[:, j]
                if mask_j.sum() > 0:
                    U_masked = U[mask_j]
                    y_j = sparse_matrix[mask_j, j]
                    V[j] = np.linalg.lstsq(U_masked, y_j, rcond=None)[0]

        return U @ V.T


class MatrixCompletionGPU:
    """GPU-accelerated matrix completion"""

    @staticmethod
    def complete_matrix(sparse_matrix: np.ndarray, mask: np.ndarray,
                       max_iter: int = 100, tol: float = 1e-4) -> np.ndarray:
        """GPU-accelerated matrix completion using PyTorch"""
        if torch is None or not torch.cuda.is_available():
            print("Warning: GPU not available, falling back to CPU")
            return MatrixCompletionCPU.complete_matrix(sparse_matrix, mask, max_iter, tol)

        device = torch.device('cuda')
        m, n = sparse_matrix.shape
        rank = min(10, min(m, n) // 2)

        # Convert to PyTorch tensors
        sparse_tensor = torch.from_numpy(sparse_matrix).float().to(device)
        mask_tensor = torch.from_numpy(mask).bool().to(device)

        # Initialize factors on GPU
        U = torch.randn(m, rank, device=device, requires_grad=False)
        V = torch.randn(n, rank, device=device, requires_grad=False)

        for iteration in range(max_iter):
            # Batch update U
            for i in range(m):
                mask_i = mask_tensor[i]
                if mask_i.sum() > 0:
                    V_masked = V[mask_i]
                    y_i = sparse_tensor[i, mask_i]
                    U[i] = torch.linalg.lstsq(V_masked, y_i).solution

            # Batch update V
            for j in range(n):
                mask_j = mask_tensor[:, j]
                if mask_j.sum() > 0:
                    U_masked = U[mask_j]
                    y_j = sparse_tensor[mask_j, j]
                    V[j] = torch.linalg.lstsq(U_masked, y_j).solution

        result = (U @ V.T).cpu().numpy()
        return result


class DummyEnvironment:
    """Lightweight environment for benchmarking"""

    def __init__(self, state_dim: int = 4, action_dim: int = 2):
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.state = None
        self.steps = 0
        self.max_steps = 200
        self.reset()

    def reset(self):
        self.state = np.random.randn(self.state_dim).astype(np.float32)
        self.steps = 0
        return self.state

    def step(self, action):
        self.steps += 1
        reward = np.random.randn() + 0.5
        done = self.steps >= self.max_steps or np.random.rand() < 0.01
        next_state = np.random.randn(self.state_dim).astype(np.float32)
        self.state = next_state
        return next_state, reward, done, {}


class ParallelEnvRunner:
    """Run multiple environments in parallel"""

    def __init__(self, num_envs: int, state_dim: int = 4, action_dim: int = 2):
        self.num_envs = num_envs
        self.envs = [DummyEnvironment(state_dim, action_dim) for _ in range(num_envs)]
        self.states = np.array([env.reset() for env in self.envs])

    def step(self, actions):
        """Step all environments with vectorized actions"""
        results = [env.step(action) for env, action in zip(self.envs, actions)]
        next_states, rewards, dones, infos = zip(*results)

        next_states = np.array(next_states)
        rewards = np.array(rewards)
        dones = np.array(dones)

        # Reset done environments
        for i, done in enumerate(dones):
            if done:
                next_states[i] = self.envs[i].reset()

        self.states = next_states
        return next_states, rewards, dones, infos

    def reset(self):
        self.states = np.array([env.reset() for env in self.envs])
        return self.states


class AblationRunner:
    """Main runner for ablation studies"""

    def __init__(self, config: AblationConfig):
        self.config = config
        self.results = []

    def measure_memory(self) -> float:
        """Measure current memory usage in MB"""
        try:
            import psutil
            process = psutil.Process(os.getpid())
            return process.memory_info().rss / 1024 / 1024
        except ImportError:
            return 0.0

    def measure_gpu_utilization(self) -> float:
        """Measure GPU utilization percentage"""
        if torch is None or not torch.cuda.is_available():
            return 0.0

        try:
            return torch.cuda.utilization()
        except:
            return 0.0

    def run_replay_buffer_ablation(self) -> List[AblationResult]:
        """Ablation study 1: Vectorized vs Non-vectorized replay buffer"""
        print("\n=== Replay Buffer Ablation Study ===")
        results = []

        state_dim = 4
        action_dim = 2
        capacity = 10000
        num_operations = 50000

        # Test non-vectorized buffer
        print("Testing non-vectorized replay buffer...")
        mem_before = self.measure_memory()
        start_time = time.time()

        buffer = SimpleReplayBuffer(capacity)
        for i in range(capacity):
            state = np.random.randn(state_dim).astype(np.float32)
            action = np.random.randn(action_dim).astype(np.float32)
            reward = np.random.randn()
            next_state = np.random.randn(state_dim).astype(np.float32)
            done = False
            buffer.push(state, action, reward, next_state, done)

        # Sample operations
        for _ in range(num_operations // self.config.batch_size):
            if len(buffer) >= self.config.batch_size:
                batch = buffer.sample(self.config.batch_size)

        elapsed = time.time() - start_time
        mem_after = self.measure_memory()

        results.append(AblationResult(
            experiment_name="replay_buffer_simple",
            config={"vectorized": False, "capacity": capacity},
            wall_time=elapsed,
            throughput=num_operations / elapsed,
            memory_usage=mem_after - mem_before,
            avg_reward=0.0,
            std_reward=0.0
        ))

        print(f"  Time: {elapsed:.3f}s, Throughput: {num_operations/elapsed:.1f} ops/s")

        # Test vectorized buffer
        print("Testing vectorized replay buffer...")
        mem_before = self.measure_memory()
        start_time = time.time()

        buffer = VectorizedReplayBuffer(capacity, state_dim, action_dim)
        for i in range(capacity):
            state = np.random.randn(state_dim).astype(np.float32)
            action = np.random.randn(action_dim).astype(np.float32)
            reward = np.random.randn()
            next_state = np.random.randn(state_dim).astype(np.float32)
            done = False
            buffer.push(state, action, reward, next_state, done)

        # Sample operations
        for _ in range(num_operations // self.config.batch_size):
            if len(buffer) >= self.config.batch_size:
                batch = buffer.sample(self.config.batch_size)

        elapsed = time.time() - start_time
        mem_after = self.measure_memory()

        results.append(AblationResult(
            experiment_name="replay_buffer_vectorized",
            config={"vectorized": True, "capacity": capacity},
            wall_time=elapsed,
            throughput=num_operations / elapsed,
            memory_usage=mem_after - mem_before,
            avg_reward=0.0,
            std_reward=0.0
        ))

        print(f"  Time: {elapsed:.3f}s, Throughput: {num_operations/elapsed:.1f} ops/s")
        speedup = results[0].wall_time / results[1].wall_time
        print(f"  Speedup: {speedup:.2f}x")

        return results

    def run_matrix_completion_ablation(self) -> List[AblationResult]:
        """Ablation study 2: CPU vs GPU matrix completion"""
        print("\n=== Matrix Completion Ablation Study ===")
        results = []

        matrix_sizes = [(100, 100), (500, 500), (1000, 1000)]
        sparsity = 0.3

        for size in matrix_sizes:
            m, n = size
            print(f"Testing matrix size {m}x{n}...")

            # Create sparse matrix
            full_matrix = np.random.randn(m, n).astype(np.float32)
            mask = np.random.rand(m, n) < sparsity
            sparse_matrix = full_matrix * mask

            # Test CPU version
            print(f"  CPU version...")
            mem_before = self.measure_memory()
            start_time = time.time()

            result_cpu = MatrixCompletionCPU.complete_matrix(
                sparse_matrix, mask, max_iter=20
            )

            elapsed_cpu = time.time() - start_time
            mem_after = self.measure_memory()

            results.append(AblationResult(
                experiment_name=f"matrix_completion_cpu_{m}x{n}",
                config={"device": "cpu", "size": size, "sparsity": sparsity},
                wall_time=elapsed_cpu,
                throughput=m * n / elapsed_cpu,
                memory_usage=mem_after - mem_before,
                avg_reward=0.0,
                std_reward=0.0
            ))

            print(f"    Time: {elapsed_cpu:.3f}s")

            # Test GPU version if available
            if torch is not None and torch.cuda.is_available():
                print(f"  GPU version...")
                torch.cuda.synchronize()
                mem_before = self.measure_memory()
                start_time = time.time()

                result_gpu = MatrixCompletionGPU.complete_matrix(
                    sparse_matrix, mask, max_iter=20
                )

                torch.cuda.synchronize()
                elapsed_gpu = time.time() - start_time
                mem_after = self.measure_memory()
                gpu_util = self.measure_gpu_utilization()

                results.append(AblationResult(
                    experiment_name=f"matrix_completion_gpu_{m}x{n}",
                    config={"device": "gpu", "size": size, "sparsity": sparsity},
                    wall_time=elapsed_gpu,
                    throughput=m * n / elapsed_gpu,
                    memory_usage=mem_after - mem_before,
                    avg_reward=0.0,
                    std_reward=0.0,
                    gpu_utilization=gpu_util
                ))

                speedup = elapsed_cpu / elapsed_gpu
                print(f"    Time: {elapsed_gpu:.3f}s, Speedup: {speedup:.2f}x")
            else:
                print(f"  GPU not available, skipping GPU test")

        return results

    def run_parallel_envs_ablation(self) -> List[AblationResult]:
        """Ablation study 3: Parallel environment rollouts"""
        print("\n=== Parallel Environments Ablation Study ===")
        results = []

        state_dim = 4
        action_dim = 2
        num_steps = 10000

        env_counts = [1, 2, 4, 8, 16]

        for num_envs in env_counts:
            print(f"Testing {num_envs} parallel environments...")

            mem_before = self.measure_memory()
            start_time = time.time()

            env_runner = ParallelEnvRunner(num_envs, state_dim, action_dim)
            states = env_runner.reset()

            total_rewards = []
            for _ in range(num_steps // num_envs):
                # Random actions
                actions = [np.random.randn(action_dim).astype(np.float32)
                          for _ in range(num_envs)]
                next_states, rewards, dones, infos = env_runner.step(actions)
                total_rewards.extend(rewards)

            elapsed = time.time() - start_time
            mem_after = self.measure_memory()

            avg_reward = np.mean(total_rewards)
            std_reward = np.std(total_rewards)

            results.append(AblationResult(
                experiment_name=f"parallel_envs_{num_envs}",
                config={"num_envs": num_envs, "total_steps": num_steps},
                wall_time=elapsed,
                throughput=num_steps / elapsed,
                memory_usage=mem_after - mem_before,
                avg_reward=avg_reward,
                std_reward=std_reward
            ))

            print(f"  Time: {elapsed:.3f}s, Throughput: {num_steps/elapsed:.1f} steps/s")

        # Calculate speedups relative to single environment
        baseline_time = results[0].wall_time
        for result in results[1:]:
            speedup = baseline_time / result.wall_time
            num_envs = result.config["num_envs"]
            efficiency = speedup / num_envs * 100
            print(f"  {num_envs} envs: {speedup:.2f}x speedup, {efficiency:.1f}% efficiency")

        return results

    def run_batch_size_ablation(self) -> List[AblationResult]:
        """Ablation study 4: Batch size effects"""
        print("\n=== Batch Size Ablation Study ===")
        results = []

        state_dim = 4
        action_dim = 2
        capacity = 10000
        total_samples = 50000

        batch_sizes = [16, 32, 64, 128, 256, 512, 1024]

        # Prepare buffer
        buffer = VectorizedReplayBuffer(capacity, state_dim, action_dim)
        for i in range(capacity):
            state = np.random.randn(state_dim).astype(np.float32)
            action = np.random.randn(action_dim).astype(np.float32)
            reward = np.random.randn()
            next_state = np.random.randn(state_dim).astype(np.float32)
            done = False
            buffer.push(state, action, reward, next_state, done)

        for batch_size in batch_sizes:
            print(f"Testing batch size {batch_size}...")

            num_batches = total_samples // batch_size

            mem_before = self.measure_memory()
            start_time = time.time()

            for _ in range(num_batches):
                batch = buffer.sample(batch_size)
                # Simulate processing
                states, actions, rewards, next_states, dones = batch
                _ = states.mean()

            elapsed = time.time() - start_time
            mem_after = self.measure_memory()

            results.append(AblationResult(
                experiment_name=f"batch_size_{batch_size}",
                config={"batch_size": batch_size, "total_samples": total_samples},
                wall_time=elapsed,
                throughput=total_samples / elapsed,
                memory_usage=mem_after - mem_before,
                avg_reward=0.0,
                std_reward=0.0
            ))

            print(f"  Time: {elapsed:.3f}s, Throughput: {total_samples/elapsed:.1f} samples/s")

        return results

    def run_all_studies(self) -> Dict[str, List[AblationResult]]:
        """Run all ablation studies"""
        all_results = {}

        # Run each ablation study
        all_results["replay_buffer"] = self.run_replay_buffer_ablation()
        all_results["matrix_completion"] = self.run_matrix_completion_ablation()
        all_results["parallel_envs"] = self.run_parallel_envs_ablation()
        all_results["batch_size"] = self.run_batch_size_ablation()

        return all_results

    def save_results(self, results: Dict[str, List[AblationResult]], output_path: str):
        """Save results to JSON file"""
        output_dir = Path(output_path).parent
        output_dir.mkdir(parents=True, exist_ok=True)

        # Convert results to JSON-serializable format
        json_results = {}
        for study_name, study_results in results.items():
            json_results[study_name] = [r.to_dict() for r in study_results]

        with open(output_path, 'w') as f:
            json.dump(json_results, f, indent=2)

        print(f"\nResults saved to {output_path}")

    def print_summary(self, results: Dict[str, List[AblationResult]]):
        """Print summary of all results"""
        print("\n" + "=" * 80)
        print("ABLATION STUDY SUMMARY")
        print("=" * 80)

        for study_name, study_results in results.items():
            print(f"\n{study_name.upper().replace('_', ' ')}:")
            print("-" * 80)

            for result in study_results:
                print(f"  {result.experiment_name}:")
                print(f"    Wall time: {result.wall_time:.3f}s")
                print(f"    Throughput: {result.throughput:.1f} ops/s")
                print(f"    Memory: {result.memory_usage:.1f} MB")
                if result.gpu_utilization > 0:
                    print(f"    GPU Utilization: {result.gpu_utilization:.1f}%")

            # Calculate speedups for comparison
            if len(study_results) >= 2:
                baseline = study_results[0]
                best = min(study_results[1:], key=lambda x: x.wall_time)
                speedup = baseline.wall_time / best.wall_time
                print(f"\n  Best speedup: {speedup:.2f}x ({best.experiment_name})")


def main():
    parser = argparse.ArgumentParser(description="Run PPO ablation studies")
    parser.add_argument("--output", type=str, default="results/ablation/results.json",
                       help="Output path for results JSON")
    parser.add_argument("--num-trials", type=int, default=5,
                       help="Number of trials per experiment")
    parser.add_argument("--skip-gpu", action="store_true",
                       help="Skip GPU-based experiments")
    args = parser.parse_args()

    # Create configuration
    config = AblationConfig(
        output_dir=str(Path(args.output).parent),
        num_trials=args.num_trials
    )

    print("=" * 80)
    print("PPO OPTIMIZATION ABLATION STUDIES")
    print("=" * 80)
    print(f"Output: {args.output}")
    print(f"Trials per experiment: {args.num_trials}")

    if torch is not None and torch.cuda.is_available():
        print(f"GPU: {torch.cuda.get_device_name(0)}")
    else:
        print("GPU: Not available")

    # Run ablation studies
    runner = AblationRunner(config)
    results = runner.run_all_studies()

    # Save and display results
    runner.save_results(results, args.output)
    runner.print_summary(results)

    print("\n" + "=" * 80)
    print("ABLATION STUDIES COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    main()

