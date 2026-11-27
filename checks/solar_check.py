import logging
from utils.thresholds import GHI_NIGHT_SOLAR_ELEV_DEG, GHI_NIGHT_MAX_WM2
from utils.solar_position import solar_elevation_deg

logger = logging.getLogger(__name__)


def check_solar(station_id, rows, lat, lon):
    """
    Flag GHI readings that are non-trivially positive when the sun is well
    below the horizon (solar elevation < GHI_NIGHT_SOLAR_ELEV_DEG).

    GHI_NIGHT_MAX_WM2 is a small noise tolerance (default 10 W/m2) to avoid
    flagging sensor noise near true zero.

    Groups consecutive night-GHI rows into single flags.

    Returns list of flag dicts.
    """
    flags = []
    if not rows:
        return flags

    run_start  = None
    run_end    = None
    run_count  = 0
    run_max    = 0.0

    for row in rows:
        ts  = row['timestamp_utc']
        ghi = row.get('ghi_wm2')
        if ghi is None:
            if run_start:
                flags.append(_make_flag(station_id, run_start, run_end, run_count, run_max))
                run_start = None; run_end = None; run_count = 0; run_max = 0.0
            continue

        elev = solar_elevation_deg(lat, lon, ts)

        if elev < GHI_NIGHT_SOLAR_ELEV_DEG and ghi > GHI_NIGHT_MAX_WM2:
            if run_start is None:
                run_start = ts
            run_end    = ts
            run_count += 1
            run_max    = max(run_max, ghi)
        else:
            if run_start is not None:
                flags.append(_make_flag(station_id, run_start, run_end, run_count, run_max))
                run_start = None; run_end = None; run_count = 0; run_max = 0.0

    if run_start is not None:
        flags.append(_make_flag(station_id, run_start, run_end, run_count, run_max))

    if flags:
        logger.info('%s ghi_wm2: %d night-time GHI violation blocks', station_id, len(flags))

    return flags


def _make_flag(station_id, start_ts, end_ts, count, max_val):
    return {
        'station_id': station_id,
        'channel':    'ghi_wm2',
        'start_utc':  start_ts,
        'end_utc':    end_ts,
        'issue':      'GHI > 0 during astronomical night (solar elevation below civil twilight)',
        'action':     'exclude',
        'note':       '%d readings with GHI up to %.0f W/m2 when sun is below %.0f deg elevation; '
                      'sensor noise or clock error.' % (count, max_val, GHI_NIGHT_SOLAR_ELEV_DEG),
    }
