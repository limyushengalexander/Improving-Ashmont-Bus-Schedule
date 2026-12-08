# MBTA Ashmont expanded 16/5 primary analysis

This package evaluates changes to six Route 215 departures from Ashmont toward Quincy Center. It extends the original ten-training-day experiment to sixteen training days, using central estimates for seven missing endpoints. The original complete-case results are retained for comparison. The decision and objective are the same in both experiments.

## Results for Phase 7

The expanded historical timetable reduced mean modeled wait from 15.62 to **14.95 minutes** across the four complete test days and from 15.65 to **14.90 minutes** across the full five-day week. The expanded P95 timetable gave the strongest protection against the specified systematic delays. Across its 361 common scenarios, the worst average was **15.68 minutes**, compared with 16.51 for the published timetable and 16.68 for the expanded historical timetable. The original and expanded P95 models selected identical shifts.

| Fixed timetable | Nominal mean | Worst mean on common P95 box | Four-day mean | Worst daily mean over four days | Five-day mean | Worst daily mean over five days |
|---|---:|---:|---:|---:|---:|---:|
| Published MBTA | 13.51 | 16.51 | 15.62 | 16.32 | 15.65 | 16.32 |
| Scope A | 12.46 | 16.73 | 16.11 | 17.47 | 16.32 | 17.47 |
| Original P95 / expanded P95 | 14.66 | 15.68 | 15.78 | 16.71 | 15.57 | 16.71 |
| Original historical | 14.32 | 16.78 | 15.65 | 16.54 | 15.69 | 16.54 |
| Expanded historical | 13.34 | 16.68 | 14.95 | 16.10 | 14.90 | 16.10 |

All entries are minutes per transfer opportunity. Over the five days, the expanded historical timetable shortened 93 waits relative to the published timetable, lengthened 99, and left 13 unchanged. The 93 gains added up to 569 minutes and the 99 increases added up to 415 minutes, giving a net saving of 154 minutes across 205 opportunities. The longest individual wait rose from 31.10 to 32.82 minutes. A separate simple historical heuristic averaged 14.89 minutes on the five days and 14.98 on the four complete days. Its worst training-scenario average was 16.51 minutes, versus 15.99 for the optimized timetable.

For the Phase 7 report and slides, use the [main results table](phase6/tables/main_comparison.csv), [all fixed timetables](phase6/tables/all_fixed_timetables.csv), [heuristic comparisons](phase6/tables/matched_heuristic_benchmarks.csv), [daily heatmap](phase6/figures/heldout_week.png) and [nominal versus P95 figure](phase6/figures/nominal_and_common_box.png). Each numerical cell in the main table was reproduced in the [independent audit](phase6/independent_audit.json).

## Phase 5 verification

Julia 1.13.0, JuMP 1.31.2 and HiGHS.jl 1.25.4 returned an optimal solution and zero reported gap in all six primary runs. Independent enumeration checked all 71,673 feasible timetables among 114,688 candidate shift vectors. The worst-case total in seconds divided by 2,460 is the mean wait in minutes per opportunity. Comparisons across timetables use the common conditions above because each optimization below has its own uncertainty set.

| Training experiment | Scenarios | Optimal worst mean (min) | Optimal timetables | Frozen shifts in minutes, in published order |
|---|---:|---:|---:|---|
| Nominal / Scope A | 1 | 12.4634 | 1 | −2, 0, −2, −1, +2, 0 |
| P75 | 120 | 15.0976 | 1 | +1, −2, −1, −2, 0, +1 |
| P90 | 256 | 15.4146 | 1 | +1, −2, −1, +3, +3, +1 |
| P95 | 361 | 15.6829 | 2 | +1, −1, −1, −2, +1, 0 |
| Two-sided | 644 | 15.6829 | 1 | +1, −1, −1, −2, +1, 0 |
| Historical | 17 | 15.9931 | 1 | −1, +2, +3, +1, −2, −4 |

The expanded historical timetable departs at **16:19, 16:52, 17:23, 17:51, 18:18 and 18:48**. For P95, JuMP returned a tied solution that moved all six departures. The pre-existing tie rule selected the one that moves five. The selected timetables passed 57,359 earliest-connection checks and 150 operating checks across the six experiments. Every transfer had an onward departure. The [solver records](phase5/results/freeze/verification_summary.csv) contain the incumbents, bounds, gaps, solve times and both shift vectors. The [freeze manifest](phase5/results/freeze/freeze_manifest.json) records the selection at 22:12:28 UTC on December 7, before held-out replay. All 99 protected complete-case and validation files and all 22 tracked Scope A model files passed their checksum checks.

## What was fixed before optimization

