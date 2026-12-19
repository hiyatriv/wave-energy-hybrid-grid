"""Do waves complement solar and wind? Daily analysis at each site."""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RESULTS_DIR = ROOT / "results"

WAVE_FILE = DATA_DIR / "wave_data.csv"
WEATHER_FILE = DATA_DIR / "weather_data.csv"

# Generic wind turbine power curve (an assumption): output rises with the cube
# of wind speed between cut-in and rated speed, is flat up to cut-out.
CUT_IN, RATED, CUT_OUT = 3.0, 12.0, 25.0  # m/s

SOURCES = ["wave", "solar", "wind"]

# Baseline supplies that waves are added to (shares of energy, each summing to 1).
# Solar-only and wind-only are included because one source can be poor at a site.
BASELINES = {
    "solar + wind": {"solar": 0.5, "wind": 0.5},
    "solar only": {"solar": 1.0},
    "wind only": {"wind": 1.0},
}


def wind_capacity_factor(speed):
    """Fraction of rated output (0 to 1) for each wind speed in m/s."""
    speed = pd.Series(speed, dtype=float)
    cf = pd.Series(0.0, index=speed.index)
    ramp = (speed >= CUT_IN) & (speed < RATED)
    cf[ramp] = (speed[ramp] ** 3 - CUT_IN ** 3) / (RATED ** 3 - CUT_IN ** 3)
    cf[(speed >= RATED) & (speed <= CUT_OUT)] = 1.0
    cf[speed.isna()] = np.nan
    return cf


def build_daily():
    """One row per location and day with a daily mean of each source."""
    waves = pd.read_csv(WAVE_FILE, parse_dates=["time"])
    weather = pd.read_csv(WEATHER_FILE, parse_dates=["time"])

    waves["wave"] = waves["wave_power_kw_per_m"]
    weather["solar"] = weather["solar_ghi_w_m2"] / 1000.0
    weather["wind"] = wind_capacity_factor(weather["wind_speed_100m_ms"])

    waves["date"] = waves["time"].dt.floor("D")
    weather["date"] = weather["time"].dt.floor("D")

    daily_wave = waves.groupby(["location", "date"])["wave"].mean()
    daily_weather = weather.groupby(["location", "date"])[["solar", "wind"]].mean()

    daily = pd.concat([daily_wave, daily_weather], axis=1, join="inner")
    daily = daily.reset_index()
    daily["month"] = daily["date"].dt.month
    return daily.dropna()


def check_daily(daily):
    summary = daily.groupby("location").agg(
        days=("date", "count"),
        first=("date", "min"),
        last=("date", "max"),
        mean_wave=("wave", "mean"),
        mean_solar=("solar", "mean"),
        mean_wind_cf=("wind", "mean"),
    )
    print(summary.round({"mean_wave": 3, "mean_solar": 3, "mean_wind_cf": 3}))


def seasonal_profiles(daily):
    """Monthly mean of each source, divided by its own overall mean (1 = average)."""
    out = []
    for location, d in daily.groupby("location"):
        monthly = d.groupby("month")[SOURCES].mean()
        normalised = monthly / d[SOURCES].mean()
        normalised.insert(0, "location", location)
        out.append(normalised.reset_index())
    return pd.concat(out, ignore_index=True)


def _pair_correlations(frame, method):
    c = frame[SOURCES].corr(method=method)
    return {
        "wave_vs_solar": c.loc["wave", "solar"],
        "wave_vs_wind": c.loc["wave", "wind"],
        "solar_vs_wind": c.loc["solar", "wind"],
    }


def correlations(daily, profiles):
    """Seasonal and day-to-day correlations between sources, per location.

    Seasonal: correlation of the 12 normalised monthly means (Pearson).
    Day-to-day: correlation of daily values after removing each calendar
    month's typical level and spread (Spearman), so the seasonal cycle
    cannot do the work.
    """
    anomalies = daily.copy()
    grouped = anomalies.groupby(["location", "month"])[SOURCES]
    anomalies[SOURCES] = (
        (anomalies[SOURCES] - grouped.transform("mean")) / grouped.transform("std")
    )

    rows = []
    for location in daily["location"].unique():
        seasonal = profiles[profiles["location"] == location]
        rows.append({
            "location": location,
            "timescale": "seasonal (12 monthly means)",
            **_pair_correlations(seasonal, "pearson"),
        })
        daily_anom = anomalies[anomalies["location"] == location]
        rows.append({
            "location": location,
            "timescale": "day-to-day (monthly anomalies)",
            **_pair_correlations(daily_anom, "spearman"),
        })
    return pd.DataFrame(rows)


def mix_variability(daily, shares=None):
    """Compare a baseline supply with supply that includes some waves.

    Each source is first scaled to an average of 1, so every mix delivers the
    same total energy. For each baseline and each wave share, that fraction of
    the energy comes from waves and the rest from the baseline.
    """
    if shares is None:
        shares = np.linspace(0, 1, 21)

    rows = []
    for location, d in daily.groupby("location"):
        scaled = d[SOURCES] / d[SOURCES].mean()

        for base_name, weights in BASELINES.items():
            base = sum(weight * scaled[source] for source, weight in weights.items())

            for share in shares:
                supply = (1 - share) * base + share * scaled["wave"]
                monthly = supply.groupby(d["month"]).mean()
                rows.append({
                    "location": location,
                    "baseline": base_name,
                    "wave_share": round(float(share), 2),
                    "daily_std": supply.std(),
                    "days_below_half": (supply < 0.5).mean(),
                    "p10": supply.quantile(0.10),
                    "weakest_month": monthly.min(),
                })
    return pd.DataFrame(rows)


def run_hybrid_analysis():
    daily = build_daily()
    check_daily(daily)

    profiles = seasonal_profiles(daily)
    corr = correlations(daily, profiles)
    mixes = mix_variability(daily)

    RESULTS_DIR.mkdir(exist_ok=True)
    profiles.round(3).to_csv(RESULTS_DIR / "seasonal_profiles.csv", index=False)
    corr.round(3).to_csv(RESULTS_DIR / "correlations.csv", index=False)
    mixes.round(4).to_csv(RESULTS_DIR / "mix_variability.csv", index=False)

    print("\nCorrelations between sources:")
    print(corr.round(2).to_string(index=False))

    print("\nAdding waves to each baseline (equal total energy):")
    for (location, base_name), m in mixes.groupby(["location", "baseline"]):
        none = m[m["wave_share"] == 0].iloc[0]
        best = m.loc[m["daily_std"].idxmin()]
        print(f"{location} | {base_name}: daily std {none['daily_std']:.3f} "
              f"with no waves, lowest {best['daily_std']:.3f} at "
              f"{best['wave_share']:.0%} waves; weakest month "
              f"{none['weakest_month']:.2f} -> {best['weakest_month']:.2f}")
    return daily, profiles, corr, mixes


if __name__ == "__main__":
    run_hybrid_analysis()