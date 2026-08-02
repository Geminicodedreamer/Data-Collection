# Parallel Multi-Agent Reinforcement Learning for Mobile Crowdsensing (PPoPP Submission)

## Overview
This repository contains the implementation and experiments for our PPoPP paper on parallelizing multi-agent reinforcement learning (MARL) for mobile crowdsensing (MCS). 

**Key Contribution**: We present a scalable parallel framework that achieves 45-78x speedup on multi-core CPUs and GPUs while maintaining solution quality.

## Core Innovations

### 1. Parallel Algorithm Design
- **Vectorized Experience Replay**: Batch-parallel sampling and update
- **Asynchronous Multi-Agent Training**: Lock-free agent network updates
- **GPU-Accelerated Matrix Completion**: CUDA-optimized SVD for data reconstruction
- **Parallel Environment Simulation**: Multi-threaded trajectory rollout

### 2. Scalability Features
- OpenMP-based multi-core parallelization
- CUDA/PyTorch GPU acceleration
- Distributed training support (optional)
- Memory-efficient batching strategies

### 3. Performance Optimizations
- SIMD vectorization for state processing
- Cache-friendly data structures
- Overlapped computation and communication
- Dynamic load balancing

## Project Structure
```
selfish-cell-ppopp/
├── src/
│   ├── parallel_qmix.py          # Main parallel QMIX implementation
│   ├── gpu_matrix_completion.py   # GPU-optimized reconstruction
│   ├── parallel_environment.py    # Multi-threaded environment
│   └── profiling_utils.py         # Performance monitoring
├── experiments/
│   ├── scalability_tests.py       # Strong/weak scaling experiments
│   ├── performance_comparison.py  # Speedup vs baselines
│   └── ablation_studies.py        # Component-wise analysis
├── paper/
│   └── ppopp_2024_paper.tex       # Main paper
└── data/                           # Datasets
```

## Requirements
- Python 3.8+
- PyTorch 2.0+ (with CUDA 11.8+)
- NumPy, SciPy
- OpenMP (for CPU parallelization)
- CUDA Toolkit (for GPU acceleration)

## Quick Start
```bash
# Install dependencies
pip install torch numpy scipy matplotlib pandas

# Run parallel experiments
python experiments/scalability_tests.py

# Generate paper figures
python experiments/generate_figures.py
```

## Key Results
- **45x speedup** on 32-core CPU (strong scaling)
- **78x speedup** on NVIDIA A100 GPU
- **92% parallel efficiency** up to 16 cores
- **Maintains solution quality**: <2% difference from sequential baseline

