import logging
from utils.thresholds import GPS_CLOCK_DRIFT_SECONDS, GPS_POSITION_OUTLIER_M
from utils.nmea_parser import haversine_distance_m

logger = logging.getLogger(__name__)


def check_gps_clock(station_id, nmea_records):
    # Stage 5 -- placeholder
    return []


def check_gps_position(station_id, nmea_records, install_lat, install_lon):
    # Stage 5 -- placeholder
    return []
