# Expanded October experiment · 16 training days and 5 testing days

This supplementary preparation uses all 861 scheduled Route 22/23 arrivals at Ashmont across 21 regular October 2026 weekdays. The 14-day complete-case experiment and its verified Phase 5 solutions remain the original comparison. This package prepares inputs for review. The timetable formulation is the same in both experiments.

**Review findings.** The 649 available training estimates give a P95 upper bound of 18 minutes on both routes (361 scenarios). Including the seven proposed training imputations raises Route 22 to 19 minutes (380 scenarios). Five missing trips have a usable upstream departure, two lack a timed upstream stop, and one has conflicting vehicle traces. October 7 is the least defensible point estimate.

## Which observations go where?

| Sample | Dates in October 2026 | Route 22 available / scheduled | Route 23 available / scheduled | Total available + imputed |
| --- | --- | ---: | ---: | ---: |
| Training | 1, 2, 5, 6, 7, 8, 9, 13, 14, 15, 16, 19, 20, 21, 22, 23 | 283 / 288 | 366 / 368 | 649 + 7 = **656** |
| Held out | 26, 27, 28, 29, 30 | 90 / 90 | 114 / 115 | 204 + 1 = **205** |

October 12 was holiday service. The test window spans Monday through Friday, adding Tuesday, October 27, to the original four complete test dates. The six added training days contribute 239 available records and seven estimates. The added Tuesday contributes 40 available records and one estimate. All 410 original training records and 164 original testing records keep their assignments, identities, source labels and signed-second delays.

“Available” means Dataset C has a qualified operational arrival estimate. The training sample includes 631 monthly estimates and 18 qualified LAMP terminal fallbacks. Testing includes 200 monthly estimates and four fallbacks. The eight new imputations have a separate flag. An imputed time represents a hypothetical terminal arrival conditional on the trip reaching Ashmont. The upstream records do not establish that every missing trip completed service. Monthly endpoint clock definitions, last-in-transit fallback accuracy, duplicate vehicle records, and the original export provenance retain the qualifications in the [data validation report](../Data%20Dec%206%202026/Scope_B_Final_Data_Validation.md).

## How to read the results

The [gap audit](review_inputs/imputations.csv) gives each missing trip’s identifiers, same-slot donor dates and source counts, unrounded quantiles, upstream evidence, residual travel-time estimates when available, method-selection reason, lower and upper alternatives, and the proposed central arrival to the second. Positive delay means late. A donor is an originally available estimate for the same route and scheduled terminal arrival on one of the 16 training dates. The train and test arrival files retain blank original values on imputed records, so every replacement can be traced.

### Eight proposed terminal arrivals

The same-slot column is the unrounded median of the available training delays at that route and clock. The proposed low and high values are the selected method’s quartiles. They describe sensitivity to imputation, rather than calibrated prediction intervals. Final clocks are rounded once to the nearest second, with half a second rounded to the later clock. Raw observations keep their original signed seconds.

| October date | Route | Scheduled | Same-slot median (s) | Selected evidence | Low / central / high delay (s) | Central arrival |
| --- | ---: | --- | ---: | --- | --- | --- |
| 1 | 23 | 17:58 | +3 | Origin stop 17863, 15 training durations | +987 / **+1,104** / +1,338 | 18:16:24 |
| 7 | 22 | 18:12 | +524.5 | Same-slot median, 14 donors. Two vehicle traces | +364 / **+525** / +761 | 18:20:45 |
| 16 | 22 | 18:12 | +524.5 | Origin stop 17862, 12 training durations | +17 / **+238** / +305 | 18:15:58 |
| 20 | 23 | 16:15 | +69 | Stop 401, 15 training durations | −107 / **+44** / +319 | 16:15:44 |
| 21 | 22 | 16:05 | +317 | Same-slot median, 15 donors. No timed upstream evidence | +107 / **+317** / +526 | 16:10:17 |
| 22 | 22 | 16:45 | +417 | Same-slot median, 15 donors. No timed upstream evidence | +213 / **+417** / +728 | 16:51:57 |
| 22 | 22 | 17:46 | −43 | Stop 415, 14 training durations | +2,163 / **+2,309** / +2,552 | 18:24:29 |
| 27 (held out) | 23 | 18:19 | +300 | Origin stop 17863, 15 training durations | +1,702 / **+1,838** / +1,954 | 18:49:38 |

