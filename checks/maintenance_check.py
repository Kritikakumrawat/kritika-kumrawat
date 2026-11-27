import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# Maintenance events extracted verbatim from maintenance_log.md.
# Format: (station_id, channel, start_utc_str, end_utc_str, issue, action, note)
# end_utc_str is None for open-ended issues that persist to end of dataset.
MAINTENANCE_FLAGS = [
    (
        'S04', 'temp_c',
        '2025-03-15 00:00', None,
        'radiation shield post repainted white; possible daytime temperature warm bias',
        'keep',
        'Maintenance log 2025-03-15: garden committee repainted fence and the post the '
        'radiation shield is mounted on; fresh white paint may increase solar reflection '
        'onto the shield, potentially causing a daytime warm bias in temperature readings. '
        'Values remain in physical range. Requires comparison with a nearby reference '
        'station to quantify any offset.'
    ),
    (
        'S04', 'rain_mm',
        '2025-03-01 00:00', '2025-04-02 10:00',
        'rain gauge funnel blocked with leaves and debris; rain totals likely underreported',
        'exclude',
        'Maintenance log 2025-04-02: funnel found full of leaves and a bird nest, cleared '
        'around 10:00. The gauge recorded 21.2 mm across 72 intervals during this period, '
        'but physical blockage means actual rainfall was likely higher. The recorded totals '
        'are estimates at best and should be excluded from the spring climate summary. '
        'The blockage start date is unknown; entire pre-cleanup period is flagged conservatively.'
    ),
    (
        'S07', 'wind_kmh',
        '2025-03-26 00:00', None,
        'anemometer replaced with different brand; calibration offset likely',
        'correct',
        'Maintenance log 2025-03-26: original anemometer cups cracked, replaced with a '
        'different-brand unit from the spares box. Data shows mean wind speed dropped from '
        '13.2 km/h (7-day pre-swap) to 2.0 km/h (7-day post-swap), an 85 pct reduction '
        'inconsistent with local weather. The new unit likely has a different calibration '
        'curve or threshold. Wind readings from 2025-03-26 onward require recalibration '
        'against a co-located reference before use in the climate summary.'
    ),
]

_FMT = '%Y-%m-%d %H:%M'


def check_maintenance(station_id, rows, end_timestamp):
    """
    Return maintenance-window flags for the given station.

    Iterates over MAINTENANCE_FLAGS and emits one flag dict per entry that
    matches station_id.  Open-ended flags (end_utc_str is None) use the
    actual last timestamp in the dataset as their end_utc.

    Parameters
    ----------
    station_id    : e.g. 'S04'
    rows          : list of parsed data dicts (used only for the end timestamp
                    of open-ended flags; not inspected for values)
    end_timestamp : last timestamp in the dataset (datetime); used when
                    end_utc_str is None

    Returns list of flag dicts.
    """
    flags = []

    for entry in MAINTENANCE_FLAGS:
        sid, channel, start_str, end_str, issue, action, note = entry

        if sid != station_id:
            continue

        try:
            start_dt = datetime.strptime(start_str, _FMT)
        except ValueError:
            logger.warning('%s: could not parse maintenance start date %r', station_id, start_str)
            continue

        if end_str is None:
            end_dt = end_timestamp
        else:
            try:
                end_dt = datetime.strptime(end_str, _FMT)
            except ValueError:
                logger.warning('%s: could not parse maintenance end date %r', station_id, end_str)
                continue

        flags.append({
            'station_id': station_id,
            'channel':    channel,
            'start_utc':  start_dt,
            'end_utc':    end_dt,
            'issue':      issue,
            'action':     action,
            'note':       note,
        })
        logger.info('%s %s: maintenance flag %s -> %s, action=%s',
                    station_id, channel, start_dt, end_dt, action)

    return flags
