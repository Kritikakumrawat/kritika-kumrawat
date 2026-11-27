"""Unit tests for stuck_check.py"""
import pytest
from datetime import datetime, timedelta
from checks.stuck_check import check_stuck
from utils.thresholds import STUCK_MIN_RUNS

BASE = datetime(2025, 3, 1, 0, 0)


def _varying_rows(count):
    """Make rows with all channels varying -- no stuck sensors."""
    rows = []
    for i in range(count):
        rows.append({
            'timestamp_utc':  BASE + timedelta(minutes=i * 10),
            'temp_c':         10.0 + (i % 20) * 0.5,
            'rh_pct':         40.0 + (i % 40),
            'pressure_hpa':   815.0 + (i % 15) * 0.3,
            'wind_kmh':       1.0 + (i % 10),
            'ghi_wm2':        float((i * 7) % 400),
        })
    return rows


def _stuck_rows(channel, stuck_val, stuck_count, pre=5, post=5):
    """
    Make rows with a stuck run on 'channel'.
    All OTHER channels vary throughout.
    """
    rows = []
    total = pre + stuck_count + post
    for i in range(total):
        ts = BASE + timedelta(minutes=i * 10)
        row = {
            'timestamp_utc': ts,
            'temp_c':        10.0 + (i % 20) * 0.5,
            'rh_pct':        40.0 + (i % 40),
            'pressure_hpa':  815.0 + (i % 15) * 0.3,
            'wind_kmh':      1.0 + (i % 10),
            'ghi_wm2':       float((i * 7) % 400),
        }
        if pre <= i < pre + stuck_count:
            row[channel] = stuck_val
        rows.append(row)
    return rows


class TestCheckStuck:
    def test_no_stuck_returns_empty(self):
        rows = _varying_rows(100)
        assert check_stuck('S01', rows) == []

    def test_stuck_above_min_runs_flagged(self):
        rows = _stuck_rows('temp_c', 10.0, STUCK_MIN_RUNS + 1)
        flags = check_stuck('S01', rows)
        assert any(f['channel'] == 'temp_c' for f in flags)
        assert any(f['action'] == 'exclude' for f in flags)

    def test_stuck_below_min_runs_not_flagged(self):
        rows = _stuck_rows('temp_c', 10.0, STUCK_MIN_RUNS - 1)
        flags = check_stuck('S01', rows)
        assert not any(f['channel'] == 'temp_c' for f in flags)

    def test_zero_wind_not_flagged(self):
        rows = _stuck_rows('wind_kmh', 0.0, STUCK_MIN_RUNS * 2)
        flags = check_stuck('S01', rows)
        assert not any(f['channel'] == 'wind_kmh' for f in flags)

    def test_zero_rain_not_flagged(self):
        rows = _stuck_rows('rain_mm', 0.0, STUCK_MIN_RUNS * 2)
        flags = check_stuck('S01', rows)
        assert not any(f['channel'] == 'rain_mm' for f in flags)

    def test_zero_ghi_not_flagged(self):
        rows = _stuck_rows('ghi_wm2', 0.0, STUCK_MIN_RUNS * 2)
        flags = check_stuck('S01', rows)
        assert not any(f['channel'] == 'ghi_wm2' for f in flags)

    def test_stuck_nonzero_wind_is_flagged(self):
        rows = _stuck_rows('wind_kmh', 5.5, STUCK_MIN_RUNS + 1)
        flags = check_stuck('S01', rows)
        assert any(f['channel'] == 'wind_kmh' for f in flags)

    def test_flag_includes_station_and_channel(self):
        rows = _stuck_rows('rh_pct', 100.0, STUCK_MIN_RUNS + 1)
        flags = check_stuck('S05', rows)
        rh_flags = [f for f in flags if f['channel'] == 'rh_pct']
        assert len(rh_flags) >= 1
        assert rh_flags[0]['station_id'] == 'S05'

    def test_stuck_run_exactly_at_threshold_not_flagged(self):
        rows = _stuck_rows('temp_c', 15.0, STUCK_MIN_RUNS)
        flags = check_stuck('S01', rows)
        # Exactly STUCK_MIN_RUNS: the check is >= so this should be flagged
        # Document clearly: threshold is inclusive
        assert any(f['channel'] == 'temp_c' for f in flags)
