"""Download wave data from Copernicus Marine and calculate wave power."""

from pathlib import Path

import copernicusmarine
import numpy as np
import pandas as pd

from model import calculate_historical_power

DATASET_ID = "cmems_mod_glo_wav_my_0.2deg_PT3H-i"

# VTM02 is the mean zero-crossing period, which is shorter than the energy
# period the power formula wants, so power is probably underestimated.
# If the dataset also offers "VTM10", switch to it.
PERIOD_VARIABLE = "VTM02"

# Test with ONE year first (e.g. 2024), then widen. Long ranges are slow.
START = "2015-01-01T00:00:00"
END = "2024-12-31T21:00:00"

SEARCH_RADIUS_DEG = 1.0

LOCATIONS = {
    "Cornwall UK": (50.1, -5.5),
    "Kerala India": (8.5, 76.9),
}

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
OUTPUT_FILE = DATA_DIR / "wave_data.csv"


def find_nearest_ocean_point(ds, latitude, longitude):
    """Return (lat_index, lon_index) of the closest grid cell that has wave data."""
    first_step = ds["VHM0"].isel(time=0).values
    lat_grid, lon_grid = np.meshgrid(
        ds.latitude.values, ds.longitude.values, indexing="ij"
    )
    distance = (lat_grid - latitude) ** 2 + (lon_grid - longitude) ** 2
    distance = np.where(np.isfinite(first_step), distance, np.inf)

    if np.isinf(distance).all():
        raise ValueError("No valid wave-data grid points found nearby")

    return np.unravel_index(np.argmin(distance), distance.shape)


def get_historical_wave_data(latitude, longitude, location_name, start, end):
    print(f"Opening Copernicus dataset for {location_name}...")

    ds = copernicusmarine.open_dataset(
        dataset_id=DATASET_ID,
        variables=["VHM0", PERIOD_VARIABLE, "VMDR"],
        minimum_latitude=latitude - SEARCH_RADIUS_DEG,
        maximum_latitude=latitude + SEARCH_RADIUS_DEG,
        minimum_longitude=longitude - SEARCH_RADIUS_DEG,
        maximum_longitude=longitude + SEARCH_RADIUS_DEG,
        start_datetime=start,
        end_datetime=end,
    )

    lat_index, lon_index = find_nearest_ocean_point(ds, latitude, longitude)
    ds = ds.isel(latitude=lat_index, longitude=lon_index)

    grid_lat = float(ds.latitude)
    grid_lon = float(ds.longitude)
    print(f"{location_name}: using grid point lat={grid_lat}, lon={grid_lon}")

    df = ds.to_dataframe().reset_index()
    df.columns = [str(col) for col in df.columns]
    df = df.rename(columns={
        "VHM0": "wave_height",
        PERIOD_VARIABLE: "wave_period",
        "VMDR": "wave_direction",
    })
    df = df.drop(columns=["latitude", "longitude"], errors="ignore")

    df["location"] = location_name
    df["grid_latitude"] = grid_lat
    df["grid_longitude"] = grid_lon

    missing = df["wave_height"].isna().mean()
    print(f"{location_name}: {len(df)} rows, {missing:.1%} missing wave height")

    return calculate_historical_power(df)


def fetch_all(start=START, end=END, output_file=OUTPUT_FILE):
    """Download every location, combine, and save to one CSV."""
    frames = []

    for name, (lat, lon) in LOCATIONS.items():
        print("\n" + "=" * 60)
        print(f"Fetching {name}...")
        try:
            frames.append(get_historical_wave_data(lat, lon, name, start, end))
        except Exception as error:
            print(f"ERROR fetching {name}: {error}")

    if not frames:
        print("No data was downloaded.")
        return None

    combined = pd.concat(frames, ignore_index=True)
    output_file.parent.mkdir(exist_ok=True)
    combined.to_csv(output_file, index=False)

    print(f"\nSaved {len(combined)} rows to {output_file}")
    print(combined["location"].value_counts())
    return combined


if __name__ == "__main__":
    fetch_all()