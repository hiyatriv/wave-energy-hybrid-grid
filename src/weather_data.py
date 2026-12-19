"""Download hourly solar radiation and 100 m wind speed from Open-Meteo (ERA5)."""

import time
from pathlib import Path

import pandas as pd
import requests

URL = "https://archive-api.open-meteo.com/v1/archive"

# Same coordinates as the grid points actually used for the wave data.
LOCATIONS = {
    "Cornwall UK": (50.0, -5.6),
    "Kerala India": (8.4, 76.8),
}

# Test with ONE year first, then change FIRST_YEAR to 2015.
FIRST_YEAR = 2015
LAST_YEAR = 2024

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
OUTPUT_FILE = DATA_DIR / "weather_data.csv"


def get_year(latitude, longitude, year):
    """Download one year of hourly data for one point."""
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": f"{year}-01-01",
        "end_date": f"{year}-12-31",
        "hourly": "shortwave_radiation,wind_speed_100m",
        "wind_speed_unit": "ms",
        "models": "era5",
        "cell_selection": "sea",
        "timezone": "GMT",
    }

    for attempt in range(3):
        response = requests.get(URL, params=params, timeout=60)
        if response.status_code == 200:
            break
        print(f"  attempt {attempt + 1} failed ({response.status_code}): "
              f"{response.text[:200]}")
        time.sleep(10 * (attempt + 1))
    else:
        response.raise_for_status()

    data = response.json()
    hourly = data["hourly"]
    df = pd.DataFrame({
        "time": pd.to_datetime(hourly["time"]),
        "solar_ghi_w_m2": hourly["shortwave_radiation"],
        "wind_speed_100m_ms": hourly["wind_speed_100m"],
    })
    # The API reports the centre of the grid cell it actually used.
    df["weather_grid_latitude"] = data["latitude"]
    df["weather_grid_longitude"] = data["longitude"]
    return df


def fetch_all(first_year=FIRST_YEAR, last_year=LAST_YEAR, output_file=OUTPUT_FILE):
    """Download every location and year, combine, and save to one CSV."""
    frames = []

    for name, (lat, lon) in LOCATIONS.items():
        print(f"\nFetching {name}...")
        for year in range(first_year, last_year + 1):
            print(f"  {year}")
            df = get_year(lat, lon, year)
            df["location"] = name
            frames.append(df)
            time.sleep(1)  # be polite to the free service

    combined = pd.concat(frames, ignore_index=True)
    output_file.parent.mkdir(exist_ok=True)
    combined.to_csv(output_file, index=False)

    print(f"\nSaved {len(combined)} rows to {output_file}")
    summary = combined.groupby("location").agg(
        rows=("time", "count"),
        first=("time", "min"),
        last=("time", "max"),
        missing_solar=("solar_ghi_w_m2", lambda x: x.isna().mean()),
        missing_wind=("wind_speed_100m_ms", lambda x: x.isna().mean()),
        mean_solar_w_m2=("solar_ghi_w_m2", "mean"),
        mean_wind_ms=("wind_speed_100m_ms", "mean"),
        grid_lat=("weather_grid_latitude", "first"),
        grid_lon=("weather_grid_longitude", "first"),
    )
    print(summary.round(2).T)
    return combined


if __name__ == "__main__":
    fetch_all()