"""
solar_check.py
==============
Detect physically implausible GHI (global horizontal irradiance) readings.

Check: GHI > GHI_NIGHT_MAX_WM2 when solar elevation < GHI_NIGHT_SOLAR_ELEV_DEG.

If the sun is well below the horizon (below civil twilight), any GHI reading
above a small noise threshold is a sensor error or logger misconfiguration.

Note on this dataset:
S01 shows GHI > 0 at 00:00 UTC. Colorado is UTC-7 in March, so 00:00 UTC
is 17:00 local. Solar elevation at S01 at that time is around +10 degrees
(still above horizon in early March at 40 N latitude). These are NOT errors.
The solar_elevation_deg function is used to verify this per-row.
"""

import logging
from datetime import datetime
from utils.thresholds import GHI_NIGHT_SOLAR_ELEV_DEG, GHI_NIGHT_MAX_WM2
from utils.solar_position import solar_elevation_deg

logger = logging.getLogger(__name__)


def check_solar(station_id: str, rows: list[dict], lat: float, lon: float) -> list[dict]:
    """
    Flag GHI readings that are non-zero when the sun is well below the horizon.

    Parameters
    ----------
    station_id : e.g. "S01"
    rows       : list of parsed data dicts with 'timestamp_utc' (datetime) and 'ghi_wm2'
    lat        : station latitude (decimal degrees)
    lon        : station longitude (decimal degrees)

    Returns
    -------
    List of flag dicts (may be empty).
    """
    # Placeholder ? implementation in Stage 4
    return []
