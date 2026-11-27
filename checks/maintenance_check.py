"""
maintenance_check.py
====================
Cross-reference maintenance log events with data anomalies.

The maintenance log contains volunteer notes about hardware changes.
Some of these create data quality issues that need to be flagged even if
the automated signal checks alone would not catch them (e.g. a rain gauge
that was physically blocked ? the values are in-range but wrong).

Maintenance events parsed from maintenance_log.md:
    2025-03-10  S05  RH stuck at 100 (confirmed sensor problem)
    2025-03-15  S04  Fence and radiation-shield post repainted white
                     (possible daytime temp bias from solar reflection)
    2025-03-21  S02  Pressure board swapped, not calibrated (~11 AM local)
    2025-03-24  S06  Battery flat, logger rebooted (clock may have reset)
    2025-03-26  S07  New anemometer fitted (different brand, unknown calibration)
    2025-04-02  S04  Rain gauge funnel blocked with leaves ? cleaned

This module adds flags for maintenance-window effects that the numeric
checks may miss or under-describe.
"""

import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# Hard-coded maintenance events extracted from maintenance_log.md.
# Format: (station_id, channel, start_utc_str, end_utc_str, issue, action, note)
# 'end_utc_str' is None for open-ended issues (persists to end of dataset).
MAINTENANCE_FLAGS = [
    (
        "S04", "temp_c",
        "2025-03-15 00:00", None,
        "radiation shield post repainted white; possible daytime temperature warm bias",
        "keep",
        "Maintenance log 2025-03-15: fence and shield post freshly painted white; "
        "white paint increases solar reflection onto shield ? monitor daytime temp vs neighbours."
    ),
    (
        "S04", "rain_mm",
        "2025-03-01 00:00", "2025-04-02 10:00",
        "rain gauge funnel blocked with leaves and debris",
        "exclude",
        "Maintenance log 2025-04-02: funnel cleared of leaves and bird nest; "
        "rain accumulation before this date is likely underreported."
    ),
    (
        "S07", "wind_kmh",
        "2025-03-26 00:00", None,
        "anemometer replaced with different brand; calibration unknown",
        "correct",
        "Maintenance log 2025-03-26: original anemometer cups cracked, replaced with "
        "different-brand unit from spares; wind readings after this date may have a "
        "systematic offset ? recalibration against a reference is needed."
    ),
]


def check_maintenance(station_id: str, rows: list[dict],
                      end_timestamp: datetime) -> list[dict]:
    """
    Return maintenance-window flags for the given station.

    Parameters
    ----------
    station_id    : e.g. "S04"
    rows          : list of parsed data dicts (used to get the actual end timestamp
                    of the dataset for open-ended flags)
    end_timestamp : last timestamp in the dataset (used to close open-ended flags)

    Returns
    -------
    List of flag dicts (may be empty).
    """
    # Placeholder ? implementation in Stage 5
    return []
