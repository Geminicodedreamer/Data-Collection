#!/usr/bin/env python3
"""
Weak Scaling Experiment Script

This script performs weak scaling analysis by:
1. Scaling problem size proportionally with processor count
2. Comparing GPU vs CPU performance
3. Measuring memory usage and throughput

Weak scaling keeps the workload per processor constant as we increase
the number of processors.
"""

import argparse
import json
import multiprocessing as mp
import os
import sys
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import subprocess

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False
    print("Warning: psutil not available, memory tracking will be limited")

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False


@dataclass
class ScalingResult:
    """Results from a single weak scaling experiment"""
    processor_count: int
    problem_size: int
    device_type: str  # 'cpu' or 'gpu'
    execution_time: float  # seconds
    memory_used: float  # MB
    throughput: float  # operations per second
    efficiency: float  # relative to baseline
    peak_memory: float  # MB
    avg_memory: float  # MB
    workload_per_processor: int
    timestamp: str


class MemoryMonitor:
    """Monitor memory usage during execution"""

    def __init__(self):
        self.measurements = []
        self.monitoring = False
        self.process = None

    def start(self, pid: Optional[int] = None):
        """Start monitoring memory for a process"""
        if not HAS_PSUTIL:
            return

        self.monitoring = True
        self.measurements = []
        if pid is None:
            self.process = psutil.Process()
        else:
            self.process = psutil.Process(pid)

    def record(self):
        """Record current memory usage"""
        if not HAS_PSUTIL or not self.monitoring:
            return

        try:
            mem_info = self.process.memory_info()
            self.measurements.append(mem_info.rss / 1024 / 1024)  # Convert to MB
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    def stop(self) -> Tuple[float, float, float]:
        """Stop monitoring and return (current, peak, avg) memory in MB"""
        self.monitoring = False

        if not self.measurements:
            return 0.0, 0.0, 0.0

        current = self.measurements[-1] if self.measurements else 0.0
        peak = max(self.measurements) if self.measurements else 0.0
        avg = sum(self.measurements) / len(self.measurements) if self.measurements else 0.0

        return current, peak, avg


