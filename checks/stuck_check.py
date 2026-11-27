"""
stuck_check.py
==============
Detect stuck (frozen) sensors ? channels that report the same value
for an implausibly long run of consecutive readings.

A stuck sensor often means the sensor element has failed and the logger
is outputting the last-known or default value repeatedly.

Channels exempt from zero-stuck detection (legitimately zero for long periods):
- rain_mm   : no rain for days is normal
- wind_kmh  : calm conditions are real (but we still flag very long exact zeros
              where the value never fluctuates even slightly)

The key distinction from normal flat periods:
- Real calm wind still shows small fluctuations (0.1, 0.0, 0.2...)
- A stuck sensor shows the EXACT SAME value repeatedly

Example found in this dataset:
- S05 rh_pct stuck at 100 (and rising above) for days ? also caught by range_check,
  but stuck_check catches the onset before it exceeds 100.
"""

import logging
from utils.thresholds import STUCK_MIN_RUNS, STUCK_ALLOW_ZERO

logger = logging.getLogger(__name__)

CHANNELS_TO_CHECK = [
    "temp_c", "rh_pct", "pressure_hpa", "wind_kmh", "ghi_wm2"
]


def check_stuck(station_id: str, rows: list[dict]) -> list[dict]:
    """
    Flag channels where the identical value repeats for >= STUCK_MIN_RUNS intervals.

    Zero-valued runs for channels in STUCK_ALLOW_ZERO are not flagged
    (rain=0 and wind=0 are normal).

    Returns
    -------
    List of flag dicts (may be empty).
    """
    # Placeholder ? implementation in Stage 4
    return []
