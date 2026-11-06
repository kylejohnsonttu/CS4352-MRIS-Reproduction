#!/bin/bash

set -euo pipefail
export PYTHONPATH="$PWD"

echo "========================================"
echo "FIGURE 6 — FULL RESOURCE SCALING"
echo "32,000 jobs | 4–20 resources | Run 1"
echo "Started: $(date)"
echo "========================================"

for resources in {4..20}; do
    output="experiments/results/5_scheduler_benchmark_resources_${resources}_1.parquet"
    logfile="experiment-logs/figure6_32000_r${resources}_run1.log"

    if [ -s "$output" ]; then
        echo "SKIPPING R=$resources (result already exists)"
        continue
    fi

    echo
    echo "========================================"
    echo "STARTING R=$resources at $(date)"
    echo "========================================"

    /usr/bin/time -p python -u \
        experiments/5_scheduler_benchmark_resources.py \
        --downsample_factor 128 \
        --downsample_offset 0 \
        --run 1 \
        -r "$resources" \
        2>&1 | tee "$logfile"

    if [ ! -s "$output" ]; then
        echo "ERROR: Missing output for R=$resources"
        exit 1
    fi

    echo "COMPLETED R=$resources at $(date)"
done

echo
echo "ALL FIGURE 6 CONFIGURATIONS COMPLETE"
date
