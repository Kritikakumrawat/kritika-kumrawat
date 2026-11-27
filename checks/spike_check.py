import logging
from utils.thresholds import (
    STEP_TEMP_C, STEP_PRESSURE_HPA, STEP_RH_PCT, STEP_PERSIST_MIN,
    TEMP_MIN_C, TEMP_MAX_C, RH_MIN_PCT, RH_MAX_PCT,
    PRESSURE_MIN_HPA, PRESSURE_MAX_HPA,
    GAP_THRESHOLD_MIN,
)

logger = logging.getLogger(__name__)

STEP_THRESHOLDS = {
    'temp_c':       STEP_TEMP_C,
    'pressure_hpa': STEP_PRESSURE_HPA,
    'rh_pct':       STEP_RH_PCT,
}

CHANNEL_BOUNDS = {
    'temp_c':       (TEMP_MIN_C,       TEMP_MAX_C),
    'pressure_hpa': (PRESSURE_MIN_HPA, PRESSURE_MAX_HPA),
    'rh_pct':       (RH_MIN_PCT,       RH_MAX_PCT),
}

SPIKE_LABELS = {
    'temp_c':       'temperature spike: single-interval anomalous jump',
    'pressure_hpa': 'pressure spike: single-interval anomalous jump',
    'rh_pct':       'humidity spike: single-interval anomalous jump',
}

STEP_LABELS = {
    'temp_c':       'temperature step-change: abrupt persistent offset (possible sensor swap)',
    'pressure_hpa': 'pressure step-change: abrupt persistent offset (possible sensor swap or reconfiguration)',
    'rh_pct':       'humidity step-change: abrupt persistent offset',
}


def _in_bounds(channel, val):
    lo, hi = CHANNEL_BOUNDS[channel]
    return lo <= val <= hi


def _gap_indices(rows):
    """Return set of indices where a gap (>GAP_THRESHOLD_MIN) precedes that row."""
    gap_set = set()
    for i in range(1, len(rows)):
        t_prev = rows[i - 1]['timestamp_utc']
        t_curr = rows[i    ]['timestamp_utc']
        if t_prev and t_curr:
            if (t_curr - t_prev).total_seconds() / 60.0 > GAP_THRESHOLD_MIN:
                gap_set.add(i)
    return gap_set


def _duplicate_indices(rows):
    """Return set of row indices that are second-or-later occurrences of a timestamp."""
    seen = {}
    dup_set = set()
    for i, row in enumerate(rows):
        ts = row['timestamp_utc']
        if ts is None:
            continue
        if ts in seen:
            dup_set.add(i)
        else:
            seen[ts] = i
    return dup_set


def check_spikes(station_id, rows):
    """
    Flag single-interval spikes.  Values outside physical range are skipped.
    Returns list of flag dicts.
    """
    flags = []
    if len(rows) < 3:
        return flags
    for channel, threshold in STEP_THRESHOLDS.items():
        for i in range(1, len(rows) - 1):
            v_prev = rows[i - 1].get(channel)
            v_curr = rows[i    ].get(channel)
            v_next = rows[i + 1].get(channel)
            if v_prev is None or v_curr is None or v_next is None:
                continue
            if not _in_bounds(channel, v_curr):
                continue
            jump_in  = abs(v_curr - v_prev)
            jump_out = abs(v_next - v_curr)
            if jump_in >= threshold and jump_out >= threshold * 0.5:
                ts = rows[i]['timestamp_utc']
                flags.append({
                    'station_id': station_id,
                    'channel':    channel,
                    'start_utc':  ts,
                    'end_utc':    ts,
                    'issue':      SPIKE_LABELS[channel],
                    'action':     'exclude',
                    'note':       'Value jumped %.2f (threshold %.1f) at %s UTC '
                                  'then recovered; single-interval spike.' % (
                        jump_in, threshold, ts.strftime('%Y-%m-%d %H:%M')),
                })
                logger.info('%s %s: spike %.2f at %s', station_id, channel, jump_in, ts)
    return flags


def check_step_changes(station_id, rows):
    """
    Flag persistent step-changes.

    Suppressed when the step immediately follows:
    - a data gap (weather change, not a calibration shift)
    - a duplicate block (the step is an artefact of re-logged rows)

    Both values must be within physical range, and the new level must
    persist for >= STEP_PERSIST_MIN consecutive in-range intervals.

    Returns list of flag dicts.
    """
    flags = []
    if len(rows) < STEP_PERSIST_MIN + 1:
        return flags

    gap_at = _gap_indices(rows)
    dup_at  = _duplicate_indices(rows)
    skip_at = gap_at | dup_at

    for channel, threshold in STEP_THRESHOLDS.items():
        already_flagged_from = None

        for i in range(1, len(rows)):
            if already_flagged_from is not None and i >= already_flagged_from:
                continue
            if i in skip_at:
                continue

            v_prev = rows[i - 1].get(channel)
            v_curr = rows[i    ].get(channel)
            if v_prev is None or v_curr is None:
                continue
            if not (_in_bounds(channel, v_prev) and _in_bounds(channel, v_curr)):
                continue

            delta = v_curr - v_prev
            if abs(delta) < threshold:
                continue

            persist_count = 0
            for j in range(i, min(i + STEP_PERSIST_MIN * 2, len(rows))):
                vj = rows[j].get(channel)
                if vj is None:
                    break
                if not _in_bounds(channel, vj):
                    break
                if delta > 0 and vj > v_prev + threshold * 0.5:
                    persist_count += 1
                elif delta < 0 and vj < v_prev - threshold * 0.5:
                    persist_count += 1
                else:
                    break

            if persist_count >= STEP_PERSIST_MIN:
                step_ts   = rows[i]['timestamp_utc']
                end_ts    = rows[-1]['timestamp_utc']
                direction = 'up' if delta > 0 else 'down'
                unit = 'C' if 'temp' in channel else ('hPa' if 'pressure' in channel else 'pct')
                flags.append({
                    'station_id': station_id,
                    'channel':    channel,
                    'start_utc':  step_ts,
                    'end_utc':    end_ts,
                    'issue':      STEP_LABELS[channel],
                    'action':     'correct',
                    'note':       'Abrupt %s shift of %.2f %s at %s UTC persists for '
                                  'remainder of dataset; apply constant offset correction '
                                  'of %.2f %s to readings from this point onward.' % (
                        direction, abs(delta), unit,
                        step_ts.strftime('%Y-%m-%d %H:%M'), -delta, unit),
                })
                logger.info('%s %s: step-change %+.2f at %s (persists %d+ intervals)',
                            station_id, channel, delta, step_ts, persist_count)
                already_flagged_from = i

    return flags
