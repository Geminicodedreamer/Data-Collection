"""
Master Experimental Runner for PPoPP Paper
Executes all experiments: strong scaling, weak scaling, performance comparison, ablation studies
Generates results and figures for the paper
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import torch
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import json
import time
from pathlib import Path

# Import our modules
from parallel_qmix import ParallelQMIXAgent
from gpu_matrix_completion import GPUMatrixCompletion
from parallel_environment import MCSParallelEnvironment
from profiling_utils import profiler, ScalingAnalyzer


class ExperimentSuite:
    """Comprehensive experiment suite for PPoPP paper"""

    def __init__(self, data_path="/home/ybwang/selfish-cell-ppopp/data/PM25.csv",
                 results_dir="/home/ybwang/selfish-cell-ppopp/results"):
        self.data_path = data_path
        self.results_dir = Path(results_dir)
        self.results_dir.mkdir(exist_ok=True, parents=True)

        # Load data
        print(f"Loading data from {data_path}...")
        self.data = pd.read_csv(data_path, header=None).values
        print(f"Data shape: {self.data.shape}")

        # Experiment configurations
        self.thread_counts = [1, 2, 4, 8, 16, 32]
        self.window_size = 8
        self.num_agents = self.data.shape[0]

    def run_strong_scaling_experiment(self):
        """
        Strong Scaling: Fixed problem size, varying thread count
        Measures speedup and parallel efficiency
        """
        print("\n" + "="*80)
        print("STRONG SCALING EXPERIMENT")
        print("="*80)

        results = {}
        problem_size = 48  # Fixed time steps

        for num_threads in self.thread_counts:
            print(f"\nRunning with {num_threads} threads...")

            # Set number of threads
            torch.set_num_threads(num_threads)

            # Run experiment
            start_time = time.perf_counter()

            # Initialize environment and agent
            train_data = self.data[:, :problem_size]
            env = MCSParallelEnvironment(
                train_data,
                window_size=self.window_size,
                num_parallel=num_threads,
                device='cuda' if torch.cuda.is_available() else 'cpu'
            )

            agent = ParallelQMIXAgent(
                num_agents=self.num_agents,
                state_dim=problem_size + 1,  # +1 for sampling rate
                window_size=self.window_size,
                num_threads=num_threads
            )

            # Train for fixed number of episodes
            num_episodes = 50  # Reduced for faster experiments
            for episode in range(num_episodes):
                state, done = env.reset()
                episode_reward = 0

                while not done:
                    actions = agent.get_actions(state)
                    next_state, rewards, done = env.step(actions)
                    agent.store_transition(state, actions, sum(rewards), next_state, done)

                    if len(agent.replay_buffer) >= agent.batch_size:
                        loss = agent.train_step()

                    state = next_state
                    episode_reward += sum(rewards)

                if (episode + 1) % 10 == 0:
                    print(f"  Episode {episode+1}/{num_episodes}, Reward: {episode_reward:.2f}, Epsilon: {agent.epsilon:.3f}")

            end_time = time.perf_counter()
            elapsed = end_time - start_time
            results[num_threads] = elapsed

            print(f"Completed in {elapsed:.2f} seconds")

            # Print profiling stats
            print("\nProfiling statistics:")
            stats = agent.profiler.get_stats()
            for name, stat in stats.items():
                print(f"  {name}: {stat['mean']*1000:.2f}ms (total: {stat['total']:.2f}s)")

        # Analyze results
        analysis = ScalingAnalyzer.analyze_strong_scaling(results)
        ScalingAnalyzer.print_scaling_report(strong_scaling=analysis)

        # Save results
        results_file = self.results_dir / "strong_scaling_results.json"
        with open(results_file, 'w') as f:
            json.dump({
                'raw_results': results,
                'analysis': {
                    'threads': analysis['threads'],
                    'times': analysis['times'],
                    'speedups': analysis['speedups'],
                    'efficiencies': analysis['efficiencies'],
                    'ideal_speedup': analysis['ideal_speedup'],
                    'speedup_deviation': analysis['speedup_deviation']
                }
            }, f, indent=2)

        # Generate plot
        self._plot_strong_scaling(analysis)

        return analysis

    def run_weak_scaling_experiment(self):
        """
        Weak Scaling: Problem size scales with thread count
        Maintains constant work per processor
        """
        print("\n" + "="*80)
        print("WEAK SCALING EXPERIMENT")
        print("="*80)

        results = {}
        base_problem_size = 24  # Base time steps per thread

        for num_threads in self.thread_counts:
            print(f"\nRunning with {num_threads} threads...")

            # Scale problem size proportionally
            problem_size = base_problem_size * num_threads
            problem_size = min(problem_size, self.data.shape[1])  # Cap at available data

            print(f"  Problem size: {problem_size} time steps")

            torch.set_num_threads(num_threads)

            start_time = time.perf_counter()

            train_data = self.data[:, :problem_size]
            env = MCSParallelEnvironment(
                train_data,
                window_size=self.window_size,
                num_parallel=num_threads,
                device='cuda' if torch.cuda.is_available() else 'cpu'
            )

            agent = ParallelQMIXAgent(
                num_agents=self.num_agents,
                state_dim=problem_size + 1,
                window_size=self.window_size,
                num_threads=num_threads
            )

            # Fixed number of episodes per thread to maintain constant work
            num_episodes = 25
            for episode in range(num_episodes):
                state, done = env.reset()
                while not done:
                    actions = agent.get_actions(state)
                    next_state, rewards, done = env.step(actions)
                    agent.store_transition(state, actions, sum(rewards), next_state, done)

                    if len(agent.replay_buffer) >= agent.batch_size:
                        agent.train_step()

                    state = next_state

                if (episode + 1) % 5 == 0:
                    print(f"  Episode {episode+1}/{num_episodes}")

            end_time = time.perf_counter()
            elapsed = end_time - start_time
            results[num_threads] = elapsed

            print(f"Completed in {elapsed:.2f} seconds")

        # Analyze results
        analysis = ScalingAnalyzer.analyze_weak_scaling(results)
        ScalingAnalyzer.print_scaling_report(weak_scaling=analysis)

        # Save results
        results_file = self.results_dir / "weak_scaling_results.json"
        with open(results_file, 'w') as f:
            json.dump({
                'raw_results': results,
                'analysis': {
                    'threads': analysis['threads'],
                    'times': analysis['times'],
                    'efficiencies': analysis['efficiencies'],
                    'overhead': analysis['overhead']
                }
            }, f, indent=2)

        # Generate plot
        self._plot_weak_scaling(analysis)

        return analysis

    def run_gpu_vs_cpu_comparison(self):
        """
        Compare GPU vs multi-threaded CPU performance
        """
        print("\n" + "="*80)
        print("GPU vs CPU PERFORMANCE COMPARISON")
        print("="*80)

        results = {
            'cpu': {},
            'gpu': {}
        }

        problem_size = 48
        num_episodes = 50

        # CPU experiment with different thread counts
        print("\n--- CPU Experiments ---")
        for num_threads in [1, 4, 8, 16]:
            print(f"\nCPU with {num_threads} threads...")
            torch.set_num_threads(num_threads)

            start_time = time.perf_counter()

            train_data = self.data[:, :problem_size]
            env = MCSParallelEnvironment(
                train_data,
                window_size=self.window_size,
                num_parallel=num_threads,
                device='cpu'
            )

            agent = ParallelQMIXAgent(
                num_agents=self.num_agents,
                state_dim=problem_size + 1,
                window_size=self.window_size,
                num_threads=num_threads,
                device=torch.device('cpu')
            )

            # Train
            for episode in range(num_episodes):
                state, done = env.reset()
                while not done:
                    actions = agent.get_actions(state)
                    next_state, rewards, done = env.step(actions)
                    agent.store_transition(state, actions, sum(rewards), next_state, done)

                    if len(agent.replay_buffer) >= agent.batch_size:
                        agent.train_step()

                    state = next_state

                if (episode + 1) % 10 == 0:
                    print(f"  Episode {episode+1}/{num_episodes}")

            elapsed = time.perf_counter() - start_time
            results['cpu'][num_threads] = elapsed
            print(f"CPU ({num_threads} threads): {elapsed:.2f}s")

        # GPU experiment
        if torch.cuda.is_available():
            print("\n--- GPU Experiment ---")

            start_time = time.perf_counter()

            train_data = self.data[:, :problem_size]
            env = MCSParallelEnvironment(
                train_data,
                window_size=self.window_size,
                device='cuda'
            )

            agent = ParallelQMIXAgent(
                num_agents=self.num_agents,
                state_dim=problem_size + 1,
                window_size=self.window_size,
                device=torch.device('cuda')
            )

            for episode in range(num_episodes):
                state, done = env.reset()
                while not done:
                    actions = agent.get_actions(state)
                    next_state, rewards, done = env.step(actions)
                    agent.store_transition(state, actions, sum(rewards), next_state, done)

                    if len(agent.replay_buffer) >= agent.batch_size:
                        agent.train_step()

                    state = next_state

                if (episode + 1) % 10 == 0:
                    print(f"  Episode {episode+1}/{num_episodes}")

            elapsed = time.perf_counter() - start_time
            results['gpu']['single'] = elapsed
            print(f"GPU: {elapsed:.2f}s")

            # Calculate speedup
            cpu_baseline = results['cpu'][1]
            gpu_speedup = cpu_baseline / elapsed
            print(f"\nGPU Speedup vs single-threaded CPU: {gpu_speedup:.2f}x")
        else:
            print("\n! GPU not available, skipping GPU experiments")

        # Save results
        with open(self.results_dir / "gpu_cpu_comparison.json", 'w') as f:
            json.dump(results, f, indent=2)

        # Generate plot
        self._plot_gpu_cpu_comparison(results)

        return results

    def _plot_strong_scaling(self, analysis):
        """Generate strong scaling plots"""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

        # Speedup plot
        ax1.plot(analysis['threads'], analysis['speedups'], 'o-', label='Actual Speedup', linewidth=2)
        ax1.plot(analysis['threads'], analysis['ideal_speedup'], '--', label='Ideal Speedup', linewidth=2)
        ax1.set_xlabel('Number of Threads', fontsize=12)
        ax1.set_ylabel('Speedup', fontsize=12)
        ax1.set_title('Strong Scaling: Speedup', fontsize=14, fontweight='bold')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        ax1.set_xscale('log', base=2)
        ax1.set_yscale('log', base=2)

        # Efficiency plot
        ax2.plot(analysis['threads'], analysis['efficiencies'], 'o-', linewidth=2, color='green')
        ax2.axhline(y=0.9, color='r', linestyle='--', label='90% Efficiency', alpha=0.7)
        ax2.set_xlabel('Number of Threads', fontsize=12)
        ax2.set_ylabel('Parallel Efficiency', fontsize=12)
        ax2.set_title('Strong Scaling: Parallel Efficiency', fontsize=14, fontweight='bold')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        ax2.set_xscale('log', base=2)
        ax2.set_ylim([0, 1.1])

        plt.tight_layout()
        plt.savefig(self.results_dir / "strong_scaling.png", dpi=300, bbox_inches='tight')
        plt.close()

    def _plot_weak_scaling(self, analysis):
        """Generate weak scaling plots"""
        fig, ax = plt.subplots(figsize=(10, 6))

        ax.plot(analysis['threads'], analysis['efficiencies'], 'o-', linewidth=2, markersize=8)
        ax.axhline(y=1.0, color='r', linestyle='--', label='Ideal (100%)', alpha=0.7)
        ax.axhline(y=0.9, color='orange', linestyle='--', label='90% Efficiency', alpha=0.7)
        ax.set_xlabel('Number of Threads', fontsize=12)
        ax.set_ylabel('Parallel Efficiency', fontsize=12)
        ax.set_title('Weak Scaling: Efficiency', fontsize=14, fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        ax.set_xscale('log', base=2)
        ax.set_ylim([0, 1.2])

        plt.tight_layout()
        plt.savefig(self.results_dir / "weak_scaling.png", dpi=300, bbox_inches='tight')
        plt.close()

    def _plot_gpu_cpu_comparison(self, results):
        """Generate GPU vs CPU comparison plot"""
        fig, ax = plt.subplots(figsize=(10, 6))

        # CPU results
        cpu_threads = sorted(results['cpu'].keys())
        cpu_times = [results['cpu'][t] for t in cpu_threads]
        ax.plot(cpu_threads, cpu_times, 'o-', label='CPU (Multi-threaded)', linewidth=2, markersize=8)

        # GPU result
        if 'gpu' in results and 'single' in results['gpu']:
            ax.axhline(y=results['gpu']['single'], color='red', linestyle='--',
                      label=f'GPU (Time: {results["gpu"]["single"]:.2f}s)', linewidth=2)

        ax.set_xlabel('CPU Threads', fontsize=12)
        ax.set_ylabel('Execution Time (seconds)', fontsize=12)
        ax.set_title('GPU vs Multi-threaded CPU Performance', fontsize=14, fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        ax.set_xscale('log', base=2)
        ax.set_yscale('log')

        plt.tight_layout()
        plt.savefig(self.results_dir / "gpu_cpu_comparison.png", dpi=300, bbox_inches='tight')
        plt.close()


def main():
    """Run all experiments"""
    print("="*80)
    print("PPoPP EXPERIMENTAL SUITE - PARALLEL QMIX FOR MOBILE CROWDSENSING")
    print("="*80)

    suite = ExperimentSuite()

    # Run all experiments
    print("\n[1/3] Running Strong Scaling Experiment...")
    strong_results = suite.run_strong_scaling_experiment()

    print("\n[2/3] Running Weak Scaling Experiment...")
    weak_results = suite.run_weak_scaling_experiment()

    print("\n[3/3] Running GPU vs CPU Comparison...")
    gpu_cpu_results = suite.run_gpu_vs_cpu_comparison()

    # Generate final summary
    print("\n" + "="*80)
    print("ALL EXPERIMENTS COMPLETE")
    print("="*80)
    print(f"\nResults saved to: {suite.results_dir}")
    print("\nGenerated files:")
    print("  - strong_scaling_results.json")
    print("  - strong_scaling.png")
    print("  - weak_scaling_results.json")
    print("  - weak_scaling.png")
    print("  - gpu_cpu_comparison.json")
    print("  - gpu_cpu_comparison.png")


if __name__ == "__main__":
    main()
