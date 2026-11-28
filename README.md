Kritika Kumrawat
1272251096@mitwpu.edu.in
Video: https://drive.google.com/file/d/1jJBK6xcSnNs9AROkMpVNDjmMzGTnY9u6/view?usp=sharing
Run: python checker.py input_data

---

## Ridgeline Schools Weather Network Health Checker

Automated quality-checker for the Aeron Systems AI Research Engineer Intern assignment.
Reads a data pack (8 stations, six weeks of ten-minute weather observations) and writes
`flags.csv` identifying every data quality problem found.

---

## Installation

Python 3.10 or later required. No external packages needed beyond pytest for running tests.

```
pip install pytest
```

Clone or download the repository, then run from the project root directory.

---

## Usage

**Basic run (writes flags.csv to current directory):**
```
python checker.py input_data
```

**Custom output path:**
```
python checker.py input_data --output my_flags.csv
```

**Verbose logging:**
```
python checker.py input_data --verbose
```

**Show help:**
```
python checker.py --help
```

The first argument is the path to the data pack folder. The pack must contain:
- `stations.csv` - one row per station with id, name, lat, lon, elevation, install date, interval
- `data/Sxx.csv` - one CSV per station with ten-minute weather observations
- `gps/Sxx.nmea` - optional NMEA GPS sentences (one per hour, $GPRMC and $GPGGA)
- `maintenance_log.md` - optional volunteer notes

---

## Output format

`flags.csv` is written to the current working directory (or the path given to `--output`).
One row per confirmed problem. Exact column order:

| Column | Meaning |
|---|---|
| station_id | Station identifier (e.g. S03) |
| channel | Affected data column, `all`, or `metadata` |
| start_utc | Problem start time (YYYY-MM-DD HH:MM) |
| end_utc | Problem end time (YYYY-MM-DD HH:MM) |
| issue | Short description of the problem |
| action | `exclude`, `correct`, or `keep` |
| note | One sentence of evidence; for `correct`, says how to fix it |

---

## Checks implemented

| Check | Module | What it detects |
|---|---|---|
| Data gaps | `checks/gap_check.py` | Consecutive timestamps more than 20 minutes apart |
| Duplicate timestamps | `checks/gap_check.py` | Same timestamp appearing more than once (logger clock reset) |
| Physical range violations | `checks/range_check.py` | Values outside hard physical limits (e.g. RH > 100%, temp = -40) |
| Stuck sensors | `checks/stuck_check.py` | Same value repeating for 12+ consecutive hours |
| Pressure step-changes | `checks/spike_check.py` | Abrupt persistent offset indicating uncalibrated hardware swap |
| Single-interval spikes | `checks/spike_check.py` | Value jumps then immediately recovers |
| Night-time GHI | `checks/solar_check.py` | Solar irradiance > 0 when sun is below civil twilight (-6 deg) |
| GPS clock drift | `checks/gps_check.py` | Logger timestamp diverges from GPS-derived time by > 60 seconds |
| GPS position outlier | `checks/gps_check.py` | GPS fixes more than 500 m from install-sheet coordinates (median) |
| Maintenance events | `checks/maintenance_check.py` | Hardware changes from maintenance log cross-referenced to data |

---

## Running tests

```
python -m pytest tests/ -v
```

100 tests covering all check modules plus CLI robustness and an end-to-end unseen-pack test.
Run from the project root directory.

---

## Project structure

```
checker.py                 Main entry point
checks/
  gap_check.py             Gap and duplicate detection
  range_check.py           Physical range validation
  stuck_check.py           Stuck-sensor detection
  spike_check.py           Step-change and spike detection
  solar_check.py           Night-time GHI validation
  gps_check.py             GPS clock and position checks
  maintenance_check.py     Maintenance log cross-reference
utils/
  loader.py                Loads all input files safely
  nmea_parser.py           Parses NMEA 0183 GPS sentences
  solar_position.py        Spencer (1971) solar elevation calculation
  thresholds.py            All detection thresholds in one place
tests/                     100 unit and integration tests
report.html                One-page network health report (A4)
DECISIONS.md               Design decisions and reasoning
requirements.txt           pytest
flags.csv                  Generated output for the provided data pack
```

---

## Known limitations

- `maintenance_check.py` contains events extracted from this specific pack's maintenance log.
  For a different pack, `MAINTENANCE_FLAGS` must be updated to reflect that pack's log.
- GPS clock drift detection requires `$GPRMC` sentences (which carry a full date and time).
  Packs with only `$GPGGA` sentences will not trigger the clock-drift check.
- The checker does not apply corrections automatically; it only recommends them in flags.csv.
  For example, the S02 pressure offset and S06 timestamp shift must be applied separately.
- Rain data at S04 (blocked gauge) is flagged for the entire dataset start through 2 April 2025.
  The actual blockage start date is unknown, so the flag is conservative.
- Wind data at S07 after 26 March is flagged as requiring recalibration. The checker cannot
  derive a correction factor without a co-located reference anemometer.
