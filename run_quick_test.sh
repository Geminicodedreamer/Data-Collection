#!/bin/bash
# Quick test script to validate functionality

cd /home/ybwang/selfish-cell-ppopp

echo "========================================"
echo "Starting Quick Functionality Test"
echo "========================================"

python3 test_basic_functionality.py

exit_code=$?

if [ $exit_code -eq 0 ]; then
    echo ""
    echo "✓ Test passed! Ready to run experiments."
    echo ""
    echo "Next step: Run full experiments with:"
    echo "  ./run_experiments.sh"
else
    echo ""
    echo "✗ Test failed with exit code $exit_code"
    echo "Please check the error messages above."
fi

exit $exit_code
