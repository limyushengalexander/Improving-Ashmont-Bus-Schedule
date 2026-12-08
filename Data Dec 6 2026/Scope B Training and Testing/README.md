# Scope B training and held-out inputs

December 6, 2026 · Ashmont transfers from Routes 22 and 23 to Route 215 · Dataset C

Both robust approaches use the same **410 training observations**. The Route 23 candidate P95 upper bound is **17 minutes** on these ten days. The earlier full-month calculation gave 18 minutes. Route 22 rounds to 18 minutes in both calculations. These are candidate bounds for future experiments. Schedule optimization and timetable performance evaluation are pending.

## Frozen split

| Sample | October dates in 2026 | Route 22 | Route 23 | Total |
| --- | --- | ---: | ---: | ---: |
| Training | 2, 5, 6, 8, 9, 13, 14, 15, 19, 23 | 180 | 230 | 410 |
| Held out | 26, 28, 29, 30 | 72 | 92 | 164 |

Each of the 14 dates has exactly 18 usable Route 22 estimates and 23 usable Route 23 estimates. The ten training days supply both the route percentiles and the ten historical training vectors. Held-out daily statistics and scenario vectors are written separately. The full-month statistics had already been examined when the dates were designated, so this is a **retrospective held-out evaluation**. No held-out performance entered calibration.

## Approach A · Candidate boxes

| Candidate | Route 22 range (minutes) | Route 23 range (minutes) | Scenarios |
| --- | ---: | ---: | ---: |
| Nominal | 0 | 0 | 1 |
| P75 | 0 to 11 | 0 to 10 | 132 |
| P90 | 0 to 15 | 0 to 15 | 256 |
| P95 | 0 to 18 | 0 to 17 | 342 |
| Two-sided P05–P95 | −3 to 18 | −9 to 17 | 594 |

| Training percentile in seconds | Route 22 | Route 23 |
| --- | ---: | ---: |
| P05 | −173.40 | −502.05 |
| P25 | 113.25 | −126.75 |
| P75 | 623.00 | 547.00 |
| P90 | 868.40 | 848.90 |
| P95 | 1,021.35 | 987.95 |

Percentiles use linear interpolation at position `(n − 1) × p` in the sorted, zero-indexed delay series. The raw observations stay in whole seconds. For the box only, divide the percentile by 60, round upper limits up and lower limits down. Count every integer minute, including both endpoints. For example, Route 23's P95 is 987.95 seconds (16.466 minutes), and the P95 box contains 19 × 18 = 342 delay pairs. These marginal percentiles describe individual trip delays. Applying a common delay to all trips on a route is a controlled timetable stress test.

## Approach B · Historical scenario tables

Each scenario row contains 41 **signed delay values in seconds**, in the order of the October 15 Scope A incoming file. For example, `R22_160500` is the Route 22 opportunity scheduled at 16:05:00. The pair of route and scheduled clock uniquely identifies a nominal column, including when both routes arrive at the same time. The long arrival tables also give the exact Scope A opportunity ID and its one-based index.

The training table has 11 rows: one explicitly labeled all-zero nominal pattern, followed by ten historical days. The nominal row has no service date. The held-out table contains only the four test days. Negative values retain early arrivals. Reading a historical row from left to right reproduces the 41 individual arrivals on that day after adding each delay to its scheduled time.

## Verification and qualifications

An independent read-back matched all 574 exported observations to Dataset C and checked all 615 matrix cells (574 observed delays and 41 nominal zeros). The route summaries, daily statistics, excluded-day counts, candidate boxes and file hashes also reconciled. No preparation discrepancies were found.

