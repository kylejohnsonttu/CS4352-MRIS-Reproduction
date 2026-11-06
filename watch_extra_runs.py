from pathlib import Path
import os
import subprocess
import time

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "experiments/results"
LOGS = ROOT / "experiment-logs/extra-runs"
STATE = LOGS / "notifier-state"
STATE.mkdir(parents=True, exist_ok=True)

PHONE = os.environ.get("NOTIFY_PHONE", "").strip()

CONFIGS = {
    "Figure 1": [1024, 512, 256, 128],
    "Figure 2": [1024, 512, 256, 128],
    "Figure 3": [512, 256, 128],
}
PREFIXES = {
    "Figure 1": "1_MRIS_heuristics",
    "Figure 2": "2_MRIS_knapsack",
    "Figure 3": "3_scheduler_benchmark_jobs",
}

def notify(message):
    print(time.strftime("%a %H:%M:%S"), message, flush=True)

    # Always attempt a local macOS notification.
    applescript = (
        'on run argv\n'
        'display notification (item 1 of argv) '
        'with title "MRIS Extra Runs"\n'
        'end run'
    )
    subprocess.run(
        ["osascript", "-e", applescript, message],
        capture_output=True
    )

    if PHONE:
        applescript = '''
on run argv
    tell application "Messages"
        set targetService to first service whose service type = iMessage
        set targetBuddy to buddy (item 1 of argv) of targetService
        send (item 2 of argv) to targetBuddy
    end tell
end run
'''
        p = subprocess.run(
            ["osascript", "-e", applescript, PHONE, message],
            capture_output=True,
            text=True,
        )
        if p.returncode:
            print("iMessage error:", p.stderr.strip(), flush=True)

def send_once(key, message):
    marker = STATE / key
    if marker.exists():
        return
    notify(message)
    marker.write_text(time.ctime() + "\n")

print("Watching extra experiment results...", flush=True)

while True:
    for figure, factors in CONFIGS.items():
        prefix = PREFIXES[figure]
        for factor in factors:
            jobs = 4_096_000 // factor
            outputs = [
                RESULTS / f"{prefix}_{factor}_{run}.parquet"
                for run in (2, 3)
            ]
            if all(p.exists() and p.stat().st_size for p in outputs):
                key = f"{prefix}_{factor}"
                send_once(
                    key,
                    f"{figure}: both repeat runs complete "
                    f"for {jobs:,} jobs."
                )

    for queue in ("A", "B"):
        complete = LOGS / f"queue_{queue}.done"
        failed = LOGS / f"queue_{queue}.failed"
        if complete.exists():
            send_once(
                f"queue_{queue}_complete",
                f"MRIS repeat queue {queue} fully completed."
            )
        elif failed.exists():
            reason = failed.read_text().strip()
            send_once(
                f"queue_{queue}_failed",
                f"MRIS queue {queue} stopped: {reason[:180]}"
            )

    if all((LOGS / f"queue_{q}.done").exists()
           for q in ("A", "B")):
        send_once(
            "all_complete",
            "All 22 additional MRIS simulations completed."
        )
        break

    time.sleep(120)
