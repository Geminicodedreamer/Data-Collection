#!/usr/bin/env python3
"""
Performance Comparison Script for Selfish Cell Simulation
Compares: Sequential, Multi-threaded CPU (OpenMP-style), GPU-accelerated, and Hybrid CPU+GPU
"""

import time
import numpy as np
import multiprocessing as mp
from functools import partial
from typing import Dict, List, Tuple, Optional
import json
import sys
import os

# Try to import GPU libraries
try:
    import cupy as cp
    GPU_AVAILABLE = True
except ImportError:
    GPU_AVAILABLE = False
    print("Warning: CuPy not available. GPU benchmarks will be skipped.")


class SelfishCellSimulation:
    """Base simulation class with different execution strategies"""

    def __init__(self, grid_size: int, num_iterations: int):
        self.grid_size = grid_size
        self.num_iterations = num_iterations
        self.grid = None

    def initialize_grid(self) -> np.ndarray:
        """Initialize grid with random values"""
        np.random.seed(42)
        return np.random.rand(self.grid_size, self.grid_size)

    def compute_cell_update(self, i: int, j: int, grid: np.ndarray) -> float:
        """Compute update for a single cell (simplified selfish cell logic)"""
        neighbors = []
        for di in [-1, 0, 1]:
            for dj in [-1, 0, 1]:
                if di == 0 and dj == 0:
                    continue
                ni = (i + di) % self.grid_size
                nj = (j + dj) % self.grid_size
                neighbors.append(grid[ni, nj])

        # Selfish cell update: maximize own value relative to neighbors
        avg_neighbor = np.mean(neighbors)
        return grid[i, j] * 0.5 + avg_neighbor * 0.3 + np.random.rand() * 0.2


class SequentialSimulation(SelfishCellSimulation):
    """Sequential baseline implementation"""

    def run(self) -> Tuple[float, np.ndarray]:
        """Run sequential simulation"""
        self.grid = self.initialize_grid()
        start_time = time.time()

        for iteration in range(self.num_iterations):
            new_grid = np.zeros_like(self.grid)
            for i in range(self.grid_size):
                for j in range(self.grid_size):
                    new_grid[i, j] = self.compute_cell_update(i, j, self.grid)
            self.grid = new_grid

        elapsed_time = time.time() - start_time
        return elapsed_time, self.grid


class MultiThreadedSimulation(SelfishCellSimulation):
    """Multi-threaded CPU implementation (OpenMP-style)"""

    def __init__(self, grid_size: int, num_iterations: int, num_threads: int = None):
        super().__init__(grid_size, num_iterations)
        self.num_threads = num_threads or mp.cpu_count()

    def update_row_range(self, start_row: int, end_row: int, grid: np.ndarray) -> np.ndarray:
        """Update a range of rows (worker function for parallel execution)"""
        result = np.zeros((end_row - start_row, self.grid_size))
        for i in range(start_row, end_row):
            for j in range(self.grid_size):
                result[i - start_row, j] = self.compute_cell_update(i, j, grid)
        return start_row, result

    def run(self) -> Tuple[float, np.ndarray]:
        """Run multi-threaded simulation"""
        self.grid = self.initialize_grid()
        start_time = time.time()

        # Determine row chunks for each thread
        rows_per_thread = self.grid_size // self.num_threads
        row_ranges = []
        for t in range(self.num_threads):
            start = t * rows_per_thread
            end = start + rows_per_thread if t < self.num_threads - 1 else self.grid_size
            row_ranges.append((start, end))

        for iteration in range(self.num_iterations):
            new_grid = np.zeros_like(self.grid)

            # Parallel execution using multiprocessing
            with mp.Pool(self.num_threads) as pool:
                worker_func = partial(self.update_row_range, grid=self.grid)
                results = pool.starmap(worker_func, row_ranges)

            # Collect results
            for start_row, partial_result in results:
                end_row = start_row + partial_result.shape[0]
                new_grid[start_row:end_row, :] = partial_result

            self.grid = new_grid

        elapsed_time = time.time() - start_time
        return elapsed_time, self.grid


