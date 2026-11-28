import pytest
import csv
from datetime import datetime, timedelta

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


class TestEndToEndUnseenPack:

    def test_run_all_checks_unseen_pack(self, tmp_path):
        """
        End-to-end: checker works on a pack with non-S0x station IDs,
        an optional missing GPS file, and a known injected anomaly.
        Satisfies the assignment requirement: must work on another pack
        in the same format.
        """
        (tmp_path / "data").mkdir()
        (tmp_path / "gps").mkdir()

        stations_txt = (
            "station_id,name,lat,lon,elevation_m,installed,logger_interval_min\n"
            "X01,Alpha,51.5,-0.1,120,2024-01-01,10\n"
            "X02,Beta,51.3,-0.3,80,2024-01-01,10\n"
        )
        (tmp_path / "stations.csv").write_text(stations_txt)

        hdr = "timestamp_utc,temp_c,rh_pct,pressure_hpa,wind_kmh,wind_dir_deg,rain_mm,ghi_wm2\n"
        t0 = datetime(2025, 6, 1, 0, 0)

        # X01: clean 24h of data
        x01 = [hdr]
        for i in range(144):
            ts = (t0 + timedelta(minutes=i * 10)).strftime("%Y-%m-%d %H:%M")
            ghi = 400.0 if 6 <= (i * 10 // 60) <= 18 else 0.0
            x01.append("%s,%.2f,55.0,1013.0,6.0,180,0.0,%.1f\n" % (ts, 15.0 + i * 0.01, ghi))
        (tmp_path / "data" / "X01.csv").write_text("".join(x01))

        # X02: inject temp=85 (DS18B20 error code) at row 10
        x02 = [hdr]
        for i in range(144):
            ts = (t0 + timedelta(minutes=i * 10)).strftime("%Y-%m-%d %H:%M")
            temp = 85.0 if i == 10 else 15.0
            ghi = 400.0 if 6 <= (i * 10 // 60) <= 18 else 0.0
            x02.append("%s,%.2f,55.0,1013.0,6.0,180,0.0,%.1f\n" % (ts, temp, ghi))
        (tmp_path / "data" / "X02.csv").write_text("".join(x02))

        # GPS for X01 only; X02.nmea absent (GPS is optional per pack README)
        gprmc_sentence = "$GPRMC,000000.00,A,5130.0000,N,00006.0000,W,0.0,0.0,010624,,,A*42"
        gps_lines = []
        for h in range(24):
            lt = (t0 + timedelta(hours=h)).strftime("%Y-%m-%d %H:%M:%S")
            gps_lines.append("%s,%s\n" % (lt, gprmc_sentence))
        (tmp_path / "gps" / "X01.nmea").write_text("".join(gps_lines))
        # X02.nmea intentionally absent

        (tmp_path / "maintenance_log.md").write_text("# log\n")

        from checker import run_all_checks, write_flags_csv
        flags = run_all_checks(str(tmp_path))
        out_path = str(tmp_path / "flags.csv")
        write_flags_csv(flags, out_path)

        with open(out_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            result_cols = list(reader.fieldnames)
            result_rows = list(reader)

        # Schema
        expected_cols = ["station_id", "channel", "start_utc", "end_utc", "issue", "action", "note"]
        assert result_cols == expected_cols

        # Uses pack station IDs, not hardcoded originals
        output_sids = {r["station_id"] for r in result_rows}
        assert output_sids.issubset({"X01", "X02"})
        assert "S01" not in output_sids

        # Injected temp=85 on X02 caught as range violation
        x02_temp = [r for r in result_rows
                    if r["station_id"] == "X02"
                    and r["channel"] == "temp_c"
                    and "range" in r["issue"].lower()]
        assert len(x02_temp) >= 1

        # All actions valid
        valid = {"exclude", "correct", "keep"}
        assert all(r["action"] in valid for r in result_rows)
