"""
gps_check.py
============
Validate GPS/NMEA data for each station.

Checks performed:
1. CLOCK DRIFT    ? GPS-derived time vs logger timestamp.
   If the NMEA sentence time differs from the logger-stamped time by more
   than GPS_CLOCK_DRIFT_SECONDS, the logger clock is drifting.
   This matters because all timestamps in the data file are from the logger clock.

2. POSITION OUTLIER ? GPS fix position vs install-sheet lat/lon.
   Normal GPS scatter for a stationary outdoor receiver is <30 m.
   A fix more than GPS_POSITION_OUTLIER_M from the install position may indicate:
   - Wrong station file being loaded
   - GPS receiver malfunction
   - Logger sending GPS sentences from a different device

Both checks use the parsed NMEA records from nmea_parser.py.
"""

import logging
from utils.thresholds import GPS_CLOCK_DRIFT_SECONDS, GPS_POSITION_OUTLIER_M
from utils.nmea_parser import haversine_distance_m

logger = logging.getLogger(__name__)


def check_gps_clock(station_id: str, nmea_records: list[dict]) -> list[dict]:
    """
    Flag periods where the GPS time and logger-stamped time diverge by more
    than GPS_CLOCK_DRIFT_SECONDS seconds.

    Parameters
    ----------
    station_id   : e.g. "S01"
    nmea_records : list of parsed NMEA dicts (from nmea_parser.parse_nmea_lines)
                   Each record must have 'logger_time' and 'gps_time'.
                   Only GPRMC records carry a date+time; GPGGA records are skipped.

    Returns
    -------
    List of flag dicts (may be empty).
    """
    # Placeholder ? implementation in Stage 5
    return []


def check_gps_position(station_id: str, nmea_records: list[dict],
                       install_lat: float, install_lon: float) -> list[dict]:
    """
    Flag GPS fixes that are more than GPS_POSITION_OUTLIER_M from the install position.

    Parameters
    ----------
    station_id   : e.g. "S01"
    nmea_records : list of parsed NMEA dicts (from nmea_parser.parse_nmea_lines)
    install_lat  : latitude from stations.csv
    install_lon  : longitude from stations.csv

    Returns
    -------
    List of flag dicts (may be empty).
    """
    # Placeholder ? implementation in Stage 5
    return []
