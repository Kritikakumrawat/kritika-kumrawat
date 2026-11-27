"""Unit tests for gap_check.py"""
import pytest
from datetime import datetime, timedelta
from checks.gap_check import check_gaps, check_duplicates

def make_rows(timestamps):
    return [{'timestamp_utc': t, 'temp_c': 10.0, 'rh_pct': 50.0,
             'pressure_hpa': 820.0, 'wind_kmh': 5.0, 'wind_dir_deg': 180.0,
             'rain_mm': 0.0, 'ghi_wm2': 0.0} for t in timestamps]

def ts_seq(start, count, step_min=10):
    base = datetime(2025, 3, 1, 0, 0)
    return [base + timedelta(minutes=i*step_min) for i in range(count)]


class TestCheckGaps:
    def test_no_gaps_returns_empty(self):
        rows = make_rows(ts_seq(datetime(2025,3,1), 10))
        assert check_gaps('S01', rows) == []

    def test_detects_single_gap(self):
        base = datetime(2025, 3, 1, 0, 0)
        times = [base + timedelta(minutes=i*10) for i in range(5)]
        # Insert 60-min gap between row 2 and row 3
        times.insert(3, base + timedelta(minutes=60))
        times = times[:3] + [base + timedelta(minutes=60)] + times[3:]
        rows = make_rows([base + timedelta(minutes=0),
                          base + timedelta(minutes=10),
                          base + timedelta(minutes=20),
                          base + timedelta(minutes=90),   # 70 min gap
                          base + timedelta(minutes=100)])
        flags = check_gaps('S01', rows)
        assert len(flags) == 1
        assert flags[0]['station_id'] == 'S01'
        assert flags[0]['action'] == 'exclude'
        assert flags[0]['channel'] == 'all'
        assert 'gap' in flags[0]['issue']

    def test_small_gap_not_flagged(self):
        base = datetime(2025, 3, 1, 0, 0)
        # 20 min gap -- exactly at threshold, should not be flagged (> not >=)
        rows = make_rows([base, base + timedelta(minutes=20)])
        flags = check_gaps('S01', rows)
        assert len(flags) == 0

    def test_gap_above_threshold_flagged(self):
        base = datetime(2025, 3, 1, 0, 0)
        rows = make_rows([base, base + timedelta(minutes=21)])
        flags = check_gaps('S01', rows)
        assert len(flags) == 1

    def test_multiple_gaps(self):
        base = datetime(2025, 3, 1, 0, 0)
        rows = make_rows([
            base,
            base + timedelta(minutes=60),
            base + timedelta(minutes=70),
            base + timedelta(minutes=200),
        ])
        flags = check_gaps('S01', rows)
        assert len(flags) == 2

    def test_empty_rows_returns_empty(self):
        assert check_gaps('S01', []) == []

    def test_single_row_returns_empty(self):
        rows = make_rows([datetime(2025, 3, 1)])
        assert check_gaps('S01', rows) == []


class TestCheckDuplicates:
    def test_no_duplicates_returns_empty(self):
        rows = make_rows(ts_seq(datetime(2025,3,1), 10))
        assert check_duplicates('S01', rows) == []

    def test_detects_single_duplicate(self):
        base = datetime(2025, 3, 1)
        ts = [base + timedelta(minutes=i*10) for i in range(5)]
        ts.append(ts[2])  # duplicate ts[2]
        rows = make_rows(ts)
        flags = check_duplicates('S01', rows)
        assert len(flags) == 1
        assert flags[0]['action'] == 'exclude'
        assert 'duplicate' in flags[0]['issue']

    def test_full_day_duplicate(self):
        base = datetime(2025, 4, 5)
        # 144 unique timestamps followed by same 144 again
        times = [base + timedelta(minutes=i*10) for i in range(144)] * 2
        rows = make_rows(times)
        flags = check_duplicates('S01', rows)
        assert len(flags) == 1
        assert '144' in flags[0]['issue']

    def test_empty_rows_returns_empty(self):
        assert check_duplicates('S01', []) == []
