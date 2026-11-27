"""Unit tests for range_check.py"""
import pytest
from datetime import datetime, timedelta
from checks.range_check import check_ranges

def make_row(ts, **kwargs):
    defaults = {'temp_c': 10.0, 'rh_pct': 50.0, 'pressure_hpa': 820.0,
                'wind_kmh': 5.0, 'wind_dir_deg': 180.0, 'rain_mm': 0.0, 'ghi_wm2': 100.0}
    defaults.update(kwargs)
    defaults['timestamp_utc'] = ts
    return defaults

BASE = datetime(2025, 3, 1, 12, 0)

class TestCheckRanges:
    def test_clean_data_returns_empty(self):
        rows = [make_row(BASE + timedelta(minutes=i*10)) for i in range(10)]
        assert check_ranges('S01', rows) == []

    def test_temp_below_min_flagged(self):
        # -40 is the DS18B20 error code, below our -35 threshold
        rows = [make_row(BASE, temp_c=-40.0)]
        flags = check_ranges('S03', rows)
        assert any(f['channel'] == 'temp_c' for f in flags)
        assert any(f['action'] == 'exclude' for f in flags)

    def test_temp_above_max_flagged(self):
        rows = [make_row(BASE, temp_c=85.0)]
        flags = check_ranges('S03', rows)
        assert any(f['channel'] == 'temp_c' for f in flags)

    def test_rh_above_100_flagged(self):
        rows = [make_row(BASE + timedelta(minutes=i*10), rh_pct=101.0) for i in range(5)]
        flags = check_ranges('S05', rows)
        assert any(f['channel'] == 'rh_pct' for f in flags)

    def test_valid_rh_not_flagged(self):
        rows = [make_row(BASE, rh_pct=100.0)]
        flags = check_ranges('S05', rows)
        assert not any(f['channel'] == 'rh_pct' for f in flags)

    def test_negative_rain_flagged(self):
        rows = [make_row(BASE, rain_mm=-0.2)]
        flags = check_ranges('S01', rows)
        assert any(f['channel'] == 'rain_mm' for f in flags)

    def test_consecutive_bad_values_one_flag(self):
        # Four consecutive out-of-range rh readings should produce one flag
        rows = [make_row(BASE + timedelta(minutes=i*10), rh_pct=105.0) for i in range(4)]
        flags = [f for f in check_ranges('S05', rows) if f['channel'] == 'rh_pct']
        assert len(flags) == 1
        assert '4' in flags[0]['note']

    def test_in_range_between_bad_merged(self):
        # out-of-range, then a few in-range (100.0), then out-of-range again
        # should be merged into one flag when gap <= MERGE_GAP_INTERVALS
        rows = (
            [make_row(BASE + timedelta(minutes=i*10), rh_pct=101.0) for i in range(2)] +
            [make_row(BASE + timedelta(minutes=(i+2)*10), rh_pct=100.0) for i in range(3)] +
            [make_row(BASE + timedelta(minutes=(i+5)*10), rh_pct=101.0) for i in range(2)]
        )
        flags = [f for f in check_ranges('S05', rows) if f['channel'] == 'rh_pct']
        assert len(flags) == 1  # merged into single flag

    def test_empty_rows_returns_empty(self):
        assert check_ranges('S01', []) == []
