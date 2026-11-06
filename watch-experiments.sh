#!/bin/bash

cd "$HOME/Documents/CS4352/icpp-2024-mris" || exit 1

PHONE="+19723699204"
STATE="experiment-logs/imessage-watcher-state"
FIG3="experiments/results/3_scheduler_benchmark_jobs_32_1.parquet"
FIG4LOG="experiment-logs/figure4_full_batch.log"

mkdir -p "$STATE"

notify() {
    osascript - "$PHONE" "$1" <<'APPLESCRIPT'
on run argv
    set recipient to item 1 of argv
    set messageText to item 2 of argv

    tell application "Messages"
        set svc to first service whose service type is iMessage
        set person to buddy recipient of svc
        send messageText to person
    end tell
end run
APPLESCRIPT
}

send_once() {
    local marker="$1"
    local message="$2"

    if [ ! -f "$STATE/$marker" ]; then
        if notify "$message"; then
            touch "$STATE/$marker"
            echo "$(date): $message"
        fi
    fi
}

echo "======================================"
echo "MRIS EXPERIMENT WATCHER"
echo "Started: $(date)"
echo "Figure 3: 128k jobs"
echo "Figure 4: 5, 10, 20, 40 machines"
echo "Figure 6: R=4 through R=20"
echo "Checking every 60 seconds"
echo "======================================"

notify "MRIS watcher active. Monitoring Figures 3, 4, and 6."

while true; do

    # ==================================
    # FIGURE 3 — 128K JOBS
    # ==================================
    if [ -s "$FIG3" ]; then
        send_once "figure3_128k.sent" \
            "FIGURE 3 COMPLETE! 128k result saved."
    fi

    # ==================================
    # FIGURE 4 — WAITING / STARTED
    # ==================================

    if [ -f "$FIG4LOG" ]; then

        if grep -q "STARTING FIGURE 4 at" "$FIG4LOG"; then

            send_once "figure4_started.sent" \
                "FIGURE 4 STARTED! Figure 3 finished; machine scaling is now running."

        elif grep -q "Waiting for Figure 3" "$FIG4LOG"; then

            send_once "figure4_waiting.sent" \
                "FIGURE 4 QUEUED. Waiting for Figure 3 128k to finish."

        fi

        # Detect individual Figure 4 configurations starting.
        for m in 5 10 20 40; do

            if grep -q "STARTING FIGURE 4: m=$m" "$FIG4LOG"; then

                send_once "figure4_m${m}_started.sent" \
                    "FIGURE 4: Starting 64k jobs with $m machines."

            fi
        done
    fi

    # Detect completed Figure 4 results.
    FIG4_COMPLETE=0

    for m in 5 10 20 40; do

        file="experiments/results/4_scheduler_benchmark_machines_${m}_1.parquet"

        if [ -s "$file" ]; then

            send_once "figure4_m${m}_sent" \
                "FIGURE 4 COMPLETE: $m machines. 64k result saved."

            FIG4_COMPLETE=$((FIG4_COMPLETE + 1))
        fi
    done

    if [ "$FIG4_COMPLETE" -eq 4 ]; then

        send_once "figure4_all_sent" \
            "ALL FIGURE 4 RUNS COMPLETE! 5, 10, 20, and 40 machines finished."

    fi

    # ==================================
    # FIGURE 6 — RESOURCE SCALING
    # ==================================

    FIG6_COMPLETE=0

    for r in {4..20}; do

        file="experiments/results/5_scheduler_benchmark_resources_${r}_1.parquet"

        if [ -s "$file" ]; then

            FIG6_COMPLETE=$((FIG6_COMPLETE + 1))

            send_once "figure6_r${r}.sent" \
                "FIGURE 6 COMPLETE: R=$r. 32k result saved."

        fi
    done

    if [ "$FIG6_COMPLETE" -eq 17 ]; then

        send_once "figure6_all_sent" \
            "ALL FIGURE 6 RUNS COMPLETE! R=4 through R=20 finished."

    fi

    sleep 60
done
