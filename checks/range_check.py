import logging
from datetime import timedelta
from utils.thresholds import (
    TEMP_MIN_C, TEMP_MAX_C,
    RH_MIN_PCT, RH_MAX_PCT,
    PRESSURE_MIN_HPA, PRESSURE_MAX_HPA,
    WIND_MIN_KMH, WIND_MAX_KMH,
    WIND_DIR_MIN_DEG, WIND_DIR_MAX_DEG,
    RAIN_MIN_MM, RAIN_MAX_MM,
    GHI_MIN_WM2, GHI_MAX_WM2,
)

logger = logging.getLogger(__name__)

CHANNEL_BOUNDS = {
    'temp_c':       (TEMP_MIN_C,       TEMP_MAX_C),
    'rh_pct':       (RH_MIN_PCT,       RH_MAX_PCT),
    'pressure_hpa': (PRESSURE_MIN_HPA, PRESSURE_MAX_HPA),
    'wind_kmh':     (WIND_MIN_KMH,     WIND_MAX_KMH),
    'wind_dir_deg': (WIND_DIR_MIN_DEG, WIND_DIR_MAX_DEG),
    'rain_mm':      (RAIN_MIN_MM,      RAIN_MAX_MM),
    'ghi_wm2':      (GHI_MIN_WM2,      GHI_MAX_WM2),
}

ISSUE_LABELS = {
    'temp_c':       'temperature out of physical range',
    'rh_pct':       'relative humidity out of physical range (>100 pct indicates sensor saturation)',
    'pressure_hpa': 'pressure out of physical range',
    'wind_kmh':     'wind speed out of physical range',
    'wind_dir_deg': 'wind direction out of valid range',
    'rain_mm':      'rain accumulation out of physical range',
    'ghi_wm2':      'solar irradiance out of physical range',
}

# When an out-of-range run is interrupted by a gap of only this many in-range
# readings, merge it into the same flag.  This handles sensors that oscillate
# between just inside and just outside the limit (e.g. S05 rh bouncing between
# 100 and 101 pct).
MERGE_GAP_INTERVALS = 7   # 30 minutes


def check_ranges(station_id, rows):
    """
    Flag readings outside physical bounds, grouping nearby fragments.

    For each channel, collect all out-of-range (timestamp, value) pairs,
    then merge events that are separated by no more than MERGE_GAP_INTERVALS
    in-range readings into a single flag.

    Returns list of flag dicts.
    """
    flags = []
    if not rows:
        return flags

    for channel, (lo, hi) in CHANNEL_BOUNDS.items():
        # Collect out-of-range events: (timestamp, value)
        oor_events = []
        for row in rows:
            val = row.get(channel)
            ts  = row['timestamp_utc']
            if val is None:
                continue
            if val < lo or val > hi:
                oor_events.append((ts, val))

        if not oor_events:
            continue

        # Map timestamp -> index for gap calculation
        ts_to_idx = {row['timestamp_utc']: i for i, row in enumerate(rows)}

        # Merge events into spans where the index gap <= MERGE_GAP_INTERVALS
        spans = []
        span_start_ts, span_start_val = oor_events[0]
        span_end_ts,   span_end_val   = oor_events[0]
        span_vals = [span_start_val]

        for i in range(1, len(oor_events)):
            prev_ts, _ = oor_events[i - 1]
            curr_ts, curr_val = oor_events[i]
            prev_idx = ts_to_idx.get(prev_ts, 0)
            curr_idx = ts_to_idx.get(curr_ts, 0)
            gap = curr_idx - prev_idx  # number of rows between events

            if gap <= MERGE_GAP_INTERVALS + 1:
                span_end_ts  = curr_ts
                span_vals.append(curr_val)
            else:
                spans.append((span_start_ts, span_end_ts, list(span_vals)))
                span_start_ts = curr_ts
                span_end_ts   = curr_ts
                span_vals     = [curr_val]

        spans.append((span_start_ts, span_end_ts, list(span_vals)))

        # Emit one flag per merged span
        for (start_ts, end_ts, vals) in spans:
            lo_v = min(vals)
            hi_v = max(vals)
            flags.append({
                'station_id': station_id,
                'channel':    channel,
                'start_utc':  start_ts,
                'end_utc':    end_ts,
                'issue':      ISSUE_LABELS[channel],
                'action':     'exclude',
                'note':       '%d reading(s) outside bounds [%.1f, %.1f]; '
                              'observed range [%.1f, %.1f].' % (
                                  len(vals), lo, hi, lo_v, hi_v),
            })
            logger.info('%s %s: %d out-of-range readings %s -> %s',
                        station_id, channel, len(vals), start_ts, end_ts)

    return flags