The inputs come from [the reviewed expanded preparation](../Scope%20B%20Expanded%2016-5/README.md). The chronological split uses October 1–23 for training and October 26–30 for testing. The [input manifest](inputs/freeze_manifest.json) records the included dates, training counts and hashes. The [eight imputed arrivals](inputs/imputation_flags.csv) retain their dates, scheduled and estimated times, methods and flags. October 7's Route 22 18:12 slot uses the same-trip training median of +525 seconds, giving 18:20:45. Two vehicles reported under that trip identity, making this the lowest-confidence training estimate.

Approach A estimates its bounds from 649 available training endpoints, comprising 631 monthly estimates and 18 qualified LAMP fallbacks. Route 22 contributes 283 and Route 23 contributes 366. The central historical training matrix for Approach B contains those 649 estimates plus the seven fills. Each training day contributes one joint pattern of 41 signed delays in seconds. See the [adopted box ranges](inputs/approach_a_candidate_boxes.csv), [historical training patterns](inputs/historical_training_scenarios.csv) and [experiment protocol](phase5/experiment_protocol.md).

## Interpreting the experiment

One opportunity represents passengers transferring from one scheduled Route 22 or 23 arrival. Every opportunity has equal weight because transfer-passenger counts are unavailable. A passenger becomes ready three minutes after the incoming arrival estimate. Modeled waiting then lasts until the earliest catchable Route 215 departure, including an exact-time connection. Route 215 is assumed to follow its selected timetable. A reported individual maximum describes the longest modeled wait for a transfer opportunity.

Approach A applies the same shift to every incoming trip on each route within a scenario. It tests protection against a systematic delay. Approach B preserves the differences among individual trips on each training day. Its worst scenario can be any of those 16 patterns or the all-zero nominal pattern. Both models keep the same operating limits and select one timetable to use across scenarios.

The common four-day test uses October 26, 28, 29 and 30, each with 41 available estimates. The five-day test adds Tuesday, October 27. Of its 41 arrivals, 40 have available estimates. The 18:19 Route 23 transfer uses an imputed terminal arrival of 18:49:38 (+30:38), conditional on the trip reaching Ashmont. This makes that opportunity ready at 18:52:38. All six headline timetables give it the fixed 19:20 departure and a wait of **27 minutes 22 seconds**. At the approved central value, this one opportunity therefore contributes equally to all six headline totals. The rest of Tuesday contributes 40 additional comparisons. Comparing the original and expanded training experiments changes the training sample and the missing-data treatment together.

Dataset C combines monthly operational estimates with qualified LAMP fallbacks where monthly observations are missing. Endpoint records and last-in-transit timestamps have timing uncertainty. Each held-out replay measures hypothetical transfer performance under the timetable and transfer assumptions. October's descriptive statistics were examined earlier, so the chronological test is retrospective. The experiments have no passenger counts or actual Route 215 departures in their waiting calculation.

## Reproducibility

Keep the project directories together. Commands below use paths relative to this directory. The input and timetable freeze commands verify existing files byte for byte when the corresponding freeze is present.

```powershell
python -B freeze_inputs.py
python -B phase5/verify_and_freeze.py
```

The primary code uses Julia/JuMP and HiGHS. The independent finite search uses Python and NumPy. To rerun the Julia models, use the supplied launcher with a **new** output directory and a Julia environment with the versions in [Project.toml](phase5/Project.toml).

```powershell
./phase5/run_julia.ps1 -JuliaExe julia -JuliaProject ./phase5 -OutputDirectory ./repeat-julia
```

For a full independent replication, copy this package into a separate project copy, retain its frozen inputs and start with empty Phase 5 output directories in that copy. Run `phase5/run_julia.ps1`, `python -B phase5/enumerate_phase5.py` and then `python -B phase5/replay_phase5.py`. Run the timetable verification before opening the test evaluation. Solver durations, raw choices among exact ties and evidence hashes can vary between independent executions. Compare exact objectives, all optimal shifts, and the shifts selected by the tie rule.

## Future work

**Trace where incoming delays begin.** The current model takes Route 22 and 23 arrival delays at Ashmont as inputs. On October 27, LAMP recorded the Route 23 departure from Ruggles 32 minutes 47 seconds late. The cause of that late start and the eventual Ashmont arrival are unconfirmed. A follow-up could link each incoming trip to the previous trip scheduled for the same vehicle, check the actual vehicle identity where records allow, and compare three times: when the preceding trip ended, when the vehicle left the origin on Route 22 or 23, and when it reached Ashmont. This would show how much lateness carried over after the layover and how much the bus gained or recovered en route. It would also help assess whether more recovery time at the origin could improve transfers at Ashmont. [October 27 trip evidence](../Scope%20B%20Expanded%2016-5/README.md#eight-proposed-terminal-arrivals)

Other future work includes the six supplementary imputation-sensitivity optimizations, alternative October 7 vehicle interpretations, a combined route-level and historical Approach C, and timetable cross-validation.

Substantial code, execution and analysis in this package were AI-assisted. The original [course-use record](../Scope%20B%20Phase%205/experiment_protocol.md) documents the course's restrictions and disclosure requirement.
