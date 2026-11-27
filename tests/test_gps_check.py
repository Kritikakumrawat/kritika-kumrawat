"""Unit tests for checks/gps_check.py"""
import pytest
from datetime import datetime, timedelta
from checks.gps_check import check_gps_clock, check_gps_position

BASE = datetime(2025, 3, 1, 0, 0, 0)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_rmc(logger_time, gps_offset_s=0, lat=39.57, lon=-104.90):
    """Return a parsed GPRMC record dict.

    gps_offset_s: logger_time - gps_time in seconds (positive = logger ahead).
    """
    return {
        'sentence_type': 'GPRMC',
        'logger_time':   logger_time,
        'gps_time':      logger_time - timedelta(seconds=gps_offset_s),
        'lat':           lat,
        'lon':           lon,
        'speed_kmh':     0.0,
        'fix_valid':     True,
    }


def make_gga(logger_time, lat=39.57, lon=-104.90):
    """Return a parsed GPGGA record dict (no gps_time)."""
    return {
        'sentence_type': 'GPGGA',
        'logger_time':   logger_time,
        'lat':           lat,
        'lon':           lon,
        'altitude_m':    1644.0,
        'fix_quality':   1,
        'num_satellites': 8,
    }


def hourly_rmc(count, gps_offset_s=0, lat=39.57, lon=-104.90):
    """Generate count hourly GPRMC records with a fixed GPS offset."""
    return [make_rmc(BASE + timedelta(hours=i), gps_offset_s, lat, lon)
            for i in range(count)]


def rmc_with_varying_offsets(offsets):
    """Generate GPRMC records with varying GPS offsets (one per hour)."""
    return [make_rmc(BASE + timedelta(hours=i), off)
            for i, off in enumerate(offsets)]


# ---------------------------------------------------------------------------
# check_gps_clock tests
# ---------------------------------------------------------------------------

class TestCheckGpsClock:

    def test_no_records_returns_empty(self):
        assert check_gps_clock('S01', []) == []

    def test_only_gga_records_returns_empty(self):
        recs = [make_gga(BASE + timedelta(hours=i)) for i in range(5)]
        assert check_gps_clock('S01', recs) == []

    def test_small_drift_below_threshold_not_flagged(self):
        # 2 s drift -- well below 60 s threshold
        recs = hourly_rmc(10, gps_offset_s=2)
        assert check_gps_clock('S01', recs) == []

    def test_exactly_at_threshold_not_flagged(self):
        # drift == GPS_CLOCK_DRIFT_SECONDS (60 s); threshold is >, so 60 s not flagged
        recs = hourly_rmc(10, gps_offset_s=60)
        assert check_gps_clock('S01', recs) == []

    def test_large_consistent_drift_produces_one_flag(self):
        # 21600 s = 6 h (S06 scenario)
        recs = hourly_rmc(20, gps_offset_s=21600)
        flags = check_gps_clock('S06', recs)
        assert len(flags) == 1
        f = flags[0]
        assert f['station_id'] == 'S06'
        assert f['channel'] == 'metadata'
        assert f['action'] == 'correct'
        assert '21600' in f['issue'] or '6' in f['issue']

    def test_flag_start_end_match_first_last_drifting_record(self):
        # First 5 records normal (2s drift), next 10 drifting (21600s)
        normal  = hourly_rmc(5, gps_offset_s=2)
        drifted = [make_rmc(BASE + timedelta(hours=5 + i), gps_offset_s=21600)
                   for i in range(10)]
        flags = check_gps_clock('S06', normal + drifted)
        assert len(flags) == 1
        assert flags[0]['start_utc'] == drifted[0]['logger_time']
        assert flags[0]['end_utc']   == drifted[-1]['logger_time']

    def test_consistent_drift_action_is_correct(self):
        recs = hourly_rmc(10, gps_offset_s=21600)
        flags = check_gps_clock('S06', recs)
        assert flags[0]['action'] == 'correct'

    def test_inconsistent_drift_action_is_keep(self):
        # Drifts varying wildly -- spread > 5 s, not reliably correctable
        offsets = [100, 500, 1200, 300, 800, 2000, 150, 900, 450, 1100]
        recs = rmc_with_varying_offsets(offsets)
        flags = check_gps_clock('S01', recs)
        assert len(flags) == 1
        assert flags[0]['action'] == 'keep'

    def test_note_contains_correction_direction(self):
        recs = hourly_rmc(10, gps_offset_s=21600)
        flags = check_gps_clock('S06', recs)
        # Note should mention the correction in seconds
        assert '21600' in flags[0]['note'] or 'correct' in flags[0]['note'].lower()

    def test_note_contains_manual_inspection_for_inconsistent(self):
        offsets = [100, 500, 1200, 300, 800, 2000, 150, 900, 450, 1100]
        recs = rmc_with_varying_offsets(offsets)
        flags = check_gps_clock('S01', recs)
        note_lower = flags[0]['note'].lower()
        assert 'manual' in note_lower or 'inspect' in note_lower

    def test_flag_has_all_required_columns(self):
        recs = hourly_rmc(5, gps_offset_s=21600)
        flags = check_gps_clock('S06', recs)
        required = {'station_id', 'channel', 'start_utc', 'end_utc', 'issue', 'action', 'note'}
        assert required.issubset(flags[0].keys())

    def test_no_drift_at_all_returns_empty(self):
        recs = hourly_rmc(50, gps_offset_s=0)
        assert check_gps_clock('S01', recs) == []

    def test_records_missing_gps_time_handled_gracefully(self):
        # Records without gps_time key should be skipped, not crash
        recs = [{'sentence_type': 'GPRMC',
                 'logger_time': BASE + timedelta(hours=i),
                 'lat': 39.57, 'lon': -104.90, 'speed_kmh': 0.0}
                for i in range(5)]
        assert check_gps_clock('S01', recs) == []


