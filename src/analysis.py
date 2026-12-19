"""Monthly summaries of wave power."""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "wave_data.csv"
RESULTS_DIR = ROOT / "results"

POWER = "wave_power_kw_per_m"


def load_data(path=DATA_FILE):
    df = pd.read_csv(path, parse_dates=["time"])
    df["year"] = df["time"].dt.year
    df["month"] = df["time"].dt.month
    return df


def check_data(df):
    """Print date range and missing-data share per location."""
    summary = df.groupby("location").agg(
        first=("time", "min"),
        last=("time", "max"),
        rows=("time", "count"),
        missing_power=(POWER, lambda x: x.isna().mean()),
    )
    print(summary)


def monthly_summary(df):
    """Mean, spread and extremes of wave power for each location and month."""
    return (
        df.groupby(["location", "month"])[POWER]
        .agg(
            mean="mean",
            std="std",
            p10=lambda x: x.quantile(0.10),
            p90=lambda x: x.quantile(0.90),
            n="count",
        )
        .reset_index()
    )


def year_to_year_spread(df):
    """How much each month's average changes between years.

    A large std here means a single year is not a reliable picture.
    """
    per_year = (
        df.groupby(["location", "month", "year"])[POWER].mean().reset_index()
    )
    return (
        per_year.groupby(["location", "month"])[POWER]
        .agg(mean_of_years="mean", std_between_years="std")
        .reset_index()
    )


def run_analysis():
    df = load_data()
    check_data(df)

    monthly = monthly_summary(df)
    spread = year_to_year_spread(df)

    RESULTS_DIR.mkdir(exist_ok=True)
    monthly.round(3).to_csv(RESULTS_DIR / "monthly_wave_power.csv", index=False)
    spread.round(3).to_csv(RESULTS_DIR / "year_to_year_spread.csv", index=False)

    print(monthly.round(3))
    return monthly, spread


if __name__ == "__main__":
    run_analysis()