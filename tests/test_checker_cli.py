import pytest

SHDR = (
    'station_id,name,lat,lon,elevation_m,installed,logger_interval_min\n'
    'T01,Test,40.0,-105.0,1600,2024-01-01,10\n'
)


class TestValidatePackStructure:

    def test_valid_pack_passes(self, tmp_path):
        (tmp_path / 'stations.csv').write_text(SHDR)
        d = tmp_path / 'data'
        d.mkdir()
        (d / 'T01.csv').write_text('timestamp_utc,temp_c\n')
        from checker import validate_pack_structure
        assert validate_pack_structure(str(tmp_path)) is None

    def test_missing_stations_csv_exits_1(self, tmp_path):
        (tmp_path / 'data').mkdir()
        from checker import validate_pack_structure
        with pytest.raises(SystemExit) as exc:
            validate_pack_structure(str(tmp_path))
        assert exc.value.code == 1

    def test_missing_data_dir_exits_1(self, tmp_path):
        (tmp_path / 'stations.csv').write_text(SHDR)
        from checker import validate_pack_structure
        with pytest.raises(SystemExit) as exc:
            validate_pack_structure(str(tmp_path))
        assert exc.value.code == 1

    def test_missing_data_does_not_exit_0(self, tmp_path):
        (tmp_path / 'stations.csv').write_text(SHDR)
        from checker import validate_pack_structure
        with pytest.raises(SystemExit) as exc:
            validate_pack_structure(str(tmp_path))
        assert exc.value.code != 0

    def test_empty_data_dir_exits_1(self, tmp_path):
        (tmp_path / 'stations.csv').write_text(SHDR)
        (tmp_path / 'data').mkdir()
        from checker import validate_pack_structure
        with pytest.raises(SystemExit) as exc:
            validate_pack_structure(str(tmp_path))
        assert exc.value.code == 1

    def test_stations_csv_missing_error_logged(self, tmp_path, caplog):
        import logging
        (tmp_path / 'data').mkdir()
        from checker import validate_pack_structure
        with pytest.raises(SystemExit):
            with caplog.at_level(logging.ERROR):
                validate_pack_structure(str(tmp_path))
        msgs = [r.message for r in caplog.records if r.levelname == 'ERROR']
        assert msgs and 'station' in msgs[0].lower()

    def test_missing_data_dir_error_logged(self, tmp_path, caplog):
        import logging
        (tmp_path / 'stations.csv').write_text(SHDR)
        from checker import validate_pack_structure
        with pytest.raises(SystemExit):
            with caplog.at_level(logging.ERROR):
                validate_pack_structure(str(tmp_path))
        msgs = [r.message for r in caplog.records if r.levelname == 'ERROR']
        assert msgs and 'data' in msgs[0].lower()

    def test_bad_stations_csv_columns_exits_1(self, tmp_path):
        (tmp_path / 'stations.csv').write_text('wrong,cols\nv1,v2\n')
        d = tmp_path / 'data'
        d.mkdir()
        (d / 'T01.csv').write_text('timestamp_utc,temp_c\n')
        from checker import run_all_checks
        with pytest.raises(SystemExit) as exc:
            run_all_checks(str(tmp_path))
        assert exc.value.code == 1
