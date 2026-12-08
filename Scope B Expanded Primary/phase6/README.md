# Phase 6 · Common evaluation of frozen Route 215 timetables

The expanded historical timetable lowered the modeled mean wait from **15.62 to 14.95 minutes** on the four complete test days and from **15.65 to 14.90 minutes** across the five-day test week. The expanded P95 timetable provided the strongest protection of the six main timetables against common route-level delays, with a worst scenario mean of **15.68 minutes**. The two experiments address different delay patterns.

## Results for the six main timetables

Each cell reports minutes of waiting after a three-minute transfer allowance. “Worst day” is the largest of the daily means. Each daily mean gives equal weight to 41 incoming trips. “Longest wait” is the single largest modeled wait across the five days.

| Fixed timetable | On-time mean | Common P95 worst mean | Four complete days, mean | Four days, worst day | Five days, mean | Five days, worst day | Five days, longest wait |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Published MBTA | 13.51 | 16.51 | 15.62 | 16.32 | 15.65 | 16.32 | 31.10 |
| Scope A | 12.46 | 16.73 | 16.11 | 17.47 | 16.32 | 17.47 | 32.08 |
| Original P95 box | 14.66 | 15.68 | 15.78 | 16.71 | 15.57 | 16.71 | 32.75 |
| Original historical | 14.32 | 16.78 | 15.65 | 16.54 | 15.69 | 16.54 | 32.82 |
| Expanded P95 box | 14.66 | 15.68 | 15.78 | 16.71 | 15.57 | 16.71 | 32.75 |
| Expanded historical | 13.34 | 16.68 | 14.95 | 16.10 | 14.90 | 16.10 | 32.82 |

The four complete dates are October 26, 28, 29 and 30 (164 opportunities). The five-day result adds all 41 opportunities from Tuesday, October 27, giving 205 total. Tuesday's Route 23 trip scheduled at 18:19 has an imputed arrival of 18:49:38, based on upstream information. Terminal completion is unconfirmed for that trip. Its provenance and confidence flag appear in the opportunity-level data. The mean change between the four-day and five-day summaries reflects the addition of the entire Tuesday.

The expanded P95 timetable reduced the common grid's worst mean by **1.05 minutes** relative to Scope A and added **2.20 minutes** to the on-time mean. Original and expanded P95 produced the same six shifts. The expanded historical timetable added **0.88 minutes** to the Scope A on-time mean and reduced the common grid worst mean by **0.05 minutes**. It moved all six departures by 13 minutes in total absolute movement. Expanded P95 moved five by six minutes in total.

Over the five-day week the expanded historical timetable shortened 93 waits, lengthened 99 and left 13 unchanged relative to published service. The individual time savings outweighed the increases. Its longest wait was 32 minutes 49 seconds, compared with 31 minutes 6 seconds under published service. For 75 of 205 opportunities it produced a wait of at most ten minutes, compared with 68 for the published timetable. Both timetables missed their own nominal connection 49 times. These counts describe scheduled transfer opportunities. Passenger volumes could change the weighted result.

The higher historical training coverage changed the Approach B timetable. On the same 16 training dates, the old historical timetable's worst daily mean was 17.30 and the expanded timetable's was 15.99. On the same four complete test days their means were 15.65 and 14.95. The two experiments differ in their training dates and their handling of missing estimates. This comparison does not identify an isolated effect for imputation.

The training-data heuristic matched the Scope A nominal optimum. On the expanded P95 grid its worst mean exceeded the verified optimum by 0.41 minutes. Across the 17 expanded historical training scenarios including nominal, the difference was 0.51 minutes. All twelve optimizer–heuristic pairs have an own-set comparison in the supporting tables.

### Recommended shifts as the route-level stress range grows

The six entries below are whole minutes added to the published departures, in order from 16:20 to 18:52. Each row shows a verified Phase 5 decision scored on its own training set.

| Expanded uncertainty set | Six departure shifts (minutes) | Worst scenario mean wait (minutes) |
| --- | --- | ---: |
| P75 | +1, −2, −1, −2, 0, +1 | 15.10 |
| P90 | +1, −2, −1, +3, +3, +1 | 15.41 |
| P95 | +1, −1, −1, −2, +1, 0 | 15.68 |
| Two-sided | +1, −1, −1, −2, +1, 0 | 15.68 |

The four nested sets become progressively more demanding, but an individual departure's recommended shift can reverse direction. The 17:50 shift goes from two minutes earlier at P75 to three minutes later at P90, then back to two minutes earlier at P95. Allowing early arrivals in the two-sided set leaves the P95 timetable and worst-case score unchanged.

## How the replay works

