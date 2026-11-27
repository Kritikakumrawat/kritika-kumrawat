"""Unit tests for solar_check.py"""
import pytest
from datetime import datetime, timedelta
from checks.solar_check import check_solar

# S04 coordinates: lat=39.754, lon=-105.146 (Colorado, UTC-7)
LAT = 39.754
LON = -105.146

def make_row(ts, ghi):
    return {'timestamp_utc': ts, 'ghi_wm2': ghi,
            'temp_c': 10.0, 'rh_pct': 50.0, 'pressure_hpa': 820.0,
            'wind_kmh': 5.0, 'wind_dir_deg': 180.0, 'rain_mm': 0.0}

class TestCheckSolar:
    def test_zero_ghi_at_night_not_flagged(self):
        # 05:00 UTC = ~22:00 MST, well past sunset, GHI=0 is correct
        ts = datetime(2025, 3, 15, 5, 0)
        rows = [make_row(ts, 0.0)]
        assert check_solar('S04', rows, LAT, LON) == []

    def test_positive_ghi_during_daytime_not_flagged(self):
        # 19:00 UTC = ~12:00 MST, solar noon range, GHI=600 is correct
        ts = datetime(2025, 3, 15, 19, 0)
        rows = [make_row(ts, 600.0)]
        assert check_solar('S04', rows, LAT, LON) == []

    def test_positive_ghi_at_deep_night_flagged(self):
        # 07:00 UTC = ~midnight MST, solar elevation deeply negative
        ts = datetime(2025, 3, 15, 7, 0)
        rows = [make_row(ts, 50.0)]
        flags = check_solar('S04', rows, LAT, LON)
        assert len(flags) == 1
        assert flags[0]['channel'] == 'ghi_wm2'
        assert flags[0]['action'] == 'exclude'

    def test_small_ghi_at_night_below_tolerance_not_flagged(self):
        # GHI=5 W/m2 at night is within sensor noise tolerance (threshold=10)
        ts = datetime(2025, 3, 15, 7, 0)
        rows = [make_row(ts, 5.0)]
        flags = check_solar('S04', rows, LAT, LON)
        assert len(flags) == 0

    def test_consecutive_night_ghi_grouped(self):
        # Three consecutive night-time violations should produce one flag
        rows = [make_row(datetime(2025, 3, 15, 7, i*10), 50.0) for i in range(3)]
        flags = check_solar('S04', rows, LAT, LON)
        assert len(flags) == 1
        assert flags[0]['start_utc'] < flags[0]['end_utc']

    def test_empty_rows_returns_empty(self):
        assert check_solar('S04', [], LAT, LON) == []

    def test_none_ghi_handled_gracefully(self):
        rows = [make_row(datetime(2025, 3, 15, 7, 0), None)]
        flags = check_solar('S04', rows, LAT, LON)
        assert flags == []
