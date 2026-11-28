# DECISIONS.md

### 01. The technician visit

Send the technician to **S05 (Eastside Rec Centre)** -- two faults require a site visit.

**Broken humidity sensor.** RH values exceed 100 % from 7 March 12:10 (451 readings over 3.5 days). A volunteer note on 10 March records "humidity says 100 all week," corroborating the fault. No remote fix is possible.

**GPS mismatch.** All 983 GPS fixes report lat 39.754 N; the install sheet gives 39.570 N -- 20.5 km apart. The longitude is correct. Only an on-site visit can determine which coordinate is wrong.

**Why not S07?** S07's wind dropped 85 % after an anemometer brand-swap on 26 March, but that fault is under three weeks old and affects only wind. S05's humidity fault is five weeks old and affects a primary climate variable; S05 also has the GPS check. S05 is the higher priority.

---

### 02. Least certain decision

**Flag: S04 rain_mm blocked from 1 March through 2 April.**

The gauge was confirmed blocked when cleaned on 2 April (leaves and a bird nest). It had still recorded 21.2 mm across 72 intervals, so it was not fully sealed -- partial blockage causing underreporting is the most likely explanation. The start date is unknown; the flag conservatively covers the whole dataset.

**What would settle it:** a note or photo from an earlier visit confirming the gauge was clear on a specific date.

---

### 03. Where the AI was wrong

The AI suggested detecting step-changes by comparing rolling means before and after the step. I implemented this. The checker then flagged S08's temperature at the moment data resumed after a 35-hour gap (-0.3 C before, +16.0 C after) as a calibration offset. A mean comparison cannot distinguish a real weather change from a hardware shift.

I caught it because the step timestamp matched the gap flag on the same station. Fix: suppress step detection at any row following a timestamp gap exceeding GAP_THRESHOLD_MIN. The S08 false positive disappeared; the genuine S02 pressure step (from an uncalibrated board swap) was still detected.

---

### 04. Scaling to 500 stations

Three things would need to change (none currently implemented):

1. **Maintenance log parsing.** Events are hard-coded for this pack. At 500 stations, the log must be parsed automatically by date and station-ID patterns.
2. **Parallelism.** Sequential processing of 500 stations is slow; parallel execution (e.g. multiprocessing.Pool) reduces wall time proportionally.
3. **Priority scoring.** Each flag needs a severity score so high-priority alerts surface without human review of every row.

I would refuse to automate the final decision on which stations to include in a climate summary -- that judgment requires contextual knowledge no automated check can substitute for.

---

### 05. By hand: solar noon at S04 on 20 March 2025

**S04:** lat 39.754 N, lon -105.146 (105.146 W). Day of year: 79.

B = 2pi x (79-1)/365 = **1.3427 rad**

Equation of Time (Spencer 1971):
EoT = 229.18 x (0.000075 + 0.001868 cos B - 0.032077 sin B - 0.014615 cos 2B - 0.04089 sin 2B) = **-8.17 min**

Longitude correction = 4 x 105.146 = **420.58 min**

Solar noon UTC = 720 - EoT - 4*lon = 720 + 8.17 + 420.58 = **1148.75 min = 19:08 UTC** (~12:08 MST)

**Useful here:** GHI should peak near solar noon (~19:00 UTC at this longitude). After S06's battery swap, timestamps were stored 6 h behind UTC, shifting the apparent GHI peak to ~13:00. The solar noon calculation was an early indicator of the clock error before GPS drift measurement confirmed it.