class GPUSimulation(SelfishCellSimulation):
    """GPU-accelerated implementation using CuPy"""

    def __init__(self, grid_size: int, num_iterations: int):
        if not GPU_AVAILABLE:
            raise RuntimeError("GPU simulation requires CuPy to be installed")
        super().__init__(grid_size, num_iterations)

    def gpu_update_kernel(self, grid: cp.ndarray) -> cp.ndarray:
        """GPU kernel for updating all cells"""
        new_grid = cp.zeros_like(grid)

        # Use GPU-optimized convolution for neighbor averaging
        # Create kernel for 8-neighbor average
        kernel = cp.array([[1, 1, 1],
                          [1, 0, 1],
                          [1, 1, 1]], dtype=cp.float32) / 8.0

        # Pad grid for periodic boundary conditions
        padded = cp.pad(grid, 1, mode='wrap')

        # Compute neighbor averages using convolution
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                neighbors = padded[i:i+3, j:j+3]
                avg_neighbor = cp.sum(neighbors * kernel)
                new_grid[i, j] = grid[i, j] * 0.5 + avg_neighbor * 0.3 + cp.random.rand() * 0.2

        return new_grid

    def run(self) -> Tuple[float, np.ndarray]:
        """Run GPU-accelerated simulation"""
        # Initialize on CPU then transfer to GPU
        cpu_grid = self.initialize_grid()
        gpu_grid = cp.array(cpu_grid)

        start_time = time.time()

        for iteration in range(self.num_iterations):
            gpu_grid = self.gpu_update_kernel(gpu_grid)

        # Transfer back to CPU
        self.grid = cp.asnumpy(gpu_grid)
        elapsed_time = time.time() - start_time

        return elapsed_time, self.grid


class HybridSimulation(SelfishCellSimulation):
    """Hybrid CPU+GPU implementation"""

    def __init__(self, grid_size: int, num_iterations: int, gpu_fraction: float = 0.7):
        if not GPU_AVAILABLE:
            raise RuntimeError("Hybrid simulation requires CuPy to be installed")
        super().__init__(grid_size, num_iterations)
        self.gpu_fraction = gpu_fraction
        self.num_threads = mp.cpu_count()

    def run(self) -> Tuple[float, np.ndarray]:
        """Run hybrid CPU+GPU simulation"""
        self.grid = self.initialize_grid()
        start_time = time.time()

        # Determine split: GPU handles top portion, CPU handles bottom
        gpu_rows = int(self.grid_size * self.gpu_fraction)
        cpu_rows = self.grid_size - gpu_rows

        for iteration in range(self.num_iterations):
            new_grid = np.zeros_like(self.grid)

            # GPU portion
            gpu_grid = cp.array(self.grid[:gpu_rows, :])
            gpu_new = cp.zeros_like(gpu_grid)

            for i in range(gpu_rows):
                for j in range(self.grid_size):
                    neighbors = []
                    for di in [-1, 0, 1]:
                        for dj in [-1, 0, 1]:
                            if di == 0 and dj == 0:
                                continue
                            ni = (i + di) % self.grid_size
                            nj = (j + dj) % self.grid_size
                            # Handle boundary between GPU and CPU regions
                            if ni < gpu_rows:
                                neighbors.append(gpu_grid[ni, nj])
                            else:
                                neighbors.append(self.grid[ni, nj])

                    avg_neighbor = cp.mean(cp.array(neighbors))
                    gpu_new[i, j] = gpu_grid[i, j] * 0.5 + avg_neighbor * 0.3 + cp.random.rand() * 0.2

            # CPU portion (multi-threaded)
            cpu_result = np.zeros((cpu_rows, self.grid_size))
            rows_per_thread = max(1, cpu_rows // self.num_threads)
            row_ranges = []

            for t in range(self.num_threads):
                start = gpu_rows + t * rows_per_thread
                end = min(start + rows_per_thread, self.grid_size)
                if start < self.grid_size:
                    row_ranges.append((start, end))

            if row_ranges:
                with mp.Pool(self.num_threads) as pool:
                    worker_func = partial(self._update_row_range_helper, grid=self.grid)
                    results = pool.starmap(worker_func, row_ranges)

                for start_row, partial_result in results:
                    end_row = start_row + partial_result.shape[0]
                    new_grid[start_row:end_row, :] = partial_result

            # Combine results
            new_grid[:gpu_rows, :] = cp.asnumpy(gpu_new)
            self.grid = new_grid

        elapsed_time = time.time() - start_time
        return elapsed_time, self.grid

    def _update_row_range_helper(self, start_row: int, end_row: int, grid: np.ndarray) -> Tuple[int, np.ndarray]:
        """Helper for CPU portion of hybrid simulation"""
        result = np.zeros((end_row - start_row, self.grid_size))
        for i in range(start_row, end_row):
            for j in range(self.grid_size):
                result[i - start_row, j] = self.compute_cell_update(i, j, grid)
        return start_row, result


def run_benchmark(sim_class, name: str, **kwargs) -> Dict:
    """Run a single benchmark and collect results"""
    print(f"\n{'='*60}")
    print(f"Running: {name}")
    print(f"{'='*60}")

    try:
        sim = sim_class(**kwargs)
        elapsed_time, final_grid = sim.run()

        result = {
            "name": name,
            "elapsed_time": elapsed_time,
            "grid_size": kwargs.get("grid_size"),
            "num_iterations": kwargs.get("num_iterations"),
            "success": True,
            "error": None
        }

        print(f"✓ Completed in {elapsed_time:.4f} seconds")
        print(f"  Grid size: {kwargs.get('grid_size')}x{kwargs.get('grid_size')}")
        print(f"  Iterations: {kwargs.get('num_iterations')}")

        return result

    except Exception as e:
        result = {
            "name": name,
            "elapsed_time": None,
            "grid_size": kwargs.get("grid_size"),
            "num_iterations": kwargs.get("num_iterations"),
            "success": False,
            "error": str(e)
        }
        print(f"✗ Failed: {e}")
        return result


def calculate_speedup(baseline_time: float, comparison_time: float) -> float:
    """Calculate speedup factor"""
    if comparison_time is None or comparison_time == 0:
        return 0.0
    return baseline_time / comparison_time


def print_summary_table(results: List[Dict]):
    """Print formatted summary table"""
    print(f"\n{'='*80}")
    print("PERFORMANCE COMPARISON SUMMARY")
    print(f"{'='*80}\n")

    # Find baseline time
    baseline_time = None
    for r in results:
        if r["name"] == "Sequential" and r["success"]:
            baseline_time = r["elapsed_time"]
            break

    # Print header
    print(f"{'Method':<25} {'Time (s)':<15} {'Speedup':<15} {'Status':<10}")
    print("-" * 80)

    # Print each result
    for result in results:
        name = result["name"]
        if result["success"]:
            time_str = f"{result['elapsed_time']:.4f}"
            if baseline_time:
                speedup = calculate_speedup(baseline_time, result["elapsed_time"])
                speedup_str = f"{speedup:.2f}x"
            else:
                speedup_str = "N/A"
            status = "✓ OK"
        else:
            time_str = "N/A"
            speedup_str = "N/A"
            status = "✗ Failed"

        print(f"{name:<25} {time_str:<15} {speedup_str:<15} {status:<10}")

    print("-" * 80)
    print()


def save_results_json(results: List[Dict], output_path: str):
    """Save results to JSON file"""
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"Results saved to: {output_path}")


