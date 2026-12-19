"""Figures for the README. Run analysis.py and hybrid.py first."""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "results"

MONTH_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

SOURCE_LABELS = {"wave": "Waves", "solar": "Solar", "wind": "Wind"}


def _style_axis(ax, title):
    ax.set_xticks(range(1, 13))
    ax.set_xticklabels(MONTH_LABELS)
    ax.set_ylabel("Wave power (kW per metre of wave front)")
    ax.set_title(title)
    ax.set_ylim(bottom=0)
    ax.grid(True, alpha=0.3)
    ax.legend()


def plot_seasonal_cycle():
    """10-year monthly mean wave power with year-to-year spread."""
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
    """How stormy each month is (p10 to p90 of 3-hourly readings)."""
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


def plot_seasonal_profiles():
    """Each source's monthly mean, scaled so that 1 = its own yearly average."""
    profiles = pd.read_csv(RESULTS_DIR / "seasonal_profiles.csv")
    locations = list(profiles["location"].unique())  
    top = profiles[list(SOURCE_LABELS)].max().max() * 1.05

    fig, axes = plt.subplots(1, len(locations), figsize=(14, 5.5), sharey=True)
    for ax, location in zip(axes, locations):
        data = profiles[profiles["location"] == location].sort_values("month")
        for source, label in SOURCE_LABELS.items():
            ax.plot(data["month"], data[source], marker="o", label=label)
        ax.axhline(1, color="grey", linewidth=1, linestyle="--")
        ax.set_xticks(range(1, 13))
        ax.set_xticklabels(MONTH_LABELS)
        ax.set_title(location)
        ax.set_ylim(0, top)
        ax.grid(True, alpha=0.3)
        ax.legend()

    axes[0].set_ylabel("Monthly mean / yearly mean (1 = average)")
    fig.suptitle("Seasonal cycle of waves, solar and wind, 2015-2024")
    fig.tight_layout()
    out = RESULTS_DIR / "seasonal_profiles.png"
    fig.savefig(out, dpi=200)
    print(f"Saved {out}")


def plot_mix_variability():
    """Does replacing some of a baseline supply with wave energy reduce swings?"""
    mixes = pd.read_csv(RESULTS_DIR / "mix_variability.csv")
    locations = list(mixes["location"].unique())

    fig, axes = plt.subplots(2, len(locations), figsize=(14, 8), sharex=True)
    metrics = [
        ("daily_std", "Day-to-day variability (std of daily supply)"),
        ("weakest_month", "Weakest month (monthly mean supply, 1 = average)"),
    ]
    for col, location in enumerate(locations):
        for row, (metric, label) in enumerate(metrics):
            ax = axes[row][col]
            for baseline, data in mixes[mixes["location"] == location].groupby("baseline"):
                data = data.sort_values("wave_share")
                ax.plot(data["wave_share"] * 100, data[metric], marker="o",
                        markersize=3, label=baseline)
            ax.set_ylabel(label)
            ax.grid(True, alpha=0.3)
            if row == 0:
                ax.set_title(location)
                ax.legend(title="baseline supply")
            if row == len(metrics) - 1:
                ax.set_xlabel("Share of energy from waves (%); the rest is the baseline")

    fig.suptitle("Effect of replacing part of a baseline supply with wave energy "
                 "(equal total energy)")
    fig.tight_layout()
    out = RESULTS_DIR / "mix_variability.png"
    fig.savefig(out, dpi=200)
    print(f"Saved {out}")


if __name__ == "__main__":
    plot_seasonal_cycle()
    plot_within_month_spread()
    plot_seasonal_profiles()
    plot_mix_variability()