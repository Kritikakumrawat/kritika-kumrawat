"""
solar_position.py
=================
Compute the solar elevation angle for a given location and UTC time.

Used to determine whether the sun is above or below the horizon,
so we can check whether GHI > 0 at night is physically plausible.

Algorithm: Spencer (1971) / Iqbal (1983) approximation.
Accurate to ?0.5 degrees, sufficient for a civil-twilight threshold check.
No external dependencies ? pure Python math.
"""

import math
from datetime import datetime


def solar_elevation_deg(lat_deg: float, lon_deg: float, utc_time: datetime) -> float:
    """
    Return the solar elevation angle in degrees for the given location and UTC time.

    Positive = sun above horizon.
    Negative = sun below horizon.

    Parameters
    ----------
    lat_deg  : station latitude in decimal degrees (positive = North)
    lon_deg  : station longitude in decimal degrees (negative = West)
    utc_time : UTC datetime (timezone-naive)

    Returns
    -------
    Solar elevation angle in degrees.
    """
    # Day of year
    doy = utc_time.timetuple().tm_yday

    # Fractional year (radians)
    B = 2 * math.pi * (doy - 1) / 365.0

    # Equation of time (minutes) ? Spencer (1971)
    eot = 229.18 * (
        0.000075
        + 0.001868 * math.cos(B)
        - 0.032077 * math.sin(B)
        - 0.014615 * math.cos(2 * B)
        - 0.04089  * math.sin(2 * B)
    )

    # Solar declination (radians)
    decl = (
        0.006918
        - 0.399912 * math.cos(B)
        + 0.070257 * math.sin(B)
        - 0.006758 * math.cos(2 * B)
        + 0.000907 * math.sin(2 * B)
        - 0.002697 * math.cos(3 * B)
        + 0.00148  * math.sin(3 * B)
    )

    # Time offset in minutes (longitude + equation of time)
    # lon_deg is negative for West; standard time offset from UTC in minutes
    time_offset_min = eot + 4.0 * lon_deg  # 4 min per degree

    # True solar time (minutes from midnight UTC)
    utc_minutes = utc_time.hour * 60 + utc_time.minute + utc_time.second / 60.0
    tst = utc_minutes + time_offset_min  # true solar time in minutes

    # Hour angle (degrees); 0 at solar noon, negative in morning
    hour_angle_deg = tst / 4.0 - 180.0

    # Convert angles to radians
    lat_rad        = math.radians(lat_deg)
    hour_angle_rad = math.radians(hour_angle_deg)

    # Solar elevation (radians)
    sin_elev = (
        math.sin(lat_rad) * math.sin(decl)
        + math.cos(lat_rad) * math.cos(decl) * math.cos(hour_angle_rad)
    )
    # Clamp to [-1, 1] to avoid domain errors from floating-point rounding
    sin_elev = max(-1.0, min(1.0, sin_elev))

    elevation_deg = math.degrees(math.asin(sin_elev))
    return elevation_deg


def solar_noon_utc(lat_deg: float, lon_deg: float, utc_date: datetime) -> float:
    """
    Return the UTC hour (fractional) of solar noon for the given location and date.
    Useful for DECISIONS.md question 05.

    Example: solar_noon_utc(39.754, -105.146, datetime(2025, 3, 20))
    """
    doy = utc_date.timetuple().tm_yday
    B   = 2 * math.pi * (doy - 1) / 365.0

    eot = 229.18 * (
        0.000075
        + 0.001868 * math.cos(B)
        - 0.032077 * math.sin(B)
        - 0.014615 * math.cos(2 * B)
        - 0.04089  * math.sin(2 * B)
    )

    # Solar noon in minutes from midnight UTC
    # Noon in true solar time = 720 min (12:00)
    # 720 = utc_minutes + eot + 4 * lon_deg
    # utc_minutes = 720 - eot - 4 * lon_deg
    utc_minutes = 720.0 - eot - 4.0 * lon_deg
    return utc_minutes / 60.0  # return as fractional hours


if __name__ == "__main__":
    # Quick self-test: print solar elevation every hour for S04 on 2025-03-20
    lat, lon = 39.754, -105.146
    from datetime import timedelta
    base = datetime(2025, 3, 20, 0, 0)
    print("Solar elevation at S04 (Foothills Community Garden) on 2025-03-20:")
    for h in range(24):
        t = base.replace(hour=h)
        elev = solar_elevation_deg(lat, lon, t)
        marker = " <-- NOON" if abs(elev - max(
            solar_elevation_deg(lat, lon, base.replace(hour=hh)) for hh in range(24)
        )) < 1.0 else ""
        print(f"  {t.strftime('%H:%M')} UTC  elevation={elev:+.1f} deg{marker}")

    noon = solar_noon_utc(lat, lon, base)
    print(f"\nComputed solar noon: {noon:.4f} UTC hours = {int(noon):02d}:{int((noon % 1)*60):02d} UTC")
