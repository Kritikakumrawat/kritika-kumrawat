import logging
from datetime import datetime

logger = logging.getLogger(__name__)

MAINTENANCE_FLAGS = [
    ('S04', 'temp_c',
     '2025-03-15 00:00', None,
     'radiation shield post repainted white; possible daytime temperature warm bias',
     'keep',
     'Maintenance log 2025-03-15: fence and shield post freshly painted white; '
     'white paint may increase solar reflection onto shield -- monitor daytime temp vs neighbours.'),
    ('S04', 'rain_mm',
     '2025-03-01 00:00', '2025-04-02 10:00',
     'rain gauge funnel blocked with leaves and debris before 2025-04-02',
     'exclude',
     'Maintenance log 2025-04-02: funnel cleared of leaves and bird nest; '
     'rain accumulation before this date is likely underreported.'),
    ('S07', 'wind_kmh',
     '2025-03-26 00:00', None,
     'anemometer replaced with different brand; calibration unknown',
     'correct',
     'Maintenance log 2025-03-26: original anemometer cups cracked, replaced with '
     'different-brand unit from spares; wind readings after this date may have a '
     'systematic offset -- recalibration against a reference is needed.'),
]


def check_maintenance(station_id, rows, end_timestamp):
    # Stage 5 -- placeholder; maintenance flags added in Stage 5
    return []
