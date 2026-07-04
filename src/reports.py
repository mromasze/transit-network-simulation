from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def _ensure_output_dir(output_dir: str | Path) -> Path:
    path = Path(output_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_summary_table(summary_rows: list[dict], output_dir: str | Path) -> Path:
    out = _ensure_output_dir(output_dir)
    df = pd.DataFrame(summary_rows)
    csv_path = out / "summary_table.csv"
    df.to_csv(csv_path, index=False)

    fig, ax = plt.subplots(figsize=(10, max(2, 0.45 * len(df) + 1)))
    ax.axis("off")
    table = ax.table(cellText=df.round(3).values, colLabels=df.columns, loc="center")
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1, 1.3)
    fig.tight_layout()
    png_path = out / "summary_table.png"
    fig.savefig(png_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return csv_path


def plot_step_timeseries(steps_df: pd.DataFrame, output_dir: str | Path, title: str = "Przebieg symulacji") -> Path | None:
    if steps_df.empty:
        return None
    out = _ensure_output_dir(output_dir)
    fig, axes = plt.subplots(2, 1, figsize=(10, 7), sharex=True)

    axes[0].plot(steps_df["step"], steps_df["waiting"], label="Oczekujący")
    axes[0].plot(steps_df["step"], steps_df["drt_busy"], label="Zajęte DRT")
    axes[0].plot(steps_df["step"], steps_df["main_line_load"], label="Obciążenie linii głównej")
    axes[0].set_ylabel("Liczba agentów")
    axes[0].legend()
    axes[0].grid(alpha=0.3)

    axes[1].plot(steps_df["step"], steps_df["arrived"], label="Ukończone podróże")
    axes[1].plot(steps_df["step"], steps_df["avg_t_total"], label="Średni T_total")
    axes[1].set_xlabel("Krok symulacji")
    axes[1].set_ylabel("Wartość")
    axes[1].legend()
    axes[1].grid(alpha=0.3)

    fig.suptitle(title)
    fig.tight_layout()
    path = out / "simulation_timeseries.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_arrival_distribution(arrivals_df: pd.DataFrame, output_dir: str | Path) -> Path | None:
    if arrivals_df.empty:
        return None
    out = _ensure_output_dir(output_dir)
    fig, axes = plt.subplots(1, 3, figsize=(12, 4))

    axes[0].hist(arrivals_df["t_total"], bins=12, color="#2a6fbb", edgecolor="white")
    axes[0].set_title("Rozkład T_total")
    axes[0].set_xlabel("T_total")

    axes[1].hist(arrivals_df["t_wait"], bins=12, color="#3a9d5d", edgecolor="white")
    axes[1].set_title("Czas oczekiwania")
    axes[1].set_xlabel("t_wait")

    axes[2].hist(arrivals_df["transfers"], bins=max(int(arrivals_df["transfers"].max()) + 1, 2), color="#c97b1d", edgecolor="white")
    axes[2].set_title("Liczba przesiadek")
    axes[2].set_xlabel("P")

    fig.tight_layout()
    path = out / "arrival_distributions.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_demand_comparison(demand_df: pd.DataFrame, output_dir: str | Path) -> Path | None:
    if demand_df.empty:
        return None
    out = _ensure_output_dir(output_dir)
    grouped = (
        demand_df.groupby("node", as_index=False)[["predicted_demand", "actual_demand"]]
        .mean()
        .sort_values("node")
    )

    x = grouped["node"].astype(str)
    width = 0.35
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar([i - width / 2 for i in range(len(grouped))], grouped["predicted_demand"], width=width, label="Predykcja (PyTorch)")
    ax.bar([i + width / 2 for i in range(len(grouped))], grouped["actual_demand"], width=width, label="Rzeczywiste spawn")
    ax.set_xticks(range(len(grouped)))
    ax.set_xticklabels(x)
    ax.set_xlabel("Węzeł przesiadkowy")
    ax.set_ylabel("Średni popyt")
    ax.set_title("Porównanie predykcji popytu z rzeczywistym obciążeniem")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    path = out / "demand_prediction_comparison.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def generate_report(model, experiment_name: str, output_dir: str | Path) -> dict:
    out = _ensure_output_dir(output_dir) / experiment_name
    out.mkdir(parents=True, exist_ok=True)

    steps_df = model.metrics.steps_dataframe()
    arrivals_df = model.metrics.arrivals_dataframe()
    demand_df = model.metrics.demand_comparison_dataframe()
    summary = model.metrics.summary()
    summary["experiment"] = experiment_name

    steps_df.to_csv(out / "steps.csv", index=False)
    arrivals_df.to_csv(out / "arrivals.csv", index=False)
    if not demand_df.empty:
        demand_df.to_csv(out / "demand_comparison.csv", index=False)

    plot_step_timeseries(steps_df, out, title=f"Symulacja: {experiment_name}")
    plot_arrival_distribution(arrivals_df, out)
    plot_demand_comparison(demand_df, out)

    return summary
