#!/bin/bash
set -euo pipefail

cd ~/Documents/CS4352/icpp-2024-mris
source .venv/bin/activate
export PYTHONPATH="$PWD"

mkdir -p experiment-logs experiments/results

run_job() {
    local label="$1"
    local output="$2"
    shift 2

    if [ -s "$output" ]; then
        echo "SKIPPING: $label (result already exists)"
        return
    fi

    echo
    echo "========================================"
    echo "STARTING: $label"
    date
    echo "========================================"

    /usr/bin/time -p python -u "$@" \
        2>&1 | tee "experiment-logs/${label}.log"

    if [ ! -s "$output" ]; then
        echo "FAILED: Missing $output"
        exit 1
    fi

    python - "$output" <<'PY'
import sys
import pandas as pd

path = sys.argv[1]
df = pd.read_parquet(path)

assert len(df) > 0, "Empty result"
assert "scheduler" in df.columns
assert {"C", "w"}.issubset(df.columns)

print(f"VALIDATED: {len(df):,} rows")
print(f"Schedulers: {df['scheduler'].nunique()}")
PY

    echo "COMPLETED: $label"
    date
}

# Phase 1: Adversarial experiment
run_job "figure6_2500_run1" \
    "experiments/results/6_adversarial_1.parquet" \
    experiments/6_adversarial.py \
    -n 2500 -m 1 -r 3 --run 1

# Phase 2: Figure 4 exploratory runs
# 8,000 jobs, separate run numbers from full experiments
for machines in 5 20 40; do
    run_job "figure4_pilot_m${machines}" \
        "experiments/results/4_scheduler_benchmark_machines_${machines}_901.parquet" \
        experiments/4_scheduler_benchmark_machines.py \
        --downsample_factor 512 \
        --downsample_offset 0 \
        --run 901 -m "$machines"
done

# Phase 3: Figure 5 exploratory runs
for resources in 4 12 20; do
    run_job "figure5_pilot_r${resources}" \
        "experiments/results/5_scheduler_benchmark_resources_${resources}_901.parquet" \
        experiments/5_scheduler_benchmark_resources.py \
        --downsample_factor 512 \
        --downsample_offset 0 \
        --run 901 -r "$resources"
done

# Phase 4: Figure 2 remaining workload sizes
for factor in 512 256 128 64; do
    run_job "figure2_factor${factor}_run1" \
        "experiments/results/2_MRIS_knapsack_${factor}_1.parquet" \
        experiments/2_MRIS_knapsack.py \
        --downsample_factor "$factor" \
        --downsample_offset 0 \
        --run 1
done

echo
echo "WEDNESDAY BATCH COMPLETE"
date
