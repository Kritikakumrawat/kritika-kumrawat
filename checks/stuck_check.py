import logging
from utils.thresholds import STUCK_MIN_RUNS, STUCK_ALLOW_ZERO

logger = logging.getLogger(__name__)

CHANNELS_TO_CHECK = ['temp_c', 'rh_pct', 'pressure_hpa', 'wind_kmh', 'ghi_wm2']


def check_stuck(station_id, rows):
    """
    Flag channels where the identical value repeats for >= STUCK_MIN_RUNS intervals.

    Zero runs for channels in STUCK_ALLOW_ZERO are skipped (rain=0 and wind=0
    are legitimate for long periods; we only flag non-zero stuck values there).

    For ghi_wm2 we also skip runs of 0 (night-time zero is expected).

    Logic:
      Walk the rows for each channel. Track run-length of the current value.
      When a new value appears, check if the finished run is >= STUCK_MIN_RUNS.
      If so, emit a flag for that run.
    """
    flags = []
    if not rows:
        return flags

    ghi_zero_exempt = {'ghi_wm2'}
    all_zero_exempt = STUCK_ALLOW_ZERO | ghi_zero_exempt

    for channel in CHANNELS_TO_CHECK:
        run_val   = None
        run_start = None
        run_end   = None
        run_count = 0

        def emit(rv, rs, re, rc):
            if rv is None or rs is None:
                return
            exempt_zero = channel in all_zero_exempt and rv == 0.0
            if exempt_zero:
                return
            if rc >= STUCK_MIN_RUNS:
                flags.append({
                    'station_id': station_id,
                    'channel':    channel,
                    'start_utc':  rs,
                    'end_utc':    re,
                    'issue':      'stuck sensor: same value %.4g repeated for %d intervals (%d h)' % (
                        rv, rc, rc * 10 // 60),
                    'action':     'exclude',
                    'note':       'Value %.4g unchanged for %d consecutive 10-min readings '
                                  '(%.1f hours); indicates sensor failure or frozen output.' % (
                        rv, rc, rc * 10 / 60.0),
                })
                logger.info('%s %s: stuck at %.4g for %d intervals (%s -> %s)',
                            station_id, channel, rv, rc, rs, re)

        for row in rows:
            val = row.get(channel)
            ts  = row['timestamp_utc']
            if val is None:
                emit(run_val, run_start, run_end, run_count)
                run_val = None; run_start = None; run_end = None; run_count = 0
                continue
            if val == run_val:
                run_end    = ts
                run_count += 1
            else:
                emit(run_val, run_start, run_end, run_count)
                run_val   = val
                run_start = ts
                run_end   = ts
                run_count = 1

        emit(run_val, run_start, run_end, run_count)

    return flags
