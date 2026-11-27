"""Unit tests for spike_check.py"""
import pytest
from datetime import datetime, timedelta
from checks.spike_check import check_spikes, check_step_changes
from utils.thresholds import STEP_PRESSURE_HPA, STEP_PERSIST_MIN

BASE = datetime(2025, 3, 1, 12, 0)

def make_base_rows(count=50, pressure=820.0):
    return [
        {'timestamp_utc': BASE + timedelta(minutes=i*10),
         'temp_c': 10.0, 'rh_pct': 50.0,
         'pressure_hpa': pressure + (i * 0.01),
         'wind_kmh': 5.0, 'wind_dir_deg': 180.0, 'rain_mm': 0.0, 'ghi_wm2': 0.0}
        for i in range(count)
    ]

class TestCheckSpikes:
    def test_no_spikes_returns_empty(self):
        rows = make_base_rows()
        assert check_spikes('S01', rows) == []

    def test_pressure_spike_detected(self):
        rows = make_base_rows(20)
        # Insert a spike at row 10
        rows[10]['pressure_hpa'] = rows[9]['pressure_hpa'] + STEP_PRESSURE_HPA + 1.0
        rows[11]['pressure_hpa'] = rows[9]['pressure_hpa']  # recovers
        flags = check_spikes('S02', rows)
        assert any(f['channel'] == 'pressure_hpa' for f in flags)
        assert any(f['action'] == 'exclude' for f in flags)

    def test_no_spike_if_no_recovery(self):
        rows = make_base_rows(20)
        # Jump but no recovery -- this is a step, not a spike
        for i in range(10, 20):
            rows[i]['pressure_hpa'] = 835.0
        flags = check_spikes('S02', rows)
        assert not any(f['channel'] == 'pressure_hpa' for f in flags)

    def test_out_of_range_value_not_a_spike(self):
        # -40 C (DS18B20 error) should not be flagged as a spike
        rows = make_base_rows(10)
        rows[5]['temp_c'] = -40.0  # out of range, not a real spike
        flags = check_spikes('S03', rows)
        assert not any(f['channel'] == 'temp_c' for f in flags)

    def test_empty_rows_returns_empty(self):
        assert check_spikes('S01', []) == []


class TestCheckStepChanges:
    def _make_step_rows(self, pre_val, post_val, pre_count=10, post_count=20):
        rows = []
        for i in range(pre_count):
            rows.append({
                'timestamp_utc': BASE + timedelta(minutes=i*10),
                'temp_c': 10.0, 'rh_pct': 50.0,
                'pressure_hpa': pre_val,
                'wind_kmh': 5.0, 'wind_dir_deg': 180.0, 'rain_mm': 0.0, 'ghi_wm2': 0.0,
            })
        for i in range(post_count):
            rows.append({
                'timestamp_utc': BASE + timedelta(minutes=(pre_count+i)*10),
                'temp_c': 10.0, 'rh_pct': 50.0,
                'pressure_hpa': post_val,
                'wind_kmh': 5.0, 'wind_dir_deg': 180.0, 'rain_mm': 0.0, 'ghi_wm2': 0.0,
            })
        return rows

    def test_persistent_pressure_step_detected(self):
        rows = self._make_step_rows(830.0, 836.5)  # +6.5 hPa step
        flags = check_step_changes('S02', rows)
        assert any(f['channel'] == 'pressure_hpa' for f in flags)
        assert any(f['action'] == 'correct' for f in flags)

    def test_small_step_not_flagged(self):
        rows = self._make_step_rows(830.0, 831.0)  # +1 hPa -- below threshold
        flags = check_step_changes('S02', rows)
        assert not any(f['channel'] == 'pressure_hpa' for f in flags)

    def test_step_after_gap_not_flagged(self):
        rows = self._make_step_rows(830.0, 846.5)
        # Inject a large gap before the step
        rows[10]['timestamp_utc'] = BASE + timedelta(minutes=10*10 + 200)
        flags = check_step_changes('S02', rows)
        assert not any(f['channel'] == 'pressure_hpa' and f['action'] == 'correct' for f in flags)

    def test_note_contains_correction_value(self):
        rows = self._make_step_rows(830.0, 836.5)
        flags = check_step_changes('S02', rows)
        pres_flags = [f for f in flags if f['channel'] == 'pressure_hpa']
        assert len(pres_flags) == 1
        assert 'offset' in pres_flags[0]['note']
