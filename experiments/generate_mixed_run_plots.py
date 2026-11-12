from pathlib import Path
from itertools import cycle
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import NullLocator
import scienceplots

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "experiments" / "results"
OUTPUT = ROOT / "reproduction-plots"
OUTPUT.mkdir(exist_ok=True)

plt.style.use(["science", "no-latex"])
plt.rcParams.update({
    "font.family": "serif",
    "font.size": 9,
    "savefig.dpi": 300,
})

FIGURES = [
    (
        "1_MRIS_heuristics",
        [1024, 512, 256, 128, 64],
        "1_MRIS_heuristics.png",
        "figure1_mixed_run_stats.csv",
    ),
    (
        "2_MRIS_knapsack",
        [1024, 512, 256, 128, 64],
        "2_MRIS_knapsack.png",
        "figure2_mixed_run_stats.csv",
    ),
    (
        "3_scheduler_benchmark_jobs",
        [512, 256, 128, 64, 32, 16],
        "3_scheduler_benchmark_jobs.png",
        "figure3_mixed_run_stats.csv",
    ),
]

LABELS = {
    "Tetris-instantaneous": "Tetris",
    "PQ-WSJF": "CA-PQ-WSJF",
    "OnlinePQ-WSJF": "PQ-WSJF",
}

LINESTYLES = [
    "-",
    ":",
    "--",
    "-.",
    (0, (5, 1)),
    (0, (3, 5, 1, 5)),
    (0, (3, 1, 1, 1)),
    (0, (3, 5, 1, 5, 1, 5)),
]

def process_figure(prefix, factors, image_name, csv_name):
    rows = []

    for factor in factors:
        jobs = 4_096_000 // factor

        for run in (1, 2, 3):
            path = RESULTS / f"{prefix}_{factor}_{run}.parquet"

            if not path.exists():
                if run == 1:
                    raise FileNotFoundError(path)
                continue

            df = pd.read_parquet(
                path, columns=["scheduler", "C", "w"]
            )

            df["weighted_completion"] = df["C"] * df["w"]

            values = (
                df.groupby("scheduler")["weighted_completion"]
                .mean()
            )

            for scheduler, awct in values.items():
                rows.append({
                    "scheduler": scheduler,
                    "jobs": jobs,
                    "factor": factor,
                    "run": run,
                    "awct": float(awct),
                })

            print(f"Loaded {path.name}", flush=True)
            del df

    raw = pd.DataFrame(rows)

    if raw.empty:
        raise RuntimeError(f"No results loaded for {prefix}")

    summary = (
        raw.groupby(["scheduler", "jobs"], as_index=False)
        .agg(
            mean_awct=("awct", "mean"),
            std_awct=("awct", "std"),
            num_runs=("awct", "count"),
        )
        .sort_values(["scheduler", "jobs"])
    )

    summary["std_awct"] = summary["std_awct"].fillna(0.0)
    summary.to_csv(OUTPUT / csv_name, index=False)

    fig, ax = plt.subplots(
        figsize=(6, 2.2 if prefix != "2_MRIS_knapsack" else 1.9),
        dpi=300,
    )

    styles = cycle(LINESTYLES)
    schedulers = list(raw["scheduler"].unique())
    expected_jobs = sorted(4_096_000 // f for f in factors)

    for scheduler in schedulers:
        subset = summary[
            summary["scheduler"] == scheduler
        ].sort_values("jobs")

        if subset["jobs"].tolist() != expected_jobs:
            raise RuntimeError(
                f"Incomplete workload coverage for {scheduler}"
            )

        x = subset["jobs"].to_numpy()
        mean = subset["mean_awct"].to_numpy()
        sd = subset["std_awct"].to_numpy()
        n = subset["num_runs"].to_numpy()

        label = (
            LABELS.get(scheduler, scheduler)
            if prefix == "3_scheduler_benchmark_jobs"
            else scheduler
        )

        line, = ax.plot(
            x, mean,
            label=label,
            linestyle=next(styles),
            linewidth=1.25,
        )

        repeated = n >= 2

        if repeated.any():
            ax.fill_between(
                x,
                mean - sd,
                mean + sd,
                where=repeated,
                color=line.get_color(),
                alpha=0.13,
            )

    ax.set_xscale("log")
    ax.set_xticks(expected_jobs)
    ax.set_xticklabels([f"{x:,}" for x in expected_jobs])
    ax.xaxis.set_minor_locator(NullLocator())

    ax.set_xlabel("Number of jobs released in 12.5 days")
    ax.set_ylabel("Average weighted\ncompletion time")
    ax.legend(prop={"size": 7}, handlelength=3)

    fig.savefig(
        OUTPUT / image_name,
        bbox_inches="tight",
        dpi=300,
    )
    plt.close(fig)

    print(f"\nSaved: {OUTPUT / image_name}")
    print(f"Saved: {OUTPUT / csv_name}")
    print(
        summary[
            ["scheduler", "jobs", "mean_awct",
             "std_awct", "num_runs"]
        ].to_string(index=False)
    )
    print()

for args in FIGURES:
    process_figure(*args)

print("ALL THREE UPDATED FIGURES GENERATED SUCCESSFULLY")
