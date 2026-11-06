from pathlib import Path
import os
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "experiments/results"
LOGS = ROOT / "experiment-logs/extra-runs"
LOGS.mkdir(parents=True, exist_ok=True)

# Queue A: two additional samples for Figures 1 and 2.
# Queue B: two additional samples for Figure 3.
CONFIGS = {
    "A": [
        ("1_MRIS_heuristics", 1024, 7),
        ("2_MRIS_knapsack", 1024, 2),
        ("1_MRIS_heuristics", 512, 7),
        ("2_MRIS_knapsack", 512, 2),
        ("1_MRIS_heuristics", 256, 7),
        ("2_MRIS_knapsack", 256, 2),
        ("1_MRIS_heuristics", 128, 7),
        ("2_MRIS_knapsack", 128, 2),
    ],
    "B": [
        ("3_scheduler_benchmark_jobs", 512, 5),
        ("3_scheduler_benchmark_jobs", 256, 5),
        ("3_scheduler_benchmark_jobs", 128, 5),
    ],
}

def validate(path, expected_rows):
    if not path.exists() or path.stat().st_size == 0:
        return False
    import pyarrow.parquet as pq
    try:
        return pq.read_metadata(path).num_rows == expected_rows
    except Exception:
        return False

def run_queue(queue):
    if queue not in CONFIGS:
        raise ValueError("Use queue A or B")

    configs = CONFIGS[queue]
    done = LOGS / f"queue_{queue}.done"
    failed = LOGS / f"queue_{queue}.failed"
    done.unlink(missing_ok=True)
    failed.unlink(missing_ok=True)

    print(f"QUEUE {queue}: {len(configs) * 2} runs", flush=True)

    # Check every script's interface before starting any work.
    for name in sorted({c[0] for c in configs}):
        script = ROOT / "experiments" / f"{name}.py"
        if not script.exists():
            raise FileNotFoundError(script)
        help_result = subprocess.run(
            [sys.executable, str(script), "--help"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        help_text = help_result.stdout + help_result.stderr
        required = [
            "--downsample_factor",
            "--downsample_offset",
            "--run",
        ]
        missing = [flag for flag in required if flag not in help_text]
        if help_result.returncode or missing:
            raise RuntimeError(
                f"{name} doesn't accept expected options: {missing}\n"
                + help_text[-1200:]
            )

    total = len(configs) * 2
    completed = 0

    for name, factor, schedulers in configs:
        jobs = 4_096_000 // factor
        expected_rows = jobs * schedulers

        for run in (2, 3):
            offset = factor // 3 if run == 2 else 2 * factor // 3

            output = RESULTS / f"{name}_{factor}_{run}.parquet"
            logfile = LOGS / f"{name}_{factor}_{run}.log"

            if output.exists():
                if not validate(output, expected_rows):
                    raise RuntimeError(
                        f"Existing result is invalid; refusing to overwrite: {output}"
                    )
                print(f"SKIP validated: {output.name}", flush=True)
                completed += 1
                continue

            print(
                f"START {completed + 1}/{total}: "
                f"{name} {jobs:,} jobs "
                f"run={run} offset={offset}",
                flush=True,
            )
            start = time.monotonic()
            cmd = [
                sys.executable, "-u",
                str(ROOT / "experiments" / f"{name}.py"),
                "--downsample_factor", str(factor),
                "--downsample_offset", str(offset),
                "--run", str(run),
            ]

            env = os.environ.copy()
            env["PYTHONPATH"] = str(ROOT)

            with logfile.open("w") as log:
                proc = subprocess.run(
                    cmd, cwd=ROOT, env=env,
                    stdout=log, stderr=subprocess.STDOUT
                )

            if proc.returncode != 0:
                raise RuntimeError(
                    f"Exit {proc.returncode}: {name} factor={factor} "
                    f"run={run}\nSee {logfile}"
                )
            if not validate(output, expected_rows):
                raise RuntimeError(
                    f"Output missing or unexpected row count: {output}"
                )

            completed += 1
            elapsed = (time.monotonic() - start) / 60
            print(
                f"DONE {completed}/{total}: {output.name} "
                f"({elapsed:.1f} min)",
                flush=True,
            )

    done.write_text(time.ctime() + "\n")
    print(f"QUEUE {queue} COMPLETE", flush=True)

if __name__ == "__main__":
    queue = sys.argv[1].upper() if len(sys.argv) > 1 else ""
    try:
        run_queue(queue)
    except Exception as exc:
        (LOGS / f"queue_{queue}.failed").write_text(str(exc) + "\n")
        print(f"QUEUE {queue} FAILED: {exc}", file=sys.stderr, flush=True)
        sys.exit(1)
