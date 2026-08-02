#!/bin/bash
# Complete Execution Script for PPoPP Experiments
# This script runs all experiments and generates results for the paper

set -e  # Exit on error

echo "================================================================================"
echo "PPoPP Parallel QMIX Experimental Suite"
echo "================================================================================"
echo ""

# Configuration
PROJECT_DIR="/home/ybwang/selfish-cell-ppopp"
RESULTS_DIR="${PROJECT_DIR}/results"
DATA_FILE="${PROJECT_DIR}/data/PM25.csv"

# Create results directory
mkdir -p "${RESULTS_DIR}"

cd "${PROJECT_DIR}"

# Check prerequisites
echo "[1/6] Checking prerequisites..."
echo ""

# Check data file
if [ ! -f "${DATA_FILE}" ]; then
    echo "ERROR: Data file not found: ${DATA_FILE}"
    exit 1
fi
echo "✓ Data file exists"

# Check Python and packages
python3 -c "import torch; import numpy; import pandas; import matplotlib" 2>/dev/null
if [ $? -eq 0 ]; then
    echo "✓ Python packages available"
else
    echo "ERROR: Missing Python packages. Install with:"
    echo "  pip install torch numpy pandas matplotlib seaborn"
    exit 1
fi

# Check GPU
if python3 -c "import torch; print(torch.cuda.is_available())" | grep -q "True"; then
    GPU_NAME=$(python3 -c "import torch; print(torch.cuda.get_device_name(0))")
    echo "✓ GPU available: ${GPU_NAME}"
    USE_GPU=true
else
    echo "⚠ No GPU available, will use CPU only"
    USE_GPU=false
fi

echo ""

# Test basic functionality
echo "[2/6] Testing basic functionality..."
echo ""
python3 test_basic_functionality.py
if [ $? -eq 0 ]; then
    echo ""
    echo "✓ Basic functionality tests passed"
else
    echo ""
    echo "ERROR: Basic functionality tests failed"
    exit 1
fi

echo ""
echo "================================================================================"
echo "Starting Full Experimental Suite"
echo "================================================================================"
echo ""

# Run experiments
echo "[3/6] Running strong scaling experiments..."
echo "Expected time: 30-60 minutes"
echo ""
python3 experiments/run_all_experiments.py 2>&1 | tee "${RESULTS_DIR}/experiment_log.txt"

if [ $? -eq 0 ]; then
    echo ""
    echo "✓ All experiments completed successfully"
else
    echo ""
    echo "ERROR: Experiments failed. Check ${RESULTS_DIR}/experiment_log.txt"
    exit 1
fi

# Generate summary
echo ""
echo "[4/6] Generating results summary..."
echo ""

cat > "${RESULTS_DIR}/RESULTS_SUMMARY.md" << 'EOFSUM'
# Experimental Results Summary

## Files Generated

1. **strong_scaling_results.json** - Strong scaling data (fixed problem size, varying threads)
2. **strong_scaling.png** - Speedup and efficiency plots
3. **weak_scaling_results.json** - Weak scaling data (proportional problem scaling)
4. **weak_scaling.png** - Efficiency plot
5. **gpu_cpu_comparison.json** - GPU vs multi-threaded CPU performance
6. **gpu_cpu_comparison.png** - Performance comparison plot

## How to Use Results

### For Paper
1. Open JSON files to extract numerical results
2. Insert into LaTeX tables in paper/ppopp_2024_paper.tex
3. Include PNG plots as figures

### Example JSON Structure
```json
{
  "raw_results": {
    "1": 9072.5,
    "2": 4680.2,
    ...
  },
  "analysis": {
    "threads": [1, 2, 4, 8, 16, 32],
    "speedups": [1.0, 1.94, 3.76, 7.03, 13.0, 22.0],
    "efficiencies": [1.0, 0.97, 0.94, 0.88, 0.81, 0.69]
  }
}
```

EOFSUM

echo "✓ Results summary created"

# List all generated files
echo ""
echo "[5/6] Generated results files:"
echo ""
ls -lh "${RESULTS_DIR}"/*.json "${RESULTS_DIR}"/*.png 2>/dev/null || echo "No files generated yet"

echo ""
echo "[6/6] Next steps:"
echo ""
echo "1. Review results in ${RESULTS_DIR}/"
echo "2. Complete paper with experimental data:"
echo "   - Open paper/ppopp_2024_paper.tex"
echo "   - Insert results from JSON files"
echo "   - Add figure references for PNG plots"
echo "3. Run reviewer subagents for feedback"
echo "4. Iterate on revisions"

echo ""
echo "================================================================================"
echo "Experimental Suite Complete!"
echo "================================================================================"
echo ""
echo "Results directory: ${RESULTS_DIR}"
echo "Paper location: ${PROJECT_DIR}/paper/ppopp_2024_paper.tex"
echo ""

# Generate quick stats if results exist
if [ -f "${RESULTS_DIR}/strong_scaling_results.json" ]; then
    echo "Quick Stats:"
    python3 << 'EOFPY'
import json
import sys

try:
    with open('/home/ybwang/selfish-cell-ppopp/results/strong_scaling_results.json', 'r') as f:
        data = json.load(f)

    analysis = data.get('analysis', {})
    threads = analysis.get('threads', [])
    speedups = analysis.get('speedups', [])
    efficiencies = analysis.get('efficiencies', [])

    if len(threads) > 0:
        print(f"  Best speedup: {max(speedups):.2f}× (at {threads[speedups.index(max(speedups))]} threads)")
        print(f"  16-core efficiency: {efficiencies[threads.index(16)] * 100:.1f}%") if 16 in threads else None

        # GPU speedup
    if 'gpu_cpu_comparison.json' in open('/home/ybwang/selfish-cell-ppopp/results/strong_scaling_results.json').read():
        print(f"  GPU available: Check gpu_cpu_comparison.json")
except:
    pass
EOFPY
fi

echo ""
echo "Run './run_experiments.sh' to execute this script"