**October 22 at 17:46.** Vehicle 1773 departed stop 415 at 18:02:43. The raw same-slot estimate would put its terminal arrival at 17:45:17, before that departure. Adding the median remaining time of 1,305.5 seconds gives 18:24:28.5, recorded as 18:24:29. For the separate 16:45 gap on this date, 13 of the 15 same-slot donors were themselves qualified LAMP terminal proxies and two came from the monthly dataset.

**October 7 at 18:12.** Vehicle 1869 reported at stop 415, while vehicle 1891 later reported at the origin under the same dated trip identity. The conditional upstream estimates are 18:32:52 and 19:16:03, respectively. We retained both in the [alternative-vehicle audit](evidence/upstream_alternatives.csv). The same-slot central proposal precedes the second vehicle’s recorded origin departure. Its quartiles do not capture the full vehicle-identity uncertainty. Treat this row as an explicitly low-confidence sensitivity input.

**October 27 at 18:19.** The held-out vehicle’s own upstream departure was at 17:59:47. Fifteen matching training records gave a median 2,991 seconds to Ashmont, hence 18:49:38. This uses an available test-day predictor with a duration learned entirely from training. The origin was the only timed stop on this trip and the terminal record carries waiver B. The October 1 and 16 anchors were also origin-only. The available evidence cannot confirm completion in any of these three cases.

### What the training-only masking check shows

The upstream extractor checked dated GTFS identity, stop order, stop ID, departure timestamp support and vehicle label. The remaining time was measured from the same upstream stop/sequence and departure event type to the donor’s Dataset C terminal estimate. A usable donor required a train date, a unique vehicle-to-terminal match and nonnegative remaining time. Monthly timepoints supplied corroboration where available. An upstream departure identifies a lower bound on arrival only when the vehicle match is credible. [Targets](evidence/upstream_targets.csv) · [71 training donor pairs](evidence/upstream_training_donors.csv) · [Donor exclusions](evidence/upstream_donor_exclusions.csv)

We masked each available training terminal in turn, predicted it without its own label, and compared the estimate with its recorded Dataset C endpoint. For the same-slot median across **649** records, mean absolute error was **370 seconds (6 min 10 s)**, median absolute error was **302 seconds**, and the 90th percentile of absolute error was **741 seconds**. Mean signed error (prediction minus recorded time) was **−48 seconds**. Of 649 predictions, 187 were within three minutes. Across the seven distinct affected schedule slots, MAE was 339 seconds on 105 training observations.

For a qualified upstream event, we required at least five eligible remaining-time donors. We selected the upstream median when it improved paired masking MAE over the chronology-constrained same-slot median, or when the raw median preceded a qualified upstream event. Otherwise, the default was the same-slot median subject to any qualified upstream clock. All five selected upstream estimates improved paired MAE. The check below compares the two predictors on exactly the same training records for each gap.

| Missing trip | Paired training donors | Same-slot MAE with chronology floor (s) | Upstream MAE (s) |
| --- | ---: | ---: | ---: |
| Oct 1 · R23 17:58 | 15 | 392.9 | 257.1 |
| Oct 16 · R22 18:12 | 12 | 301.8 | 233.5 |
| Oct 20 · R23 16:15 | 15 | 478.9 | 321.3 |
| Oct 22 · R22 17:46 | 14 | 323.8 | 242.4 |
| Oct 27 · R23 18:19 | 15 | 267.7 | 176.5 |

These training diagnostics inform method selection. The [validation table](review_inputs/imputation_validation.csv) also reports errors when the choice of method is itself refit without the masked day. Actual errors on the eight missing outcomes remain unknowable. Independently perturbing all 204 available held-out terminal labels by 10,000 seconds in memory left all eight estimates and all masking diagnostics identical. No held-out timetable replay was used.

Across the 71 matched training endpoints, the upstream median's mean absolute error was **4.11 minutes**, compared with **5.93 minutes** for the same-slot median. Refitting the method-selection rule without each masked day gave **4.40 minutes**. This subset has usable upstream and endpoint clocks. It does not establish the same accuracy on trips with an unknown endpoint or uncertain vehicle identity.

### Approach A calibration and imputation sensitivity

The percentile calculation uses linear interpolation within each route’s training delays. Upper bounds are rounded up and lower bounds down to whole minutes. Scenario counts include both endpoints of each route’s range. The 14-day column is the existing reference. The expanded bounds are prepared for review.

