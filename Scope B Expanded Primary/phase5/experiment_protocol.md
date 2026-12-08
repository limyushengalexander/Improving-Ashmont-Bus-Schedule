# Expanded 16/5 primary experiment protocol

Each of the six experiments selects one fixed timetable. The models use 41 equally weighted scheduled transfer opportunities, with 18 on Route 22 and 23 on Route 23. Readiness is incoming scheduled arrival plus signed scenario delay plus 180 seconds. The earliest Route 215 departure at or after readiness determines the modeled wait. All 37 departures are eligible, including evening service. Route 215 follows the chosen timetable in every scenario.

| Experiment | Route 22 delay in minutes | Route 23 delay in minutes | Scenarios |
|---|---|---|---:|
| Nominal | 0 | 0 | 1 |
| P75 | 0 to 11 | 0 to 9 | 120 |
| P90 | 0 to 15 | 0 to 15 | 256 |
| P95 | 0 to 18 | 0 to 18 | 361 |
| Two-sided P05–P95 | −4 to 18 | −9 to 18 | 644 |
| Historical | Trip-specific signed delays in seconds | Same historical day | 16 training days plus nominal |

The route-level sets use whole-minute Cartesian grids. Calibration uses the 283 available Route 22 and 366 available Route 23 training estimates. The 7 imputed training endpoints enter only the historical training patterns. One of those fills is the ambiguous October 7 Route 22 18:12 arrival, centrally estimated at 18:20:45. Source data and confidence flags accompany the frozen inputs.

The common objective minimizes the largest scenario-average waiting time. Each scenario has 41 opportunities, so minimizing its worst total in integer seconds gives the same ordering. Dividing that total by 2,460 converts it to minutes per opportunity. For a fixed timetable in a Cartesian box, the total is a sum of a Route 22 contribution and a Route 23 contribution. The two maximizing route delays can occur together, so the sum of their separate maxima equals the maximum over all delay pairs. The historical model retains the 41 delays together in their daily pattern.

The established selection rule orders exact optimal timetables by the number of moved departures, then by total absolute shift in minutes, then by the signed shift vector in ascending lexicographic order. Vector order is 16:20, 16:50, 17:20, 17:50, 18:20, 18:52. The original six shift domains, twelve vehicle links and seven headways apply to each selected timetable.

Verification requires an optimal JuMP/HiGHS result, agreement of the bound and the objective with integer enumeration, membership of the solver's timetable in the exact optimal set, and earliest-catch and operating checks on the preferred timetable. Each box is checked explicitly against route-wise maximization for every feasible timetable. After all six pass, the timetable register, verification summary and evidence hashes are sealed together.

Phase 6 uses only fixed timetables. The main comparisons use the published timetable, Scope A, and the original and expanded P95 and historical choices. The other box choices and the simple heuristics go in supporting tables. Common conditions include nominal, the expanded P95 box, the same historical training patterns, the four complete October 26/28/29/30 dates, and the full October 26–30 week. The four-day and five-day means weight each of the 41 opportunities per day equally. Report worst daily mean, longest individual wait and magnitude of timetable edits alongside averages. Test performance plays no role in model calibration, imputation or tie resolution.
