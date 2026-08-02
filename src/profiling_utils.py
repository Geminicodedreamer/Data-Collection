"""
Performance Profiling Utilities for Parallel QMIX
Tracks timing, memory, throughput, and parallel efficiency metrics
"""

import time
import torch
import psutil
import threading
from collections import defaultdict
from typing import Dict, List
import numpy as np
import json


class DetailedProfiler:
    """Comprehensive performance profiler for parallel algorithms"""

    def __init__(self, enable_gpu_profiling=True):
        self.enable_gpu = enable_gpu_profiling and torch.cuda.is_available()
        self.timings = defaultdict(list)
        self.memory_usage = defaultdict(list)
        self.throughput = defaultdict(list)
        self.active_timers = {}
        self.lock = threading.Lock()

        # GPU-specific metrics
        if self.enable_gpu:
            self.gpu_memory = defaultdict(list)
            self.gpu_utilization = defaultdict(list)

    def start_timer(self, name: str):
        """Start a named timer"""
        with self.lock:
            if self.enable_gpu:
                torch.cuda.synchronize()
            self.active_timers[name] = {
                'start': time.perf_counter(),
                'cpu_mem': psutil.Process().memory_info().rss / 1024**2,  # MB
            }
            if self.enable_gpu:
                self.active_timers[name]['gpu_mem'] = torch.cuda.memory_allocated() / 1024**2

    def end_timer(self, name: str, items_processed: int = 1):
        """End a named timer and record metrics"""
        with self.lock:
            if name not in self.active_timers:
                return

            if self.enable_gpu:
                torch.cuda.synchronize()

            end_time = time.perf_counter()
            start_data = self.active_timers[name]
            elapsed = end_time - start_data['start']

            # Record timing
            self.timings[name].append(elapsed)

            # Record memory
            cpu_mem_end = psutil.Process().memory_info().rss / 1024**2
            cpu_mem_delta = cpu_mem_end - start_data['cpu_mem']
            self.memory_usage[name].append(cpu_mem_delta)

            # Record throughput (items per second)
            if items_processed > 0:
                throughput = items_processed / elapsed
                self.throughput[name].append(throughput)

            # GPU metrics
            if self.enable_gpu:
                gpu_mem_end = torch.cuda.memory_allocated() / 1024**2
                gpu_mem_delta = gpu_mem_end - start_data['gpu_mem']
                self.gpu_memory[name].append(gpu_mem_delta)

            del self.active_timers[name]

    def get_summary(self) -> Dict:
        """Get statistical summary of all metrics"""
        summary = {}

        for name in self.timings:
            times = self.timings[name]
            summary[name] = {
                'timing': {
                    'mean': np.mean(times),
                    'std': np.std(times),
                    'min': np.min(times),
                    'max': np.max(times),
                    'total': np.sum(times),
                    'count': len(times)
                }
            }

            if name in self.memory_usage:
                mems = self.memory_usage[name]
                summary[name]['memory_mb'] = {
                    'mean': np.mean(mems),
                    'max': np.max(mems),
                }

            if name in self.throughput:
                tputs = self.throughput[name]
                summary[name]['throughput'] = {
                    'mean': np.mean(tputs),
                    'std': np.std(tputs),
                }

            if self.enable_gpu and name in self.gpu_memory:
                gpu_mems = self.gpu_memory[name]
                summary[name]['gpu_memory_mb'] = {
                    'mean': np.mean(gpu_mems),
                    'max': np.max(gpu_mems),
                }

        return summary

    def print_summary(self):
        """Print formatted summary"""
        summary = self.get_summary()
        print("\n" + "="*80)
        print("PERFORMANCE PROFILING SUMMARY")
        print("="*80)

        for name, metrics in summary.items():
            print(f"\n{name}:")
            if 'timing' in metrics:
                t = metrics['timing']
                print(f"  Time: {t['mean']*1000:.2f}ms ± {t['std']*1000:.2f}ms "
                      f"(min: {t['min']*1000:.2f}ms, max: {t['max']*1000:.2f}ms, total: {t['total']:.2f}s)")

            if 'throughput' in metrics:
                tp = metrics['throughput']
                print(f"  Throughput: {tp['mean']:.2f} ± {tp['std']:.2f} items/sec")

            if 'memory_mb' in metrics:
                mem = metrics['memory_mb']
                print(f"  CPU Memory: {mem['mean']:.2f} MB (max: {mem['max']:.2f} MB)")

            if 'gpu_memory_mb' in metrics:
                gpu_mem = metrics['gpu_memory_mb']
                print(f"  GPU Memory: {gpu_mem['mean']:.2f} MB (max: {gpu_mem['max']:.2f} MB)")

        print("="*80 + "\n")

    def save_to_json(self, filepath: str):
        """Save metrics to JSON file"""
        summary = self.get_summary()
        with open(filepath, 'w') as f:
            json.dump(summary, f, indent=2)

    def reset(self):
        """Reset all metrics"""
        self.timings.clear()
        self.memory_usage.clear()
        self.throughput.clear()
        self.active_timers.clear()
        if self.enable_gpu:
            self.gpu_memory.clear()
            self.gpu_utilization.clear()


