"""
gap_check.py
============
Detect missing and duplicate timestamps in station data.

Checks performed:
1. GAP       ? consecutive timestamps more than 1 interval apart
2. DUPLICATE ? the same timestamp appears more than once

A gap means data was not recorded (power loss, comms failure, etc.).
Duplicates indicate a logger clock reset that caused rows to be re-logged.

Both gap and duplicate rows should be excluded from climate summaries.
"""

import logging
from datetime import datetime, timedelta
from utils.thresholds import GAP_THRESHOLD_MIN

logger = logging.getLogger(__name__)


def check_gaps(station_id: str, rows: list[dict], interval_min: int = 10) -> list[dict]:
    """
    Find time gaps larger than GAP_THRESHOLD_MIN in the station data.

    Parameters
    ----------
    station_id   : e.g. "S08"
    rows         : list of parsed data dicts (must have 'timestamp_utc' as datetime)
    interval_min : expected logging interval in minutes (default 10)

    Returns
    -------
    List of flag dicts (may be empty).
    Each flag: station_id, channel, start_utc, end_utc, issue, action, note
    """
    # Placeholder ? implementation in Stage 4
    return []


def check_duplicates(station_id: str, rows: list[dict]) -> list[dict]:
    """
    Find duplicate timestamps in the station data.

    When a logger reboots and replays rows it has already sent, the same
    timestamp appears twice with different values. Both copies are suspect;
    we flag the entire duplicate block.

    Returns
    -------
    List of flag dicts (may be empty).
    """
    # Placeholder ? implementation in Stage 4
    return []
