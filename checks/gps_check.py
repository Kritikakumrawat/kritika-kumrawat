import logging
from utils.thresholds import GPS_CLOCK_DRIFT_SECONDS, GPS_POSITION_OUTLIER_M
from utils.nmea_parser import haversine_distance_m

logger = logging.getLogger(__name__)


def check_gps_clock(station_id, nmea_records):
    """
    Flag periods where the GPS-derived time and the logger-stamped time diverge
    by more than GPS_CLOCK_DRIFT_SECONDS seconds.

    Only GPRMC records carry a full date+time and are used here.
    GPGGA records are skipped (they carry time-of-day only, no date).

    A persistent, systematic offset (e.g. logger clock reset to local time after
    a battery swap) produces a large, consistent drift across many records.
    We group consecutive drifting records into a single flag.

    action='correct' is used when the drift is large, consistent, and the
    correct UTC offset is identifiable from the GPS sentences themselves.
    If the drift is inconsistent or the direction is ambiguous, action='keep'
    would be more appropriate -- but in practice this check only fires when
    the offset is very clear (e.g. exactly -21600 s on S06).

    Returns list of flag dicts.
    """
    flags = []
    rmc_records = [r for r in nmea_records if r.get('sentence_type') == 'GPRMC'
                   and r.get('gps_time') and r.get('logger_time')]
    if not rmc_records:
        return flags

    # Compute drift for every record
    drifted = []
    for r in rmc_records:
        drift_s = (r['logger_time'] - r['gps_time']).total_seconds()
        if abs(drift_s) > GPS_CLOCK_DRIFT_SECONDS:
            drifted.append((r['logger_time'], r['gps_time'], drift_s))

    if not drifted:
        return flags

    # Group consecutive drifting records into contiguous episodes.
    # Two records belong to the same episode if their logger_times are
    # within 2 hours of each other (GPS records arrive ~1/hour).
    from datetime import timedelta
    MAX_EPISODE_GAP = timedelta(hours=3)

    episodes = []
    ep_start_logger, ep_start_gps, ep_drift = drifted[0]
    ep_end_logger = ep_start_logger
    ep_drifts = [ep_drift]

    for i in range(1, len(drifted)):
        cur_logger, cur_gps, cur_drift = drifted[i]
        prev_logger = drifted[i - 1][0]
        if cur_logger - prev_logger <= MAX_EPISODE_GAP:
            ep_end_logger = cur_logger
            ep_drifts.append(cur_drift)
        else:
            episodes.append((ep_start_logger, ep_end_logger, ep_drifts))
            ep_start_logger = cur_logger
            ep_start_gps    = cur_gps
            ep_end_logger   = cur_logger
            ep_drifts       = [cur_drift]

    episodes.append((ep_start_logger, ep_end_logger, ep_drifts))

    for (start_logger, end_logger, ep_drifts) in episodes:
        median_drift = sorted(ep_drifts)[len(ep_drifts) // 2]
        min_drift    = min(ep_drifts)
        max_drift    = max(ep_drifts)
        count        = len(ep_drifts)

        # Determine whether the drift is consistent enough to recommend correction.
        # Consistent: all drifts within 5 seconds of the median (rounding + GPS jitter).
        drift_spread = max_drift - min_drift
        is_consistent = drift_spread <= 5

        if is_consistent:
            action = 'correct'
            drift_h = median_drift / 3600.0
            correction = -median_drift
            note = (
                '%d GPS records show logger clock running %.0f s (%.1f h) %s GPS time '
                'from %s to %s UTC; drift is consistent (spread %.0f s); '
                'correct by adding %.0f s (%.1f h) to affected logger timestamps.' % (
                    count, abs(median_drift), abs(drift_h),
                    'behind' if median_drift < 0 else 'ahead of',
                    start_logger.strftime('%Y-%m-%d %H:%M'),
                    end_logger.strftime('%Y-%m-%d %H:%M'),
                    drift_spread, correction, correction / 3600.0)
            )
        else:
            action = 'keep'
            note = (
                '%d GPS records show logger clock drifting from GPS time '
                'from %s to %s UTC; drift ranges %.0f s to %.0f s (spread %.0f s); '
                'inconsistent drift -- manual inspection required before correcting.' % (
                    count,
                    start_logger.strftime('%Y-%m-%d %H:%M'),
                    end_logger.strftime('%Y-%m-%d %H:%M'),
                    min_drift, max_drift, drift_spread)
            )

        flags.append({
            'station_id': station_id,
            'channel':    'metadata',
            'start_utc':  start_logger,
            'end_utc':    end_logger,
            'issue':      'GPS clock drift: logger time diverges from GPS time by %.0f s (%.1f h)' % (
                abs(median_drift), abs(median_drift) / 3600.0),
            'action':     action,
            'note':       note,
        })
        logger.info('%s: GPS clock drift %.0f s over %d records (%s -> %s), action=%s',
                    station_id, median_drift, count, start_logger, end_logger, action)

    return flags


def check_gps_position(station_id, nmea_records, install_lat, install_lon):
    """
    Flag stations where the GPS position reported by the receiver differs
    significantly from the install-sheet coordinates.

    Uses the MEDIAN distance across all fixes rather than the maximum, to
    be robust against transient multi-path outliers.

    When the median distance exceeds GPS_POSITION_OUTLIER_M, we flag the
    entire dataset with action='keep'.

    Why 'keep' and not 'exclude':
      A position mismatch is a metadata inconsistency -- the weather sensor
      readings (temperature, humidity, etc.) are not affected by the GPS
      position error.  The flag exists so the coordinator knows to send
      someone to verify the physical location and update the install sheet.
      We do NOT assume which coordinate (GPS fix or install sheet) is correct.

    Returns list of flag dicts.
    """
    flags = []
    rmc_records = [r for r in nmea_records
                   if r.get('sentence_type') == 'GPRMC'
                   and r.get('lat') is not None
                   and r.get('lon') is not None]
    if not rmc_records:
        return flags

    distances = [
        haversine_distance_m(install_lat, install_lon, r['lat'], r['lon'])
        for r in rmc_records
    ]
    sorted_dists = sorted(distances)
    median_dist  = sorted_dists[len(sorted_dists) // 2]
    min_dist     = sorted_dists[0]
    max_dist     = sorted_dists[-1]
    count        = len(distances)
    outlier_pct  = 100.0 * sum(1 for d in distances if d > GPS_POSITION_OUTLIER_M) / count

    if median_dist <= GPS_POSITION_OUTLIER_M:
        return flags

    # Compute median GPS fix position for the note
    med_lat = sorted(r['lat'] for r in rmc_records)[len(rmc_records) // 2]
    med_lon = sorted(r['lon'] for r in rmc_records)[len(rmc_records) // 2]

    start_ts = rmc_records[0 ]['logger_time']
    end_ts   = rmc_records[-1]['logger_time']

    flags.append({
        'station_id': station_id,
        'channel':    'metadata',
        'start_utc':  start_ts,
        'end_utc':    end_ts,
        'issue':      'GPS position mismatch: median fix is %.0f m from install-sheet coordinates' % median_dist,
        'action':     'keep',
        'note':       (
            '%d GPS fixes; median distance from install-sheet position '
            '(%.4f, %.4f) is %.0f m (min %.0f m, max %.0f m); '
            '%.0f pct of fixes exceed the %.0f m threshold. '
            'Median GPS fix: (%.4f, %.4f). '
            'It is not known whether the GPS fix or the install sheet is correct -- '
            'manual site verification is recommended before updating records.' % (
                count,
                install_lat, install_lon,
                median_dist, min_dist, max_dist,
                outlier_pct, GPS_POSITION_OUTLIER_M,
                med_lat, med_lon)
        ),
    })
    logger.info('%s: GPS position outlier, median dist=%.0f m (threshold %.0f m)',
                station_id, median_dist, GPS_POSITION_OUTLIER_M)

    return flags