class WeakScalingExperiment:
    """Conducts weak scaling experiments"""

    def __init__(self, base_problem_size: int, max_processors: Optional[int] = None,
                 output_dir: str = "results"):
        """
        Initialize weak scaling experiment

        Args:
            base_problem_size: Problem size for single processor
            max_processors: Maximum number of processors to test (default: system max)
            output_dir: Directory to save results
        """
        self.base_problem_size = base_problem_size
        self.max_processors = max_processors or mp.cpu_count()
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.results: List[ScalingResult] = []

    def get_problem_size(self, processor_count: int) -> int:
        """Calculate problem size for given processor count (weak scaling)"""
        return self.base_problem_size * processor_count

    def check_gpu_available(self) -> bool:
        """Check if GPU is available"""
        try:
            result = subprocess.run(
                ["nvidia-smi", "-L"],
                capture_output=True,
                text=True,
                timeout=5
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False

    def run_cpu_workload(self, problem_size: int, num_threads: int) -> Tuple[float, float]:
        """
        Run CPU workload simulation

        Returns:
            (execution_time, operations_per_second)
        """
        # Simulate computational workload
        # In practice, replace this with your actual computation
        start_time = time.time()

        # Matrix operations to simulate work
        if HAS_NUMPY:
            np.random.seed(42)
            n = int(np.sqrt(problem_size))

            # Create work proportional to problem_size
            data = np.random.rand(n, n)
            result = np.dot(data, data.T)
            result = np.linalg.svd(result, compute_uv=False)
        else:
            # Fallback: computational loop
            result = 0
            for i in range(problem_size):
                result += i ** 0.5

        execution_time = time.time() - start_time
        throughput = problem_size / execution_time if execution_time > 0 else 0

        return execution_time, throughput

    def run_gpu_workload(self, problem_size: int) -> Tuple[float, float]:
        """
        Run GPU workload simulation

        Returns:
            (execution_time, operations_per_second)
        """
        try:
            import cupy as cp
        except ImportError:
            print("Warning: CuPy not available, skipping GPU test")
            return 0.0, 0.0

        start_time = time.time()

        # GPU computation
        n = int(cp.sqrt(problem_size))
        data = cp.random.rand(n, n)
        result = cp.dot(data, data.T)
        result = cp.linalg.svd(result, compute_uv=False)

        # Synchronize to ensure computation is complete
        cp.cuda.Stream.null.synchronize()

        execution_time = time.time() - start_time
        throughput = problem_size / execution_time if execution_time > 0 else 0

        return execution_time, throughput

    def run_experiment(self, processor_count: int, device_type: str = 'cpu') -> ScalingResult:
        """
        Run a single weak scaling experiment

        Args:
            processor_count: Number of processors to use
            device_type: 'cpu' or 'gpu'

        Returns:
            ScalingResult object
        """
        problem_size = self.get_problem_size(processor_count)
        workload_per_processor = self.base_problem_size

        print(f"\nRunning {device_type.upper()} experiment:")
        print(f"  Processors: {processor_count}")
        print(f"  Problem size: {problem_size:,}")
        print(f"  Workload per processor: {workload_per_processor:,}")

        # Start memory monitoring
        mem_monitor = MemoryMonitor()
        mem_monitor.start()

        # Run workload
        try:
            if device_type == 'cpu':
                execution_time, throughput = self.run_cpu_workload(
                    problem_size, processor_count
                )
            else:  # gpu
                execution_time, throughput = self.run_gpu_workload(problem_size)

            # Record memory periodically during execution
            mem_monitor.record()
        except Exception as e:
            print(f"Error during execution: {e}")
            execution_time, throughput = 0.0, 0.0

        # Stop memory monitoring
        current_mem, peak_mem, avg_mem = mem_monitor.stop()

        # Calculate efficiency relative to baseline (single processor)
        baseline = next(
            (r for r in self.results if r.processor_count == 1 and r.device_type == device_type),
            None
        )
        if baseline:
            # Ideal: execution time stays constant (efficiency = 1.0)
            efficiency = baseline.execution_time / execution_time if execution_time > 0 else 0.0
        else:
            efficiency = 1.0  # First result is baseline

        result = ScalingResult(
            processor_count=processor_count,
            problem_size=problem_size,
            device_type=device_type,
            execution_time=execution_time,
            memory_used=current_mem,
            throughput=throughput,
            efficiency=efficiency,
            peak_memory=peak_mem,
            avg_memory=avg_mem,
            workload_per_processor=workload_per_processor,
            timestamp=time.strftime("%Y-%m-%d %H:%M:%S")
        )

        self.results.append(result)
        self.print_result(result)

        return result

    def print_result(self, result: ScalingResult):
        """Print formatted result"""
        print(f"\n{'='*60}")
        print(f"Results for {result.device_type.upper()} - {result.processor_count} processor(s)")
        print(f"{'='*60}")
        print(f"Problem Size:         {result.problem_size:,}")
        print(f"Execution Time:       {result.execution_time:.4f} seconds")
        print(f"Throughput:           {result.throughput:,.2f} ops/sec")
        print(f"Efficiency:           {result.efficiency:.2%}")
        print(f"Memory (current):     {result.memory_used:.2f} MB")
        print(f"Memory (peak):        {result.peak_memory:.2f} MB")
        print(f"Memory (average):     {result.avg_memory:.2f} MB")
        print(f"{'='*60}\n")

    def run_scaling_suite(self, processor_counts: List[int], test_gpu: bool = True,
                         test_cpu: bool = True):
        """
        Run complete weak scaling suite

        Args:
            processor_counts: List of processor counts to test
            test_gpu: Whether to test GPU
            test_cpu: Whether to test CPU
        """
        print("\n" + "="*60)
        print("WEAK SCALING EXPERIMENT")
        print("="*60)
        print(f"Base problem size: {self.base_problem_size:,}")
        print(f"Max processors: {self.max_processors}")
        print(f"Processor counts to test: {processor_counts}")
        print(f"Test CPU: {test_cpu}")
        print(f"Test GPU: {test_gpu}")
        print("="*60)

        # Check GPU availability
        gpu_available = self.check_gpu_available() if test_gpu else False
        if test_gpu and not gpu_available:
            print("\nWarning: GPU requested but not available")
            test_gpu = False

        # Run experiments
        for proc_count in sorted(processor_counts):
            if proc_count > self.max_processors:
                print(f"\nSkipping {proc_count} processors (exceeds system max {self.max_processors})")
                continue

            if test_cpu:
                self.run_experiment(proc_count, 'cpu')

            if test_gpu:
                self.run_experiment(proc_count, 'gpu')

        # Save results
        self.save_results()
        self.print_summary()

    def save_results(self):
        """Save results to JSON file"""
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        output_file = self.output_dir / f"weak_scaling_{timestamp}.json"

        data = {
            "experiment_type": "weak_scaling",
            "base_problem_size": self.base_problem_size,
            "max_processors": self.max_processors,
            "results": [asdict(r) for r in self.results]
        }

        with open(output_file, 'w') as f:
            json.dump(data, f, indent=2)

        print(f"\nResults saved to: {output_file}")
        return output_file

    def print_summary(self):
        """Print summary of all results"""
        if not self.results:
            print("\nNo results to summarize")
            return

        print("\n" + "="*60)
        print("WEAK SCALING SUMMARY")
        print("="*60)

        # Group by device type
        cpu_results = [r for r in self.results if r.device_type == 'cpu']
        gpu_results = [r for r in self.results if r.device_type == 'gpu']

        if cpu_results:
            print("\nCPU Results:")
            print(f"{'Procs':<8} {'Problem Size':<15} {'Time (s)':<12} {'Throughput':<15} {'Efficiency':<12} {'Peak Mem (MB)':<15}")
            print("-" * 95)
            for r in sorted(cpu_results, key=lambda x: x.processor_count):
                print(f"{r.processor_count:<8} {r.problem_size:<15,} {r.execution_time:<12.4f} "
                      f"{r.throughput:<15,.2f} {r.efficiency:<12.2%} {r.peak_memory:<15.2f}")

        if gpu_results:
            print("\nGPU Results:")
            print(f"{'Procs':<8} {'Problem Size':<15} {'Time (s)':<12} {'Throughput':<15} {'Efficiency':<12} {'Peak Mem (MB)':<15}")
            print("-" * 95)
            for r in sorted(gpu_results, key=lambda x: x.processor_count):
                print(f"{r.processor_count:<8} {r.problem_size:<15,} {r.execution_time:<12.4f} "
                      f"{r.throughput:<15,.2f} {r.efficiency:<12.2%} {r.peak_memory:<15.2f}")

        # Compare GPU vs CPU if both available
        if cpu_results and gpu_results:
            print("\nGPU vs CPU Speedup:")
            print(f"{'Processors':<12} {'Speedup':<12} {'Memory Ratio (GPU/CPU)':<25}")
            print("-" * 50)
            for cpu_r in sorted(cpu_results, key=lambda x: x.processor_count):
                gpu_r = next(
                    (g for g in gpu_results if g.processor_count == cpu_r.processor_count),
                    None
                )
                if gpu_r and cpu_r.execution_time > 0:
                    speedup = cpu_r.execution_time / gpu_r.execution_time
                    mem_ratio = gpu_r.peak_memory / cpu_r.peak_memory if cpu_r.peak_memory > 0 else 0
                    print(f"{cpu_r.processor_count:<12} {speedup:<12.2f}x {mem_ratio:<25.2f}")

        print("\n" + "="*60)


def parse_processor_list(s: str) -> List[int]:
    """Parse processor count specification"""
    # Support formats: "1,2,4,8" or "1-8" or "1,2,4-8"
    result = []
    parts = s.split(',')
    for part in parts:
        if '-' in part:
            start, end = part.split('-')
            result.extend(range(int(start), int(end) + 1))
        else:
            result.append(int(part))
    return sorted(set(result))


def main():
    parser = argparse.ArgumentParser(
        description="Weak Scaling Experiment: Scale problem size with processor count",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Test with 1, 2, 4, 8 processors
  %(prog)s --processors 1,2,4,8 --base-size 10000

  # Test CPU only with power-of-2 processors
  %(prog)s --processors 1,2,4,8,16 --base-size 50000 --cpu-only

  # Test GPU only
  %(prog)s --processors 1,2,4 --base-size 100000 --gpu-only

  # Full scaling test
  %(prog)s --processors 1-16 --base-size 10000 --output results/weak
        """
    )

    parser.add_argument(
        '--processors', '-p',
        type=str,
        default='1,2,4,8',
        help='Processor counts to test (e.g., "1,2,4,8" or "1-8")'
    )

    parser.add_argument(
        '--base-size', '-b',
        type=int,
        default=10000,
        help='Base problem size for single processor (default: 10000)'
    )

    parser.add_argument(
        '--max-processors', '-m',
        type=int,
        default=None,
        help='Maximum processors available (default: system CPU count)'
    )

    parser.add_argument(
        '--output', '-o',
        type=str,
        default='results',
        help='Output directory for results (default: results)'
    )

    parser.add_argument(
        '--cpu-only',
        action='store_true',
        help='Test CPU only'
    )

    parser.add_argument(
        '--gpu-only',
        action='store_true',
        help='Test GPU only'
    )

    args = parser.parse_args()

    # Parse processor list
    try:
        processor_counts = parse_processor_list(args.processors)
    except ValueError as e:
        print(f"Error parsing processor list: {e}")
        sys.exit(1)

    if not processor_counts:
        print("Error: No valid processor counts specified")
        sys.exit(1)

    # Determine what to test
    test_cpu = not args.gpu_only
    test_gpu = not args.cpu_only

    # Create and run experiment
    experiment = WeakScalingExperiment(
        base_problem_size=args.base_size,
        max_processors=args.max_processors,
        output_dir=args.output
    )

    try:
        experiment.run_scaling_suite(
            processor_counts=processor_counts,
            test_gpu=test_gpu,
            test_cpu=test_cpu
        )
    except KeyboardInterrupt:
        print("\n\nExperiment interrupted by user")
        if experiment.results:
            print("Saving partial results...")
            experiment.save_results()
            experiment.print_summary()
        sys.exit(1)
    except Exception as e:
        print(f"\nError during experiment: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()

