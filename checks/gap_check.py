import logging
from datetime import timedelta
from utils.thresholds import GAP_THRESHOLD_MIN

logger = logging.getLogger(__name__)


def check_gaps(station_id, rows, interval_min=10):
    flags = []
    if len(rows) < 2:
        return flags
    for i in range(1, len(rows)):
        t_prev = rows[i - 1]['timestamp_utc']
        t_curr = rows[i]['timestamp_utc']
        if not (t_prev and t_curr):
            continue
        gap_min = (t_curr - t_prev).total_seconds() / 60.0
        if gap_min > GAP_THRESHOLD_MIN:
            missing = int(gap_min / interval_min) - 1
            flags.append({
                'station_id': station_id,
                'channel':    'all',
                'start_utc':  t_prev + timedelta(minutes=interval_min),
                'end_utc':    t_curr - timedelta(minutes=interval_min),
                'issue':      'data gap: %d min (%d missing intervals)' % (int(gap_min), missing),
                'action':     'exclude',
                'note':       'No records between %s and %s UTC; gap of %d min.' % (
                    t_prev.strftime('%Y-%m-%d %H:%M'),
                    t_curr.strftime('%Y-%m-%d %H:%M'),
                    int(gap_min)),
            })
            logger.info('%s: gap %s -> %s (%d min)', station_id, t_prev, t_curr, int(gap_min))
    return flags


def check_duplicates(station_id, rows):
    flags = []
    if not rows:
        return flags
    seen = {}
    for i, row in enumerate(rows):
        ts = row['timestamp_utc']
        if ts is None:
            continue
        if ts in seen:
            seen[ts].append(i)
        else:
            seen[ts] = [i]
    dup_indices = set()
    for ts, indices in seen.items():
        if len(indices) > 1:
            for idx in indices[1:]:
                dup_indices.add(idx)
    if not dup_indices:
        return flags
    sorted_dups = sorted(dup_indices)
    blocks = []
    bs = sorted_dups[0]
    be = sorted_dups[0]
    for idx in sorted_dups[1:]:
        if idx == be + 1:
            be = idx
        else:
            blocks.append((bs, be))
            bs = idx
            be = idx
    blocks.append((bs, be))
    for (si, ei) in blocks:
        st = rows[si]['timestamp_utc']
        et = rows[ei]['timestamp_utc']
        cnt = ei - si + 1
        flags.append({
            'station_id': station_id,
            'channel':    'all',
            'start_utc':  st,
            'end_utc':    et,
            'issue':      'duplicate timestamps: %d rows re-logged after logger reset' % cnt,
            'action':     'exclude',
            'note':       '%d rows with timestamps already present earlier in file at %s UTC; '
                          'consistent with a logger clock reset replaying recorded data.' % (
                              cnt, st.strftime('%Y-%m-%d %H:%M')),
        })
        logger.info('%s: %d duplicate rows %s -> %s', station_id, cnt, st, et)
    return flags
