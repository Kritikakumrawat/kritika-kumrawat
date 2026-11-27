"""
spike_check.py
==============
Detect abrupt step-changes in sensor readings that indicate calibration
shifts, hardware swaps, or logger configuration changes.

This is different from a spike (single bad value that recovers):
- A SPIKE  : value jumps then immediately returns (1?2 intervals)
- A STEP   : value jumps and stays at the new level permanently or for a long run

Both are flagged, but with different issues and actions.

Examples found in this dataset:
- S02 pressure_hpa: +6.5 hPa step at 2025-03-21 17:20 (uncalibrated board swap)
- S07 wind_kmh:     mean drops ~85% after 2025-03-26 (new anemometer brand)
"""

import logging
from utils.thresholds import STEP_TEMP_C, STEP_PRESSURE_HPA, STEP_RH_PCT, STEP_PERSIST_MIN

logger = logging.getLogger(__name__)

STEP_THRESHOLDS = {
    "temp_c":       STEP_TEMP_C,
    "pressure_hpa": STEP_PRESSURE_HPA,
    "rh_pct":       STEP_RH_PCT,
}


def check_spikes(station_id: str, rows: list[dict]) -> list[dict]:
    """
    Flag single-interval spikes (value jumps then immediately recovers).

    Returns
    -------
    List of flag dicts (may be empty).
    """
    # Placeholder ? implementation in Stage 4
    return []


def check_step_changes(station_id: str, rows: list[dict]) -> list[dict]:
    """
    Flag persistent step-changes in a channel.

    A step-change is defined as: the inter-interval delta exceeds the threshold
    for the channel, AND the new level persists for at least STEP_PERSIST_MIN intervals.

    Returns the flag starting at the step and ending at the last row in the file
    (since the offset is permanent until the hardware is fixed/calibrated).

    Returns
    -------
    List of flag dicts (may be empty).
    """
    # Placeholder ? implementation in Stage 4
    return []
