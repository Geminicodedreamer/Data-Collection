#!/usr/bin/env python3
"""
Strong Scaling Experiment Script

Tests parallel performance with fixed problem size and varying thread counts.
Measures wall-clock time, speedup, and parallel efficiency.
Generates visualization plots for analysis.
"""

import subprocess
import time
import json
import argparse
import sys
from pathlib import Path
from typing import List, Dict, Tuple
import matplotlib.pyplot as plt
import numpy as np


class StrongScalingExperiment:
    """Manages strong scaling experiments with multiple thread counts."""

    def __init__(self, executable: str, problem_size: int,
                 thread_counts: List[int] = None, num_runs: int = 5):
        """
        Initialize the strong scaling experiment.

        Args:
            executable: Path to the parallel program executable
            problem_size: Fixed problem size for all runs
            thread_counts: List of thread counts to test (default: [1,2,4,8,16,32])
            num_runs: Number of repetitions per configuration for averaging
        """
        self.executable = Path(executable)
        self.problem_size = problem_size
        self.thread_counts = thread_counts or [1, 2, 4, 8, 16, 32]
        self.num_runs = num_runs
        self.results = {}

        if not self.executable.exists():
            raise FileNotFoundError(f"Executable not found: {self.executable}")

    def run_single_experiment(self, num_threads: int) -> float:
        """
        Run a single experiment with specified thread count.

        Args:
            num_threads: Number of threads to use

        Returns:
            Wall-clock time in seconds
        """
        env = os.environ.copy()
        env['OMP_NUM_THREADS'] = str(num_threads)

        start_time = time.perf_counter()

        try:
            result = subprocess.run(
                [str(self.executable), str(self.problem_size)],
                env=env,
                capture_output=True,
                text=True,
                timeout=600  # 10 minute timeout
            )

            if result.returncode != 0:
                print(f"Warning: Run with {num_threads} threads failed")
                print(f"stderr: {result.stderr}")
                return None

        except subprocess.TimeoutExpired:
            print(f"Warning: Run with {num_threads} threads timed out")
            return None

        end_time = time.perf_counter()
        return end_time - start_time

    def run_experiments(self) -> Dict:
        """
        Run all experiments across thread counts.

        Returns:
            Dictionary with results for each thread count
        """
        print(f"Starting strong scaling experiments")
        print(f"Executable: {self.executable}")
        print(f"Problem size: {self.problem_size}")
        print(f"Thread counts: {self.thread_counts}")
        print(f"Runs per configuration: {self.num_runs}")
        print("-" * 60)

        for num_threads in self.thread_counts:
            print(f"\nTesting with {num_threads} thread(s)...")
            times = []

            for run in range(self.num_runs):
                print(f"  Run {run + 1}/{self.num_runs}...", end=" ", flush=True)
                elapsed = self.run_single_experiment(num_threads)

                if elapsed is not None:
                    times.append(elapsed)
                    print(f"{elapsed:.4f}s")
                else:
                    print("FAILED")

            if times:
                self.results[num_threads] = {
                    'times': times,
                    'mean': np.mean(times),
                    'std': np.std(times),
                    'min': np.min(times),
                    'max': np.max(times)
                }
            else:
                print(f"  All runs failed for {num_threads} threads")
                self.results[num_threads] = None

        return self.results

    def calculate_metrics(self) -> Dict:
        """
        Calculate speedup and parallel efficiency metrics.

        Returns:
            Dictionary with speedup and efficiency for each thread count
        """
        if 1 not in self.results or self.results[1] is None:
            raise ValueError("Baseline (1 thread) results not available")

        baseline_time = self.results[1]['mean']
        metrics = {}

        for num_threads in self.thread_counts:
            if self.results[num_threads] is None:
                continue

            mean_time = self.results[num_threads]['mean']
            speedup = baseline_time / mean_time
            efficiency = speedup / num_threads * 100  # as percentage

            metrics[num_threads] = {
                'time': mean_time,
                'speedup': speedup,
                'efficiency': efficiency,
                'ideal_speedup': num_threads
            }

        return metrics

    def print_summary(self, metrics: Dict):
        """Print summary table of results."""
        print("\n" + "=" * 80)
        print("STRONG SCALING RESULTS SUMMARY")
        print("=" * 80)
        print(f"{'Threads':<10} {'Time (s)':<15} {'Speedup':<12} {'Efficiency':<15} {'Ideal Speedup':<15}")
        print("-" * 80)

        for num_threads in self.thread_counts:
            if num_threads not in metrics:
                print(f"{num_threads:<10} {'FAILED':<15}")
                continue

            m = metrics[num_threads]
            time_str = f"{m['time']:.4f} ± {self.results[num_threads]['std']:.4f}"
            speedup_str = f"{m['speedup']:.2f}x"
            efficiency_str = f"{m['efficiency']:.1f}%"
            ideal_str = f"{m['ideal_speedup']:.2f}x"

            print(f"{num_threads:<10} {time_str:<15} {speedup_str:<12} {efficiency_str:<15} {ideal_str:<15}")

        print("=" * 80)

    def generate_plots(self, metrics: Dict, output_dir: Path):
        """
        Generate visualization plots for the scaling results.

        Args:
            metrics: Calculated metrics dictionary
            output_dir: Directory to save plot images
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        threads = sorted([t for t in metrics.keys()])
        times = [metrics[t]['time'] for t in threads]
        speedups = [metrics[t]['speedup'] for t in threads]
        efficiencies = [metrics[t]['efficiency'] for t in threads]
        ideal_speedups = [metrics[t]['ideal_speedup'] for t in threads]

        # Create figure with 3 subplots
        fig, axes = plt.subplots(1, 3, figsize=(18, 5))

        # Plot 1: Execution Time vs Thread Count
        axes[0].plot(threads, times, 'o-', linewidth=2, markersize=8, label='Measured')
        axes[0].set_xlabel('Number of Threads', fontsize=12)
        axes[0].set_ylabel('Execution Time (seconds)', fontsize=12)
        axes[0].set_title('Strong Scaling: Execution Time', fontsize=14, fontweight='bold')
        axes[0].grid(True, alpha=0.3)
        axes[0].set_xscale('log', base=2)
        axes[0].set_xticks(threads)
        axes[0].set_xticklabels(threads)
        axes[0].legend()

        # Plot 2: Speedup vs Thread Count
        axes[1].plot(threads, speedups, 'o-', linewidth=2, markersize=8, label='Actual Speedup')
        axes[1].plot(threads, ideal_speedups, '--', linewidth=2, label='Ideal Speedup', alpha=0.7)
        axes[1].set_xlabel('Number of Threads', fontsize=12)
        axes[1].set_ylabel('Speedup', fontsize=12)
        axes[1].set_title('Strong Scaling: Speedup', fontsize=14, fontweight='bold')
        axes[1].grid(True, alpha=0.3)
        axes[1].set_xscale('log', base=2)
        axes[1].set_xticks(threads)
        axes[1].set_xticklabels(threads)
        axes[1].legend()

        # Plot 3: Parallel Efficiency
        axes[2].plot(threads, efficiencies, 'o-', linewidth=2, markersize=8, color='green')
        axes[2].axhline(y=100, color='red', linestyle='--', linewidth=2, alpha=0.7, label='Ideal (100%)')
        axes[2].set_xlabel('Number of Threads', fontsize=12)
        axes[2].set_ylabel('Parallel Efficiency (%)', fontsize=12)
        axes[2].set_title('Strong Scaling: Parallel Efficiency', fontsize=14, fontweight='bold')
        axes[2].grid(True, alpha=0.3)
        axes[2].set_xscale('log', base=2)
        axes[2].set_xticks(threads)
        axes[2].set_xticklabels(threads)
        axes[2].set_ylim([0, 110])
        axes[2].legend()

        plt.tight_layout()

        # Save the plot
        plot_file = output_dir / 'strong_scaling_results.png'
        plt.savefig(plot_file, dpi=300, bbox_inches='tight')
        print(f"\nPlot saved to: {plot_file}")

        plt.close()

    def save_results(self, metrics: Dict, output_file: Path):
        """
        Save results to JSON file.

        Args:
            metrics: Calculated metrics dictionary
            output_file: Path to output JSON file
        """
        output_data = {
            'experiment': 'strong_scaling',
            'executable': str(self.executable),
            'problem_size': self.problem_size,
            'num_runs': self.num_runs,
            'results': {}
        }

        for num_threads in self.thread_counts:
            if num_threads not in metrics:
                continue

            output_data['results'][str(num_threads)] = {
                'threads': num_threads,
                'mean_time': metrics[num_threads]['time'],
                'std_time': self.results[num_threads]['std'],
                'min_time': self.results[num_threads]['min'],
                'max_time': self.results[num_threads]['max'],
                'speedup': metrics[num_threads]['speedup'],
                'efficiency': metrics[num_threads]['efficiency'],
                'all_times': self.results[num_threads]['times']
            }

        output_file = Path(output_file)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w') as f:
            json.dump(output_data, f, indent=2)

        print(f"Results saved to: {output_file}")


def main():
    parser = argparse.ArgumentParser(
        description='Run strong scaling experiments for parallel programs',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python strong_scaling.py ./my_program 10000
  python strong_scaling.py ./my_program 10000 --threads 1 2 4 8 16
  python strong_scaling.py ./my_program 10000 --runs 10 --output results/
        """
    )

    parser.add_argument('executable', type=str,
                        help='Path to the parallel program executable')
    parser.add_argument('problem_size', type=int,
                        help='Problem size (fixed for all runs)')
    parser.add_argument('--threads', type=int, nargs='+', default=[1, 2, 4, 8, 16, 32],
                        help='Thread counts to test (default: 1 2 4 8 16 32)')
    parser.add_argument('--runs', type=int, default=5,
                        help='Number of runs per configuration (default: 5)')
    parser.add_argument('--output', type=str, default='./results',
                        help='Output directory for results and plots (default: ./results)')

    args = parser.parse_args()

    try:
        # Create experiment instance
        experiment = StrongScalingExperiment(
            executable=args.executable,
            problem_size=args.problem_size,
            thread_counts=args.threads,
            num_runs=args.runs
        )

        # Run experiments
        results = experiment.run_experiments()

        # Calculate metrics
        metrics = experiment.calculate_metrics()

        # Print summary
        experiment.print_summary(metrics)

        # Generate plots
        output_dir = Path(args.output)
        experiment.generate_plots(metrics, output_dir)

        # Save results to JSON
        json_file = output_dir / 'strong_scaling_results.json'
        experiment.save_results(metrics, json_file)

        print("\nExperiment completed successfully!")

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    import os
    main()