| Box | Original 10-day training ranges, R22 / R23 | Expanded available-only ranges, R22 / R23 | Available-only scenarios | With seven central imputations, R22 / R23 | With imputations |
| --- | --- | --- | ---: | --- | ---: |
| Nominal | 0 / 0 | 0 / 0 | 1 | 0 / 0 | 1 |
| P75 | 0…11 / 0…10 | 0…11 / 0…9 | 120 | 0…11 / 0…9 | 120 |
| P90 | 0…15 / 0…15 | 0…15 / 0…15 | 256 | 0…15 / 0…15 | 256 |
| P95 | 0…18 / 0…17 | 0…18 / 0…18 | **361** | 0…19 / 0…18 | **380** |
| Two-sided P05–P95 | −3…18 / −9…17 | −4…18 / −9…18 | **644** | −4…19 / −9…18 | **672** |

Using all lower estimates or all upper estimates gives the same rounded boxes as the central-imputation column. The available-only P95 values in seconds are 1,072.30 (Route 22) and 1,065.75 (Route 23). With central imputations they become 1,107.45 and 1,069.25. Route 22 therefore crosses the 18-minute boundary. The [complete calibration table](review_inputs/approach_a_calibration.csv) keeps all four bases separate.

The [training route statistics](review_inputs/training_route_statistics.csv) include signed-second percentiles, means, medians, sample standard deviations, extremes, IQRs and early/on-time/late counts and shares. The [daily statistics](review_inputs/training_daily_statistics.csv) distinguish available-only and centrally imputed training summaries. For Approach A the primary calibration uses all 649 **available** training records. Separate sensitivity calculations add the seven training imputations using their central, lower or upper values. The estimates for the final test week never supply a calibration value.

For Approach B the [training matrix](review_inputs/historical_training_scenarios.csv) contains the 16 individually matched daily patterns plus one all-zero nominal scenario. The [held-out matrix](review_inputs/historical_heldout_scenarios.csv) contains five daily patterns. Every row has the same 41 opportunity columns in Scope A order. Historical delays are signed seconds. The long [training](review_inputs/training_arrivals.csv) and [testing](review_inputs/heldout_arrivals.csv) tables carry the lower and upper delay alternatives for future sensitivity work. The matrices use only the central proposals.

## Scope of the comparison

Approach A retains the training percentile boxes as stress tests of systematic route-wide shifts. Individual-trip percentiles alone cannot quantify uncertainty in a route’s typical delay. The smaller box for that question and a combined model adding a systematic route shift to the individual historical patterns are possible future work. Model cross-validation is also deferred. The masked-record diagnostics in this package evaluate the imputation procedure on available training endpoints. They do not fit or evaluate a timetable.

The final week is chronologically separate. The team had already inspected October’s full-month descriptive statistics, so it remains a retrospective holdout. A common test for future timetable comparisons is the four originally complete days. The additional Tuesday would allow a separate five-day comparison with one imputed endpoint. No expanded timetable has been optimized or evaluated here.

## Reproduce and verify

To run the optimization against the prepared inputs or check the data distributed in the current checkout, use the [repository reproduction instructions](../README.md#reproduce-the-optimization).

Use Python 3.12 with PyArrow for the raw upstream extraction. The other preparation and audit steps use the Python standard library. Keep this folder alongside the original project folder and `Data Dec 6 2026`. The code reads Dataset C, the original nine dated GTFS feeds, the full LAMP Parquet and the October monthly operational export. It reuses the verified October 15 nominal opportunity mapping and checks all 41 slots each day.

With those original bulk data sources available, run these commands from this folder to regenerate the upstream evidence and check the saved review outputs.

```powershell
python -B upstream.py --output-dir rebuilt_evidence
python -B prepare_expanded.py --evidence-dir rebuilt_evidence --verify
```

To reproduce the review tables in a new directory, replace `--verify` on the second command with `--output-dir rebuilt_inputs`. The [preparation script](prepare_expanded.py) calls the [imputation and masking code](impute.py). The [upstream extractor](upstream.py) writes source evidence and donor identities. The December 7 preservation check also covers the full original Phase 5 package and its ZIP. To run it, open `Scope B Expanded 16-5` in a checkout of [revision `5287467`](https://github.com/limyushengalexander/Improving-Ashmont-Bus-Schedule/tree/52874677d625c4e599c59919e7ba8a2205772648) and run `python -B verify_expanded.py`. This checks the original file inventory as well as the review tables, Dataset C and nominal IDs. The [review manifest](review_inputs/review_manifest.json) records dates, counts and file hashes.

The [independent audit](audit/verification.txt) verified 861 dated slots, 902 scenario cells including the 41 nominal zeros, 20 calibration rows and 1,448 training summary values. It also checked that all 99 protected files retained their original hashes, including the earlier complete-case files, the Phase 5 directory, its ZIP and Dataset C.
