"""
thresholds.py
=============
Single source of truth for all detection thresholds used by the checker.
Every check module imports from here ? no magic numbers elsewhere.

Rationale for each value is documented inline.
"""

# ---------------------------------------------------------------------------
# Physical range bounds (hard limits ? values outside are physically impossible)
# ---------------------------------------------------------------------------
# Temperature: Colorado Front Range, all seasons, all elevations in this network.
# ERA5 historical extremes for this region: ~-30?C to +40?C.
# We use slightly wider bounds to avoid false positives from unusual events.
TEMP_MIN_C = -35.0      # below this: sensor failure (e.g. DS18B20 returns -40 as error code)
TEMP_MAX_C = 60.0       # above this: sensor failure (e.g. DS18B20 returns 85 as error code)

# Relative humidity: physically 0?100 %. Sensors sometimes saturate and report >100.
RH_MIN_PCT = 0.0
RH_MAX_PCT = 100.0      # >100 = sensor saturated or broken

# Pressure: station-level (not sea-level). Range covers all network elevations (1437?2913 m).
# At 2913 m, standard pressure ~700 hPa; at 1437 m ~850 hPa. Add ?50 hPa for weather events.
PRESSURE_MIN_HPA = 650.0
PRESSURE_MAX_HPA = 900.0

# Wind speed: 10-minute mean. Max recorded gust in Colorado ~180 km/h; mean wind far lower.
WIND_MIN_KMH = 0.0
WIND_MAX_KMH = 150.0    # mean wind >150 km/h for 10 min is physically extraordinary

# Wind direction: 0?360 degrees (compass bearing from).
WIND_DIR_MIN_DEG = 0
WIND_DIR_MAX_DEG = 360

# Rain: tipping bucket, 0.2 mm resolution. Negative rain is impossible.
# Max 10-min rain: extreme convective events in Colorado ~10?15 mm per 10 min.
RAIN_MIN_MM = 0.0
RAIN_MAX_MM = 50.0      # >50 mm in 10 min would be an extraordinary world record

# Global horizontal irradiance: 0 at night; theoretical max at top-of-atmosphere ~1361 W/m2,
# surface max with diffuse included can reach ~1200 W/m2 on rare days.
GHI_MIN_WM2 = 0.0
GHI_MAX_WM2 = 1400.0

# ---------------------------------------------------------------------------
# Stuck-sensor detection
# ---------------------------------------------------------------------------
# A sensor is "stuck" if the same value repeats for this many consecutive intervals.
# 10-min intervals: 6 = 1 hour, 72 = 12 hours, 144 = 24 hours.
STUCK_MIN_RUNS = 72     # 12 consecutive identical readings = 2 hours minimum to flag
                        # Exception: rain=0 and wind=0 are legitimately stuck; handled per-channel.

# Channels where zero-stuck is NOT flagged (legitimately zero for long periods)
STUCK_ALLOW_ZERO = {"rain_mm", "wind_kmh"}

# ---------------------------------------------------------------------------
# Step-change detection (abrupt sensor offset)
# ---------------------------------------------------------------------------
# Flag a step-change if the difference between consecutive readings exceeds this,
# AND the offset persists (not a spike that recovers).
STEP_TEMP_C = 10.0          # 10?C jump in one 10-min interval is implausible
STEP_PRESSURE_HPA = 5.0     # 5 hPa jump in one interval = ~400 m altitude change, implausible
STEP_RH_PCT = 40.0          # 40% RH jump in one interval

# Minimum number of intervals the new level must persist to be called a step (not a spike)
STEP_PERSIST_MIN = 6        # must persist for at least 1 hour

# ---------------------------------------------------------------------------
# GPS clock drift
# ---------------------------------------------------------------------------
# Maximum acceptable difference between the logger timestamp and the GPS-derived time.
GPS_CLOCK_DRIFT_SECONDS = 60    # >60 s drift indicates the logger clock is drifting

# ---------------------------------------------------------------------------
# GPS position outlier
# ---------------------------------------------------------------------------
# Maximum acceptable distance (metres) between GPS fix and install-sheet position.
# Normal GPS scatter for a stationary receiver: <30 m. We use 500 m to allow for
# install-sheet rounding and occasional multi-path.
GPS_POSITION_OUTLIER_M = 500.0

# ---------------------------------------------------------------------------
# Duplicate timestamp detection
# ---------------------------------------------------------------------------
# A timestamp gap larger than this (minutes) is a data gap worth flagging.
GAP_THRESHOLD_MIN = 20      # more than 2 missing intervals = flag

# ---------------------------------------------------------------------------
# Solar / GHI checks
# ---------------------------------------------------------------------------
# Flag GHI > 0 when the solar elevation angle is below this threshold.
# Negative means sun is below horizon. We allow a small margin for dawn/dusk scatter.
GHI_NIGHT_SOLAR_ELEV_DEG = -6.0    # civil twilight boundary; below this, GHI must be 0
GHI_NIGHT_MAX_WM2 = 10.0           # tolerance ? small values may be sensor noise
