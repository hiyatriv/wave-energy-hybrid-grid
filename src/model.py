"""Wave power calculations."""

# Copernicus wave data is 3-hourly snapshots, so each row stands for 3 hours.
TIMESTEP_HOURS = 3

# rho * g^2 / (64 * pi) for seawater. Gives kW per metre of wave front
# when height is in metres and period is in seconds.
POWER_COEFFICIENT = 0.49


def calculate_historical_power(df):
    """Add wave power (kW/m) and energy per time step (kWh/m) to the table.

    Needs 'wave_height' (m) and 'wave_period' (s). Missing values stay missing.
    """
    df = df.copy()
    df["wave_power_kw_per_m"] = (
        POWER_COEFFICIENT * df["wave_height"] ** 2 * df["wave_period"]
    )
    df["energy_kwh_per_m"] = df["wave_power_kw_per_m"] * TIMESTEP_HOURS
    return df