def main():
    """Main execution function"""
    # Configuration
    GRID_SIZE = 512
    NUM_ITERATIONS = 10
    NUM_THREADS = mp.cpu_count()

    print("="*80)
    print("SELFISH CELL SIMULATION - PERFORMANCE COMPARISON")
    print("="*80)
    print(f"\nConfiguration:")
    print(f"  Grid size: {GRID_SIZE}x{GRID_SIZE}")
    print(f"  Iterations: {NUM_ITERATIONS}")
    print(f"  CPU threads available: {NUM_THREADS}")
    print(f"  GPU available: {GPU_AVAILABLE}")
    print()

    # Run benchmarks
    results = []

    # 1. Sequential baseline
    results.append(run_benchmark(
        SequentialSimulation,
        "Sequential",
        grid_size=GRID_SIZE,
        num_iterations=NUM_ITERATIONS
    ))

    # 2. Multi-threaded CPU
    results.append(run_benchmark(
        MultiThreadedSimulation,
        "Multi-threaded CPU",
        grid_size=GRID_SIZE,
        num_iterations=NUM_ITERATIONS,
        num_threads=NUM_THREADS
    ))

    # 3. GPU-accelerated (if available)
    if GPU_AVAILABLE:
        results.append(run_benchmark(
            GPUSimulation,
            "GPU-accelerated",
            grid_size=GRID_SIZE,
            num_iterations=NUM_ITERATIONS
        ))

    # 4. Hybrid CPU+GPU (if available)
    if GPU_AVAILABLE:
        results.append(run_benchmark(
            HybridSimulation,
            "Hybrid CPU+GPU",
            grid_size=GRID_SIZE,
            num_iterations=NUM_ITERATIONS,
            gpu_fraction=0.7
        ))

    # Print summary
    print_summary_table(results)

    # Save results
    output_path = "/home/ybwang/selfish-cell-ppopp/experiments/performance_results.json"
    save_results_json(results, output_path)

    # Print recommendations
    print("\nRecommendations:")
    successful_results = [r for r in results if r["success"]]
    if len(successful_results) > 1:
        fastest = min(successful_results, key=lambda x: x["elapsed_time"])
        print(f"  - Fastest method: {fastest['name']} ({fastest['elapsed_time']:.4f}s)")

        baseline = next((r for r in results if r["name"] == "Sequential" and r["success"]), None)
        if baseline and fastest["name"] != "Sequential":
            speedup = calculate_speedup(baseline["elapsed_time"], fastest["elapsed_time"])
            print(f"  - Best speedup: {speedup:.2f}x over sequential baseline")
    else:
        print("  - Not enough successful runs to compare")

    print("\n" + "="*80)


if __name__ == "__main__":
    main()
