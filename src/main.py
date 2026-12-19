from data import get_wave_data
from model import estimate_daily_energy
import pandas as pd

results = []

locations = {
    "Cornwall UK": (50.1, -5.5),
}

for location, (lat, lon) in locations.items():
    df = get_wave_data(lat, lon)
    avg_power, total_energy = estimate_daily_energy(df)
    
    print(f"\n----- {location} -----")
    print(df[["time", "wave_height", "wave_period", "wave_power_kw"]])
    print(f"Average wave power: {avg_power} kW/m")
    print(f"Total energy: {total_energy} kWh/m")
    
    df["location"] = location
    df["avg_power_kw"] = avg_power
    df["total_energy_kwh"] = total_energy
    results.append(df)

all_data = pd.concat(results, ignore_index=True)

all_data.to_csv("wave_energy_historical_2025_2026.csv", index=False)
all_data.to_excel("wave_energy_historical_2025_2026.xlsx", index=False)

print("\nData saved to CSV and Excel!")
