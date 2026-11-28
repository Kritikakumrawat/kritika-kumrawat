"""
checker.py
==========
Weather Station Network Health Checker
Aeron Systems -- AI Research Engineer Intern Assignment

Usage:
    python checker.py <data_pack_folder>

Example:
    python checker.py input_data
    python checker.py /path/to/another/pack

Output:
    flags.csv  -- written to the current working directory (or --output path)
"""

import argparse
import csv
import logging
import os
import sys
from datetime import datetime

from utils.loader import load_stations, load_station_data, load_nmea, load_maintenance_log
from utils.nmea_parser import parse_nmea_lines

from checks.gap_check         import check_gaps, check_duplicates
from checks.range_check       import check_ranges
from checks.stuck_check       import check_stuck
from checks.spike_check       import check_spikes, check_step_changes
from checks.solar_check       import check_solar
from checks.gps_check         import check_gps_clock, check_gps_position
from checks.maintenance_check import check_maintenance

FLAGS_COLUMNS = [
    'station_id', 'channel', 'start_utc', 'end_utc',
    'issue', 'action', 'note',
]

VALID_ACTIONS = {'exclude', 'correct', 'keep'}

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s  %(levelname)-8s  %(name)s  %(message)s',
    datefmt='%H:%M:%S',
)
logger = logging.getLogger('checker')


def _fmt(ts):
    if isinstance(ts, datetime):
        return ts.strftime('%Y-%m-%d %H:%M')
    return str(ts) if ts is not None else ''


def validate_flag(flag):
    for col in FLAGS_COLUMNS:
        if col not in flag:
            logger.warning('Flag missing column %r: %s', col, flag)
            return False
    if flag['action'] not in VALID_ACTIONS:
        logger.warning('Invalid action %r in flag: %s', flag['action'], flag)
        return False
    return True


def validate_pack_structure(pack_dir):
    """
    Validate that the data pack has the required files and directories.

    Checks performed (in order):
    1. stations.csv exists and is readable.
    2. data/ subdirectory exists.

    Logs a clear ERROR message and calls sys.exit(1) for each failure.
    Returns normally (None) if all checks pass.

    This is called before any check logic runs, so a malformed or incomplete
    pack produces a single, actionable error message rather than a traceback
    or silent empty output.
    """
    stations_path = os.path.join(pack_dir, 'stations.csv')
    if not os.path.isfile(stations_path):
        logger.error(
            'stations.csv not found in %s -- '
            'this file is required to identify stations and their coordinates.',
            pack_dir,
        )
        sys.exit(1)

    data_dir = os.path.join(pack_dir, 'data')
    if not os.path.isdir(data_dir):
        logger.error(
            'data/ directory not found in %s -- '
            'station CSV files are expected at data/Sxx.csv. '
            'Create the data/ directory and add at least one station file.',
            pack_dir,
        )
        sys.exit(1)

    csv_files = [f for f in os.listdir(data_dir) if f.endswith('.csv')]
    if not csv_files:
        logger.error(
            'data/ directory in %s contains no CSV files -- '
            'at least one station data file (e.g. S01.csv) is required.',
            pack_dir,
        )
        sys.exit(1)


def run_all_checks(pack_dir):
    all_flags = []

    # Load station metadata -- validate_pack_structure has already confirmed
    # stations.csv exists, but we still catch ValueError for bad column sets.
    try:
        stations = load_stations(pack_dir)
    except (FileNotFoundError, ValueError) as exc:
        logger.error('Cannot load station metadata: %s', exc)
        sys.exit(1)

    logger.info('Processing %d stations: %s',
                len(stations), [s['station_id'] for s in stations])

    for station in stations:
        sid      = station['station_id']
        lat      = station['lat']
        lon      = station['lon']
        interval = station['logger_interval_min']

        logger.info('--- Checking %s (%s) ---', sid, station['name'])
        rows = load_station_data(pack_dir, sid)
        if not rows:
            logger.warning('%s: no data loaded -- skipping', sid)
            continue

        end_ts = rows[-1]['timestamp_utc']

        all_flags.extend(check_gaps(sid, rows, interval))
        all_flags.extend(check_duplicates(sid, rows))
        all_flags.extend(check_ranges(sid, rows))
        all_flags.extend(check_stuck(sid, rows))
        all_flags.extend(check_spikes(sid, rows))
        all_flags.extend(check_step_changes(sid, rows))
        all_flags.extend(check_solar(sid, rows, lat, lon))

        nmea_lines   = load_nmea(pack_dir, sid)
        nmea_records = parse_nmea_lines(nmea_lines)
        all_flags.extend(check_gps_clock(sid, nmea_records))
        all_flags.extend(check_gps_position(sid, nmea_records, lat, lon))
        all_flags.extend(check_maintenance(sid, rows, end_ts))

    logger.info('Total flags before dedup: %d', len(all_flags))
    return all_flags


def write_flags_csv(flags, output_path):
    valid = [f for f in flags if validate_flag(f)]
    skipped = len(flags) - len(valid)
    if skipped:
        logger.warning('%d flags invalid / skipped', skipped)

    valid.sort(key=lambda f: (f['station_id'], str(f['start_utc'])))

    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=FLAGS_COLUMNS)
        writer.writeheader()
        for flag in valid:
            row = dict(flag)
            row['start_utc'] = _fmt(row['start_utc'])
            row['end_utc']   = _fmt(row['end_utc'])
            writer.writerow(row)

    logger.info('Wrote %d flags to %s', len(valid), output_path)


def main():
    parser = argparse.ArgumentParser(
        description='Weather station network health checker.')
    parser.add_argument('pack_dir',
        help='Path to data pack folder (contains stations.csv, data/, gps/)')
    parser.add_argument('--output', '-o', default='flags.csv',
        help='Output path for flags.csv (default: flags.csv)')
    parser.add_argument('--verbose', '-v', action='store_true',
        help='Enable debug-level logging')
    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    if not os.path.isdir(args.pack_dir):
        logger.error('Data pack folder not found: %s', args.pack_dir)
        sys.exit(1)

    # Validate required pack structure before running any checks
    validate_pack_structure(args.pack_dir)

    logger.info('Starting checker on pack: %s', os.path.abspath(args.pack_dir))
    flags = run_all_checks(args.pack_dir)
    write_flags_csv(flags, args.output)
    logger.info('Done. Output: %s', os.path.abspath(args.output))


if __name__ == '__main__':
    main()