class ScalingAnalyzer:
    """Analyzes strong and weak scaling performance"""

    @staticmethod
    def calculate_speedup(serial_time: float, parallel_time: float) -> float:
        """Calculate speedup factor"""
        return serial_time / parallel_time

    @staticmethod
    def calculate_efficiency(speedup: float, num_processors: int) -> float:
        """Calculate parallel efficiency (0-1)"""
        return speedup / num_processors

    @staticmethod
    def analyze_strong_scaling(results: Dict[int, float]) -> Dict:
        """
        Analyze strong scaling results
        results: {num_threads: execution_time}
        """
        threads = sorted(results.keys())
        serial_time = results[1] if 1 in results else min(results.values())

        analysis = {
            'threads': threads,
            'times': [results[t] for t in threads],
            'speedups': [ScalingAnalyzer.calculate_speedup(serial_time, results[t]) for t in threads],
            'efficiencies': []
        }

        for t in threads:
            speedup = ScalingAnalyzer.calculate_speedup(serial_time, results[t])
            efficiency = ScalingAnalyzer.calculate_efficiency(speedup, t)
            analysis['efficiencies'].append(efficiency)

        # Compute scalability metrics
        analysis['ideal_speedup'] = threads
        analysis['speedup_deviation'] = [
            abs(analysis['speedups'][i] - threads[i]) / threads[i]
            for i in range(len(threads))
        ]

        return analysis

    @staticmethod
    def analyze_weak_scaling(results: Dict[int, float], baseline_time: float = None) -> Dict:
        """
        Analyze weak scaling results
        results: {num_threads: execution_time}
        baseline_time: time for single processor (if different from results[1])
        """
        threads = sorted(results.keys())
        if baseline_time is None:
            baseline_time = results[1] if 1 in results else results[threads[0]]

        analysis = {
            'threads': threads,
            'times': [results[t] for t in threads],
            'efficiencies': [baseline_time / results[t] for t in threads],
            'overhead': [results[t] - baseline_time for t in threads]
        }

        return analysis

    @staticmethod
    def print_scaling_report(strong_scaling: Dict = None, weak_scaling: Dict = None):
        """Print formatted scaling analysis report"""
        print("\n" + "="*80)
        print("SCALABILITY ANALYSIS REPORT")
        print("="*80)

        if strong_scaling:
            print("\n--- STRONG SCALING ---")
            print(f"{'Threads':<10} {'Time (s)':<12} {'Speedup':<12} {'Efficiency':<12} {'Deviation':<12}")
            print("-" * 60)
            for i, t in enumerate(strong_scaling['threads']):
                print(f"{t:<10} {strong_scaling['times'][i]:<12.3f} "
                      f"{strong_scaling['speedups'][i]:<12.2f} "
                      f"{strong_scaling['efficiencies'][i]:<12.2%} "
                      f"{strong_scaling['speedup_deviation'][i]:<12.2%}")

        if weak_scaling:
            print("\n--- WEAK SCALING ---")
            print(f"{'Threads':<10} {'Time (s)':<12} {'Efficiency':<12} {'Overhead (s)':<12}")
            print("-" * 50)
            for i, t in enumerate(weak_scaling['threads']):
                print(f"{t:<10} {weak_scaling['times'][i]:<12.3f} "
                      f"{weak_scaling['efficiencies'][i]:<12.2%} "
                      f"{weak_scaling['overhead'][i]:<12.3f}")

        print("="*80 + "\n")


# Global profiler instance
profiler = DetailedProfiler()
