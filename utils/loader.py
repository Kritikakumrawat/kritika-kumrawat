"""
loader.py
=========
Responsible for loading all input files from a data pack folder.

Guarantees:
- Returns clean Python data structures (lists of dicts, not raw strings).
- Validates expected columns are present; raises ValueError if not.
- Never modifies source files.
- Works with any data pack in the same format (generic paths, no hardcoding).
"""

import csv
import os
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

EXPECTED_DATA_COLS = {
    "timestamp_utc", "temp_c", "rh_pct", "pressure_hpa",
    "wind_kmh", "wind_dir_deg", "rain_mm", "ghi_wm2"
}

EXPECTED_STATION_COLS = {"station_id", "name", "lat", "lon", "elevation_m"}


def load_stations(pack_dir: str) -> list[dict]:
    """
    Load stations.csv from pack_dir.

    Returns a list of dicts, one per station, with keys:
    station_id, name, lat (float), lon (float), elevation_m (float),
    installed (str), logger_interval_min (int).

    Raises FileNotFoundError if stations.csv is missing.
    Raises ValueError if required columns are absent.
    """
    path = os.path.join(pack_dir, "stations.csv")
    if not os.path.isfile(path):
        raise FileNotFoundError(f"stations.csv not found in {pack_dir}")

    stations = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        cols = set(reader.fieldnames or [])
        missing = EXPECTED_STATION_COLS - cols
        if missing:
            raise ValueError(f"stations.csv missing columns: {missing}")
        for row in reader:
            stations.append({
                "station_id": row["station_id"].strip(),
                "name": row["name"].strip(),
                "lat": float(row["lat"]),
                "lon": float(row["lon"]),
                "elevation_m": float(row["elevation_m"]),
                "installed": row.get("installed", "").strip(),
                "logger_interval_min": int(row.get("logger_interval_min", 10)),
            })
    logger.info("Loaded %d stations from %s", len(stations), path)
    return stations


def load_station_data(pack_dir: str, station_id: str) -> list[dict]:
    """
    Load data/Sxx.csv for a given station_id.

    Returns a list of dicts with parsed fields:
    - timestamp_utc: datetime object
    - temp_c, rh_pct, pressure_hpa, wind_kmh, wind_dir_deg,
      rain_mm, ghi_wm2: float (None if missing/unparseable)

    Rows with an unparseable timestamp are skipped with a warning.
    """
    path = os.path.join(pack_dir, "data", f"{station_id}.csv")
    if not os.path.isfile(path):
        logger.warning("Data file not found: %s", path)
        return []

    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        cols = set(reader.fieldnames or [])
        missing = EXPECTED_DATA_COLS - cols
        if missing:
            raise ValueError(f"{station_id}.csv missing columns: {missing}")

        for i, row in enumerate(reader):
            ts_str = row["timestamp_utc"].strip()
            try:
                ts = datetime.strptime(ts_str, "%Y-%m-%d %H:%M")
            except ValueError:
                logger.warning(
                    "%s row %d: unparseable timestamp %r ? skipped", station_id, i + 2, ts_str
                )
                continue

            parsed = {"timestamp_utc": ts}
            for col in ["temp_c", "rh_pct", "pressure_hpa", "wind_kmh",
                        "wind_dir_deg", "rain_mm", "ghi_wm2"]:
                raw = row[col].strip()
                try:
                    parsed[col] = float(raw)
                except (ValueError, TypeError):
                    parsed[col] = None

            rows.append(parsed)

    logger.info("Loaded %d rows for %s", len(rows), station_id)
    return rows


def load_nmea(pack_dir: str, station_id: str) -> list[str]:
    """
    Load gps/Sxx.nmea for a given station_id.

    Returns a list of raw line strings (stripped).
    Returns empty list if file is absent (GPS is optional).
    """
    path = os.path.join(pack_dir, "gps", f"{station_id}.nmea")
    if not os.path.isfile(path):
        logger.warning("NMEA file not found: %s", path)
        return []

    lines = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            stripped = line.strip()
            if stripped:
                lines.append(stripped)
    logger.info("Loaded %d NMEA lines for %s", len(lines), station_id)
    return lines


def load_maintenance_log(pack_dir: str) -> str:
    """
    Load maintenance_log.md as a raw string.
    Returns empty string if not found.
    """
    path = os.path.join(pack_dir, "maintenance_log.md")
    if not os.path.isfile(path):
        logger.warning("maintenance_log.md not found in %s", pack_dir)
        return ""
    with open(path, encoding="utf-8") as f:
        return f.read()