# ---------------------------------------------------------------------------
# check_gps_position tests
# ---------------------------------------------------------------------------

class TestCheckGpsPosition:

    # S05 install coords (from stations.csv)
    INSTALL_LAT = 39.5700
    INSTALL_LON = -104.8957

    def test_no_records_returns_empty(self):
        assert check_gps_position('S05', [], self.INSTALL_LAT, self.INSTALL_LON) == []

    def test_only_gga_records_returns_empty(self):
        recs = [make_gga(BASE + timedelta(hours=i)) for i in range(10)]
        assert check_gps_position('S05', recs, self.INSTALL_LAT, self.INSTALL_LON) == []

    def test_close_fixes_not_flagged(self):
        # All fixes within a few metres of install coords
        recs = hourly_rmc(10, lat=39.5701, lon=-104.8958)
        assert check_gps_position('S05', recs, self.INSTALL_LAT, self.INSTALL_LON) == []

    def test_fix_well_within_threshold_not_flagged(self):
        # ~490 m away -- below 500 m threshold
        lat_490m = 39.5700 + 490 / 111320.0
        recs = hourly_rmc(5, lat=lat_490m, lon=self.INSTALL_LON)
        flags = check_gps_position('S05', recs, self.INSTALL_LAT, self.INSTALL_LON)
        assert len(flags) == 0

    def test_all_fixes_far_produces_one_flag(self):
        # 20 km away -- S05 scenario (lat=39.754 instead of 39.570)
        recs = hourly_rmc(10, lat=39.754, lon=-104.8957)
        flags = check_gps_position('S05', recs, self.INSTALL_LAT, self.INSTALL_LON)
        assert len(flags) == 1
        f = flags[0]
        assert f['station_id'] == 'S05'
        assert f['channel'] == 'metadata'
        assert f['action'] == 'keep'

    def test_flag_action_is_keep_not_exclude(self):
        # Weather readings are unaffected by GPS position error
        recs = hourly_rmc(5, lat=39.754, lon=-104.8957)
        flags = check_gps_position('S05', recs, self.INSTALL_LAT, self.INSTALL_LON)
        assert flags[0]['action'] == 'keep'

    def test_flag_note_mentions_manual_verification(self):
        recs = hourly_rmc(5, lat=39.754, lon=-104.8957)
        flags = check_gps_position('S05', recs, self.INSTALL_LAT, self.INSTALL_LON)
        note = flags[0]['note'].lower()
        assert 'verif' in note or 'manual' in note

    def test_flag_note_does_not_assume_which_coordinate_is_wrong(self):
        recs = hourly_rmc(5, lat=39.754, lon=-104.8957)
        flags = check_gps_position('S05', recs, self.INSTALL_LAT, self.INSTALL_LON)
        note = flags[0]['note'].lower()
        # Must convey uncertainty -- not assert the GPS fix is wrong
        assert 'not known' in note or 'unknown' in note or 'it is not known' in note

    def test_median_used_not_max(self):
        # 9 fixes very close, 1 fix 20 km away
        # max would exceed threshold, but median should not
        close = hourly_rmc(9, lat=39.5701, lon=-104.8958)
        far   = [make_rmc(BASE + timedelta(hours=9), lat=39.754, lon=-104.8957)]
        flags = check_gps_position('S05', close + far, self.INSTALL_LAT, self.INSTALL_LON)
        assert len(flags) == 0

    def test_flag_has_all_required_columns(self):
        recs = hourly_rmc(5, lat=39.754, lon=-104.8957)
        flags = check_gps_position('S05', recs, self.INSTALL_LAT, self.INSTALL_LON)
        required = {'station_id', 'channel', 'start_utc', 'end_utc', 'issue', 'action', 'note'}
        assert required.issubset(flags[0].keys())

    def test_start_end_match_first_last_record(self):
        recs = hourly_rmc(10, lat=39.754, lon=-104.8957)
        flags = check_gps_position('S05', recs, self.INSTALL_LAT, self.INSTALL_LON)
        assert flags[0]['start_utc'] == recs[0]['logger_time']
        assert flags[0]['end_utc']   == recs[-1]['logger_time']
