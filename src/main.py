"""Run the full pipeline: download data, analyse, make figures.

Usage (from the repository root):
    python src/main.py              # analyse and plot using data already in data/
    python src/main.py --download   # download wave and weather data first
"""

import argparse

from analysis import run_analysis
from historical_data import OUTPUT_FILE as WAVE_FILE
from historical_data import fetch_all as fetch_waves
from hybrid import run_hybrid_analysis
from visualise import (
    plot_mix_variability,
    plot_seasonal_cycle,
    plot_seasonal_profiles,
    plot_within_month_spread,
)
from weather_data import OUTPUT_FILE as WEATHER_FILE
from weather_data import fetch_all as fetch_weather


def main(download=False):
    print("=" * 60)
    print("WAVES, SOLAR AND WIND: ANALYSIS PIPELINE")
    print("=" * 60)

    # Step 1: data
    if download or not (WAVE_FILE.exists() and WEATHER_FILE.exists()):
        print("\nSTEP 1: Downloading wave data (Copernicus Marine)...")
        waves = fetch_waves()
        if waves is None or waves.empty:
            raise RuntimeError(
                "No wave data was downloaded. "
                "Check your Copernicus login and connection."
            )

        print("\nSTEP 1b: Downloading solar and wind data (Open-Meteo)...")
        fetch_weather()
    else:
        print("\nSTEP 1: Using existing files in data/ "
              "(run with --download to refresh them).")

    # Step 2: wave statistics
    print("\nSTEP 2: Analysing wave power...")
    run_analysis()

    # Step 3: waves vs solar and wind
    print("\nSTEP 3: Comparing waves with solar and wind...")
    run_hybrid_analysis()

    # Step 4: figures
    print("\nSTEP 4: Generating figures...")
    plot_seasonal_cycle()
    plot_within_month_spread()
    plot_seasonal_profiles()
    plot_mix_variability()

    print("\n" + "=" * 60)
    print("PIPELINE COMPLETED")
    print("=" * 60)
    print("Check the results/ folder for tables and figures.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--download",
        action="store_true",
        help="download wave and weather data before analysing",
    )
    args = parser.parse_args()
    main(download=args.download)