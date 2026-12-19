"""Figures for the README. Run analysis.py first."""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "results"

MONTH_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _style_axis(ax, title):
    ax.set_xticks(range(1, 13))
    ax.set_xticklabels(MONTH_LABELS)
    ax.set_ylabel("Wave power (kW per metre of wave front)")
    ax.set_title(title)
    ax.set_ylim(bottom=0)
    ax.grid(True, alpha=0.3)
    ax.legend()


def plot_seasonal_cycle():
    """Main README figure: 10-year monthly mean with year-to-year spread."""
    spread = pd.read_csv(RESULTS_DIR / "year_to_year_spread.csv")

    fig, ax = plt.subplots(figsize=(10, 6))
    for location, data in spread.groupby("location"):
        data = data.sort_values("month")
        mean = data["mean_of_years"]
        std = data["std_between_years"]
        (line,) = ax.plot(data["month"], mean, marker="o", label=location)
        ax.fill_between(
            data["month"], (mean - std).clip(lower=0), mean + std,
            alpha=0.2, color=line.get_color(),
        )

    _style_axis(
        ax,
        "Seasonal wave power, 2015-2024\n"
        "line = 10-year mean, band = +/-1 std between years",
    )
    fig.tight_layout()
    out = RESULTS_DIR / "seasonal_wave_power.png"
    fig.savefig(out, dpi=200)
    print(f"Saved {out}")


def plot_within_month_spread():
    """Optional: how stormy each month is (p10 to p90 of 3-hourly readings)."""
    monthly = pd.read_csv(RESULTS_DIR / "monthly_wave_power.csv")
    locations = list(monthly["location"].unique())

    fig, axes = plt.subplots(1, len(locations), figsize=(14, 5.5), sharey=True)
    for ax, location in zip(axes, locations):
        data = monthly[monthly["location"] == location].sort_values("month")
        ax.plot(data["month"], data["mean"], marker="o", label="mean")
        ax.fill_between(
            data["month"], data["p10"], data["p90"],
            alpha=0.2, label="10th to 90th percentile",
        )
        ax.set_xticks(range(1, 13))
        ax.set_xticklabels(MONTH_LABELS)
        ax.set_title(location)
        ax.set_ylim(bottom=0)
        ax.grid(True, alpha=0.3)
        ax.legend(loc="upper center")

    axes[0].set_ylabel("Wave power (kW per metre of wave front)")
    fig.suptitle("Variability within each month, 2015-2024 (same y-axis on both panels)")
    fig.tight_layout()
    out = RESULTS_DIR / "within_month_spread.png"
    fig.savefig(out, dpi=200)
    print(f"Saved {out}")
  


if __name__ == "__main__":
    plot_seasonal_cycle()
    plot_within_month_spread()