1. Verify the archived original and expanded timetable digests, the solver verification tables and the pre-freeze heuristic evidence. Load the six shifts in chronological order at 16:20, 16:50, 17:20, 17:50, 18:20 and 18:52.
2. For each incoming opportunity, add its scenario delay in seconds to the scheduled arrival, then add the 180-second transfer allowance. Retain negative delays. Select the earliest of the 37 Route 215 trips departing at or after the resulting ready time. Equality permits boarding. Subtract ready time from departure time to obtain waiting seconds. The preceding departure must leave strictly before readiness.
3. Replay all 24 timetable labels on the same inputs. There are 13 distinct shift vectors. Repeated vectors have identical scores. The 665 distinct scenario inputs comprise the union of the box grids including nominal, the 16 training days, and the five held-out days. Nested grids and the two dated splits share scenarios. Each group’s summaries count only its own members.
4. Reproduce all twelve recorded optimizer and twelve heuristic training scores on their respective uncertainty sets in integer seconds. Verify the published and nominal-optimal control totals of 33,240 and 30,660 waiting seconds. Verify the original four held-out vectors match the expanded copies and all 205 expanded held-out delay cells match the individual arrival records.

**Comparison measures.** Each scenario contains 18 Route 22 and 23 Route 23 arrivals. “Short wait” means waiting at most 600 seconds after readiness. A “missed own nominal connection” means boarding a later Route 215 trip than the first catchable trip for the same incoming opportunity under that fixed timetable with zero incoming delay. Connecting to an earlier trip does not count as a miss. Comparisons of shorter, longer and unchanged waits match the published timetable on the same scenario and incoming trip. The nominal price of robustness is the change in mean nominal waiting relative to the Scope A optimum. A positive value for “P95 worst mean reduction” denotes a lower worst-case mean than Scope A on the expanded common P95 grid.

**Interpretation.** The 361 common P95 scenarios consider every whole-minute combination from 0 to 18 minutes independently for the two routes, applying the same shift to all trips of a route. The historical scenarios preserve individual early/late estimates and their within-day pattern. A uniform average across grid points describes the grid only. It does not estimate the probability of those route delays. The retrospective held-out evaluation uses October dates from a month whose descriptive statistics had already been inspected. Route 215 follows each selected timetable. Incoming times are endpoint estimates including qualified LAMP fallbacks and flagged imputations. These results describe hypothetical transfer waits; passenger boarding, measured passenger counts and real Route 215 delays remain unobserved in the replay.

The expanded timetables were frozen at 22:12:28 UTC on December 7, 2026. The evaluation manifest records the subsequent replay start and end, software versions, source hashes and output hashes. Test scores played no role in choosing the timetables, uncertainty bounds or imputed times.

## Files for Phase 7

| File | What it contains |
| --- | --- |
| [Main comparison](tables/main_comparison.csv) | Six preselected timetables, common P95 scores, training scores, both test periods, maximum waits and movements |
| [All fixed timetables](tables/all_fixed_timetables.csv) and [timetable provenance](tables/timetables.csv) | The same measures for the supplementary variants and all heuristics, plus all six shifts and their sources |
| [Scores by evaluation set](tables/set_scores.csv) | Both generations' grids, training subsets with and without nominal, and the two held-out summaries, including improved, worsened, unchanged, missed and short counts |
| [Daily held-out scores](tables/heldout_by_day.csv) and [held-out connections](tables/heldout_connections.csv) | Daily outcomes and individual ready times, connection trip IDs, waits, imputation flags and differences from published service |
| [Scenario scores](tables/scenario_scores.csv) and [group membership](tables/scenario_membership.csv) | Every common grid point and date, plus its inclusion in each evaluation set |
| [Heuristic benchmarks](tables/matched_heuristic_benchmarks.csv) | Frozen optimizer and training-derived chronological heuristic, each compared on the same optimization set |
| [Nominal and common-grid figure](figures/nominal_and_common_box.png) and [held-out week figure](figures/heldout_week.png) | Phase 7 figures for the six main schedules |
| [Execution manifest](evaluation_manifest.json) and [independent audit](independent_audit.json) | Recorded input/output hashes and replay provenance, plus an independent scalar check of the six main schedules and their 1,230 held-out connections |

## Reproduction

With the original project layout intact, run the following from this folder in the order shown. The replay reads both verified Phase 5 freezes and writes Phase 6 outputs only. The audit independently reconstructs the six main comparisons using original schedule and operational inputs.

```powershell
python -B evaluate.py
python -B audit_evaluation.py
python -B figures.py
```

The numerical evaluator uses Python and NumPy. Figures use ReportLab, pypdfium2 and Pillow. Re-running records a new execution timestamp. The CSVs record original second-level arithmetic and decimal minutes to nine places for reporting.


