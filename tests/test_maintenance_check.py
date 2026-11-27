"""Unit tests for checks/maintenance_check.py"""
import pytest
from datetime import datetime, timedelta
from checks.maintenance_check import check_maintenance, MAINTENANCE_FLAGS

BASE     = datetime(2025, 3, 1, 0, 0)
END_TS   = datetime(2025, 4, 11, 23, 50)
VALID_ACTIONS = {'exclude', 'correct', 'keep'}
REQUIRED_COLS = {'station_id', 'channel', 'start_utc', 'end_utc', 'issue', 'action', 'note'}


def _rows(n=10):
    return [{'timestamp_utc': BASE + timedelta(minutes=i*10)} for i in range(n)]


class TestCheckMaintenance:

    def test_station_not_in_flags_returns_empty(self):
        # S01, S02, S03 have no maintenance flags in MAINTENANCE_FLAGS
        for sid in ['S01', 'S02', 'S03']:
            assert check_maintenance(sid, _rows(), END_TS) == [], sid

    def test_s04_returns_two_flags(self):
        flags = check_maintenance('S04', _rows(), END_TS)
        assert len(flags) == 2

    def test_s07_returns_one_flag(self):
        flags = check_maintenance('S07', _rows(), END_TS)
        assert len(flags) == 1

    def test_all_flags_have_required_columns(self):
        for sid in ['S04', 'S07']:
            flags = check_maintenance(sid, _rows(), END_TS)
            for f in flags:
                missing = REQUIRED_COLS - set(f.keys())
                assert missing == set(), 'Missing columns %s for %s' % (missing, sid)

    def test_all_actions_are_valid(self):
        for sid in ['S04', 'S07']:
            flags = check_maintenance(sid, _rows(), END_TS)
            for f in flags:
                assert f['action'] in VALID_ACTIONS, 'Invalid action %r for %s' % (f['action'], sid)

    def test_s04_channels_are_temp_and_rain(self):
        flags = check_maintenance('S04', _rows(), END_TS)
        channels = {f['channel'] for f in flags}
        assert 'temp_c' in channels
        assert 'rain_mm' in channels

    def test_s07_channel_is_wind(self):
        flags = check_maintenance('S07', _rows(), END_TS)
        assert flags[0]['channel'] == 'wind_kmh'

    def test_s04_rain_action_is_exclude(self):
        flags = check_maintenance('S04', _rows(), END_TS)
        rain_flag = next(f for f in flags if f['channel'] == 'rain_mm')
        assert rain_flag['action'] == 'exclude'

    def test_s04_temp_action_is_keep(self):
        flags = check_maintenance('S04', _rows(), END_TS)
        temp_flag = next(f for f in flags if f['channel'] == 'temp_c')
        assert temp_flag['action'] == 'keep'

    def test_s07_wind_action_is_correct(self):
        flags = check_maintenance('S07', _rows(), END_TS)
        assert flags[0]['action'] == 'correct'

    def test_open_ended_flag_uses_end_timestamp(self):
        # S04 temp_c and S07 wind_kmh have end_utc_str=None
        custom_end = datetime(2025, 4, 5, 12, 0)
        s04_flags = check_maintenance('S04', _rows(), custom_end)
        temp_flag = next(f for f in s04_flags if f['channel'] == 'temp_c')
        assert temp_flag['end_utc'] == custom_end

        s07_flags = check_maintenance('S07', _rows(), custom_end)
        assert s07_flags[0]['end_utc'] == custom_end

    def test_fixed_end_flag_uses_literal_date(self):
        # S04 rain_mm has end_utc_str='2025-04-02 10:00' -- not end_timestamp
        custom_end = datetime(2025, 4, 11, 23, 50)
        flags = check_maintenance('S04', _rows(), custom_end)
        rain_flag = next(f for f in flags if f['channel'] == 'rain_mm')
        assert rain_flag['end_utc'] == datetime(2025, 4, 2, 10, 0)
        # Must NOT equal custom_end
        assert rain_flag['end_utc'] != custom_end

    def test_s04_rain_start_is_dataset_start(self):
        flags = check_maintenance('S04', _rows(), END_TS)
        rain_flag = next(f for f in flags if f['channel'] == 'rain_mm')
        assert rain_flag['start_utc'] == datetime(2025, 3, 1, 0, 0)

    def test_s04_rain_end_is_cleanup_time(self):
        flags = check_maintenance('S04', _rows(), END_TS)
        rain_flag = next(f for f in flags if f['channel'] == 'rain_mm')
        assert rain_flag['end_utc'] == datetime(2025, 4, 2, 10, 0)

    def test_s04_temp_start_is_paint_date(self):
        flags = check_maintenance('S04', _rows(), END_TS)
        temp_flag = next(f for f in flags if f['channel'] == 'temp_c')
        assert temp_flag['start_utc'] == datetime(2025, 3, 15, 0, 0)

    def test_s07_wind_start_is_swap_date(self):
        flags = check_maintenance('S07', _rows(), END_TS)
        assert flags[0]['start_utc'] == datetime(2025, 3, 26, 0, 0)

    def test_rain_note_mentions_underreporting_not_confirmed_loss(self):
        flags = check_maintenance('S04', _rows(), END_TS)
        rain_flag = next(f for f in flags if f['channel'] == 'rain_mm')
        note = rain_flag['note'].lower()
        # Safeguard: note must say underreported/likely, not confirmed/actual
        assert 'likely' in note or 'estimate' in note or 'likely underreport' in note
        # Must NOT claim confirmed rainfall loss
        assert 'confirmed' not in note or 'confirmed rainfall' not in note

    def test_temp_note_mentions_possible_bias_not_confirmed(self):
        flags = check_maintenance('S04', _rows(), END_TS)
        temp_flag = next(f for f in flags if f['channel'] == 'temp_c')
        note = temp_flag['note'].lower()
        assert 'possible' in note or 'potential' in note or 'may' in note

    def test_wind_note_mentions_recalibration(self):
        flags = check_maintenance('S07', _rows(), END_TS)
        note = flags[0]['note'].lower()
        assert 'recalib' in note or 'calibrat' in note

    def test_station_id_in_flag_matches_input(self):
        for sid in ['S04', 'S07']:
            flags = check_maintenance(sid, _rows(), END_TS)
            for f in flags:
                assert f['station_id'] == sid

    def test_empty_rows_handled_gracefully(self):
        # Empty rows should not crash -- end_timestamp is passed separately
        flags = check_maintenance('S04', [], END_TS)
        assert len(flags) == 2  # still emits flags based on MAINTENANCE_FLAGS

    def test_maintenance_flags_constant_has_expected_entries(self):
        # Structural test: MAINTENANCE_FLAGS must have exactly 3 entries
        assert len(MAINTENANCE_FLAGS) == 3
        sids = [f[0] for f in MAINTENANCE_FLAGS]
        assert sids.count('S04') == 2
        assert sids.count('S07') == 1