- **Trip identity.** The preparation reconstructs date-active GTFS service across nine feed archives and checks the 41 incoming trips against the Scope A October 15 file. Each Dataset C row must agree with its dated GTFS trip ID, terminal stop and stop sequence. Matching the route and scheduled arrival clock locates a nominal opportunity. To accept the match, the script also requires the same route pattern and the same ordered stops and scheduled arrival/departure times throughout the trip. All 861 scheduled slots were checked, including the eight with missing terminal estimates.
- **Different trip IDs.** For October 2, 9, 23 and 30, all 41 dated IDs differ from their nominal equivalents, accounting for 123 training and 41 held-out observations. The same change occurs on October 16, an excluded date. The dated and nominal IDs are kept in separate columns. No ambiguous or inconsistent matches were found.
- **Arrival values.** Each prepared arrival was checked against the selected Dataset C time, its source, the display clock and the difference between estimated and scheduled seconds. The training sample contains 397 monthly records and 13 qualified LAMP fallbacks. The held-out sample contains 161 monthly records and three fallbacks. The monthly source has precedence. Each supplement uses the previously qualified terminal estimate derived from the last recorded in-transit timestamp.
- **Endpoint uncertainty.** The monthly terminal clock serves as a proxy for arrival. Its endpoint-specific definition, the physical arrival accuracy of the fallback timestamps, and the exact LAMP build/export provenance remain qualified. Previously documented cross-source disagreements remain in the validation record. The observations are operational estimates of bus timing. Future transfer-wait calculations would also assume that Route 215 follows its evaluated timetable. See the [original data-validation findings](../Scope_B_Final_Data_Validation.md).
- **Incomplete dates.** October 1, 7, 16, 20, 21, 22 and 27 contained 279 estimates across 287 scheduled opportunities. October 22 lacked two Route 22 estimates. Each other incomplete date lacked one. The missing Route 22 18:12 observation recurs on October 7 and 16. Requiring a complete 41-trip vector also excludes 279 usable observations from primary calibration. If incomplete days reflect different service or recording conditions, the ten-day percentiles and observed patterns may be unrepresentative. The direction of any bias is unknown. No missing estimate was imputed. See the [counts by excluded date](excluded_incomplete_days.csv) and [original missing-observation audit](../Scope_B_Missing_Observations.csv).

## Files and units

| Files | Contents |
| --- | --- |
| [Training arrivals](training_arrivals.csv) · [Held-out arrivals](heldout_arrivals.csv) | One row per dated opportunity. The estimated arrival, scheduled arrival and signed delay are in service-day seconds. The local clocks, identifiers, dated feed and Dataset C source are retained. |
| [Training route statistics](training_route_statistics.csv) | Counts, mean, median, sample standard deviation, minimum, P05/P25/P75/P90/P95, maximum, interquartile range and early/on-time/late counts and proportions. All durations are in seconds. |
| [Training daily statistics](training_daily_route_statistics.csv) · [Held-out daily statistics](heldout_daily_route_statistics.csv) | One route per date. IQR is P75 minus P25. Early means a negative signed delay, exactly on time means zero and late means positive. Proportions use that date and route’s usable arrivals as denominator. |
| [Approach A boxes](approach_a_candidate_boxes.csv) | Inclusive integer-minute limits for the two routes and scenario counts. |
| [Historical training scenarios](historical_training_scenarios.csv) · [Historical held-out scenarios](historical_heldout_scenarios.csv) | One pattern per row, with route and nominal clock in each delay-column header. |
| [Freeze manifest](freeze_manifest.json) | Dates, counts, SHA-256 of Dataset C and SHA-256 of every prepared CSV. |

## Reproduction

Use Python 3.11 or later with its standard library. Keep this folder inside `Data Dec 6 2026`. The preparation reads `Scope_B_Combined_Arrivals.csv`, the original `scope_b_reference.py` GTFS calendar helpers, and the nine October GTFS archives dated 01, 02, 07, 09, 12, 14, 20, 23 and 27. The October 14 ZIP may be in the project root. The nominal reference is `MBTA_All_In_One_Validated_ScopeA_2026-11-22/model/inputs/incoming.csv` in the project. No network downloads or external Python packages are required.

From this folder, run:

```powershell
python -B prepare.py --verify
```

This rebuilds the tables from the inputs in a temporary directory, verifies the signed observations and scenario cells, and compares every CSV and the manifest byte for byte with this freeze. A changed or missing file causes verification to fail. To reproduce the files in a new directory, use:

```powershell
python -B prepare.py --output-dir reproduced
```

The driver [prepare.py](prepare.py) handles the split, source checks, scenario alignment and hashes. [nominal_identity.py](nominal_identity.py) verifies GTFS identity. [training_statistics.py](training_statistics.py) calculates summaries and candidate bounds. The preparation refuses to overwrite an existing frozen file with different content.
