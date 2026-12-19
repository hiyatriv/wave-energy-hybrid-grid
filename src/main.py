
"""Run the complete historical wave-energy research pipeline."""

from historical_data import fetch_all
from analysis import run_analysis
from visualise import plot_seasonal_cycle, plot_within_month_spread


def main():
    print("=" * 60)
    print("WAVE ENERGY HYBRID GRID RESEARCH")
    print("=" * 60)

    # Step 1: Download historical Copernicus wave data
    print("\nSTEP 1: Downloading historical data...")
    df = fetch_all()

    if df is None or df.empty:
        raise RuntimeError(
            "No historical data was downloaded. "
            "Check the data connection and dataset availability."
        )

    print(f"\nSuccessfully downloaded {len(df)} observations.")

    # Step 2: Analyse the data
    print("\nSTEP 2: Analysing wave power...")
    monthly, spread = run_analysis()

    # Step 3: Generate figures
    print("\nSTEP 3: Generating visualisations...")
    plot_seasonal_cycle()
    plot_within_month_spread()

    print("\n" + "=" * 60)
    print("RESEARCH PIPELINE COMPLETED")
    print("=" * 60)
    print("Check the results/ folder for CSV files and figures.")


if __name__ == "__main__":
    main()
