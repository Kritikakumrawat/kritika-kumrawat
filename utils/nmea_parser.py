"""
nmea_parser.py
==============
Parse NMEA 0183 sentences from the GPS log files.

The log format is:
    logger_timestamp,NMEA_sentence
e.g.:
    2025-03-01 00:00:01,$GPRMC,000000.00,A,3953.6752,N,10533.8904,W,0.0,0.0,010325,,,A*42

Supported sentences:
- $GPRMC  ? position, speed, date/time, fix status
- $GPGGA  ? position, altitude, fix quality, satellites

Returns structured dicts. Invalid / incomplete sentences are skipped with a warning.
"""

import logging
import math
from datetime import datetime, date

logger = logging.getLogger(__name__)


def _nmea_coord_to_decimal(value: str, hemisphere: str) -> float | None:
    """
    Convert NMEA coordinate (DDDMM.MMMM) + hemisphere letter to decimal degrees.
    Returns None if input is empty or unparseable.
    """
    if not value or not hemisphere:
        return None
    try:
        raw = float(value)
    except ValueError:
        return None

    degrees = int(raw / 100)
    minutes = raw - degrees * 100
    decimal = degrees + minutes / 60.0

    if hemisphere in ("S", "W"):
        decimal = -decimal
    return decimal


def parse_gprmc(fields: list[str]) -> dict | None:
    """
    Parse a $GPRMC sentence (fields already split, leading '$GPRMC' removed).

    Returns dict with keys:
        gps_time (datetime), lat (float), lon (float),
        speed_kmh (float), fix_valid (bool)
    Returns None if the sentence is invalid or the fix is void.
    """
    # $GPRMC: time, status, lat, N/S, lon, E/W, speed(knots), track, date, ...
    if len(fields) < 9:
        return None

    time_str = fields[0]    # HHMMSS.SS
    status   = fields[1]    # A=active/valid, V=void
    lat_raw  = fields[2]
    lat_hem  = fields[3]
    lon_raw  = fields[4]
    lon_hem  = fields[5]
    speed_kn = fields[6]
    date_str = fields[8]    # DDMMYY

    if status != "A":
        return None  # void fix ? no usable position

    try:
        time_part = datetime.strptime(time_str[:6], "%H%M%S").time()
        date_part = datetime.strptime(date_str, "%d%m%y").date()
        gps_time  = datetime.combine(date_part, time_part)
    except ValueError:
        return None

    lat = _nmea_coord_to_decimal(lat_raw, lat_hem)
    lon = _nmea_coord_to_decimal(lon_raw, lon_hem)
    if lat is None or lon is None:
        return None

    try:
        speed_kmh = float(speed_kn) * 1.852  # knots to km/h
    except ValueError:
        speed_kmh = 0.0

    return {
        "gps_time": gps_time,
        "lat": lat,
        "lon": lon,
        "speed_kmh": speed_kmh,
        "fix_valid": True,
    }


def parse_gpgga(fields: list[str]) -> dict | None:
    """
    Parse a $GPGGA sentence (fields already split, leading '$GPGGA' removed).

    Returns dict with keys:
        lat (float), lon (float), altitude_m (float),
        fix_quality (int), num_satellites (int)
    Returns None if fix quality is 0 (no fix).
    """
    # $GPGGA: time, lat, N/S, lon, E/W, fix_quality, num_sats, hdop, alt, M, ...
    if len(fields) < 9:
        return None

    lat_raw   = fields[1]
    lat_hem   = fields[2]
    lon_raw   = fields[3]
    lon_hem   = fields[4]
    fix_qual  = fields[5]
    num_sats  = fields[6]
    alt_raw   = fields[8]

    try:
        fix_q = int(fix_qual)
    except ValueError:
        fix_q = 0

    if fix_q == 0:
        return None  # no GPS fix

    lat = _nmea_coord_to_decimal(lat_raw, lat_hem)
    lon = _nmea_coord_to_decimal(lon_raw, lon_hem)
    if lat is None or lon is None:
        return None

    try:
        alt = float(alt_raw)
    except ValueError:
        alt = None

    try:
        sats = int(num_sats)
    except ValueError:
        sats = 0

    return {
        "lat": lat,
        "lon": lon,
        "altitude_m": alt,
        "fix_quality": fix_q,
        "num_satellites": sats,
    }


def parse_nmea_lines(lines: list[str]) -> list[dict]:
    """
    Parse a list of raw NMEA log lines into structured fix records.

    Each line format: "logger_timestamp,NMEA_sentence"
    e.g. "2025-03-01 00:00:01,$GPRMC,..."

    Returns a list of dicts, each containing:
        logger_time (datetime), sentence_type (str),
        and all fields from parse_gprmc or parse_gpgga.
    Invalid or unsupported lines are silently skipped.
    """
    results = []
    for raw_line in lines:
        # Split on first comma only to separate logger timestamp from NMEA sentence
        parts = raw_line.split(",", 1)
        if len(parts) < 2:
            continue

        logger_ts_str = parts[0].strip()
        nmea_sentence = parts[1].strip()

        # Parse logger timestamp
        try:
            logger_time = datetime.strptime(logger_ts_str, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            logger.debug("Unparseable logger timestamp: %r", logger_ts_str)
            continue

        # Split NMEA sentence into fields
        nmea_fields = nmea_sentence.split(",")
        sentence_type = nmea_fields[0].upper()

        if sentence_type == "$GPRMC":
            parsed = parse_gprmc(nmea_fields[1:])
            if parsed:
                parsed["logger_time"] = logger_time
                parsed["sentence_type"] = "GPRMC"
                results.append(parsed)

        elif sentence_type == "$GPGGA":
            parsed = parse_gpgga(nmea_fields[1:])
            if parsed:
                parsed["logger_time"] = logger_time
                parsed["sentence_type"] = "GPGGA"
                results.append(parsed)

    logger.debug("Parsed %d valid NMEA fixes from %d lines", len(results), len(lines))
    return results


def haversine_distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Compute great-circle distance in metres between two lat/lon points.
    Uses the Haversine formula.
    """
    R = 6_371_000.0  # Earth radius in metres
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)

    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c
