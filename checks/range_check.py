"""
range_check.py
==============
Detect readings that fall outside physically plausible bounds.

Each channel has hard limits defined in utils/thresholds.py.
Values outside these limits are sensor errors (error codes, hardware faults)
and should be excluded from any analysis.

Examples found in this dataset:
- S03 temp_c = -40.0 / +85.0  (DS18B20 error codes)
- S05 rh_pct > 100             (saturated sensor)
"""

import logging
from utils.thresholds import (
    TEMP_MIN_C, TEMP_MAX_C,
    RH_MIN_PCT, RH_MAX_PCT,
    PRESSURE_MIN_HPA, PRESSURE_MAX_HPA,
    WIND_MIN_KMH, WIND_MAX_KMH,
    WIND_DIR_MIN_DEG, WIND_DIR_MAX_DEG,
    RAIN_MIN_MM, RAIN_MAX_MM,
    GHI_MIN_WM2, GHI_MAX_WM2,
)

logger = logging.getLogger(__name__)

# Map each channel to its (min, max) physical bounds
CHANNEL_BOUNDS = {
    "temp_c":        (TEMP_MIN_C,       TEMP_MAX_C),
    "rh_pct":        (RH_MIN_PCT,       RH_MAX_PCT),
    "pressure_hpa":  (PRESSURE_MIN_HPA, PRESSURE_MAX_HPA),
    "wind_kmh":      (WIND_MIN_KMH,     WIND_MAX_KMH),
    "wind_dir_deg":  (WIND_DIR_MIN_DEG, WIND_DIR_MAX_DEG),
    "rain_mm":       (RAIN_MIN_MM,      RAIN_MAX_MM),
    "ghi_wm2":       (GHI_MIN_WM2,      GHI_MAX_WM2),
}


def check_ranges(station_id: str, rows: list[dict]) -> list[dict]:
    """
    Flag any row where a channel value falls outside its physical bounds.

    Groups consecutive out-of-range readings for the same channel into a
    single flag (start_utc / end_utc span).

    Returns
    -------
    List of flag dicts (may be empty).
    """
    # Placeholder ? implementation in Stage 4
    return []
