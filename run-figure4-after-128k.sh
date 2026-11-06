#!/bin/bash
set -euo pipefail

cd "$HOME/Documents/CS4352/icpp-2024-mris"
source .venv/bin/activate
export PYTHONPATH="$PWD"

FIG3="experiments/results/3_scheduler_benchmark_jobs_32_1.parquet"

echo "=========================================="
echo "QUEUED: FIGURE 4 — FULL MACHINE SCALING"
echo "64,000 jobs | 5, 10, 20, 40 machines"
echo "Waiting for Figure 3 (128k)..."
echo "=========================================="

# Wait for Figure 3 to finish writing its result.
while true; do
    if [ -s "$FIG3" ]; then
        if python - "$FIG3" <<'PY'
import sys
import pyarrow.parquet as pq

try:
    metadata = pq.read_metadata(sys.argv[1])
    print(f"Figure 3 result: {metadata.num_rows:,} rows")
    assert metadata.num_rows == 640000
except Exception:
    sys.exit(1)
PY
        then
            echo "Figure 3 completed and validated!"
            break
        fi
    fi

    sleep 60
done

echo
echo "STARTING FIGURE 4 at $(date)"

for machines in 5 10 20 40; do
    output="experiments/results/4_scheduler_benchmark_machines_${machines}_1.parquet"
    logfile="experiment-logs/figure4_64000_m${machines}_run1.log"

    if [ -s "$output" ]; then
        echo "SKIPPING m=$machines (result exists)"
        continue
    fi

    echo "=========================================="
    echo "STARTING FIGURE 4: m=$machines"
    echo "Time: $(date)"
    echo "=========================================="

    /usr/bin/time -p python -u \
        experiments/4_scheduler_benchmark_machines.py \
        --downsample_factor 64 \
        --downsample_offset 0 \
        --run 1 \
        -m "$machines" \
        2>&1 | tee "$logfile"

    if [ ! -s "$output" ]; then
        echo "ERROR: Missing result for m=$machines"
        exit 1
    fi

    echo "COMPLETED m=$machines at $(date)"
done

echo
echo "ALL FIGURE 4 CONFIGURATIONS COMPLETE!"
date
