# Scope B · Final October data validation

December 6, 2026 · Ashmont transfers from Routes 22 and 23, regular October weekdays, scheduled arrivals 16:00–18:59:59. “Final” describes this validation pass. Scenario design and optimization remain open.

**22 monthly gaps qualify for supplementation.** For each, the component timestamps agree with MBTA’s published endpoint method. Dataset C covers **853 of 861 scheduled opportunities (99.07%)**. The eight unresolved trips remain in the denominator. The 22 additions are estimates of terminal timing with weaker evidence of physical arrival. Separate source fields in the combined CSV let the team include or exclude them explicitly.

## Datasets and clock conventions

**A · Monthly operational data.** The October CSV contains one matching outbound endpoint row per scheduled opportunity. The publisher describes its actual field as a timepoint departure. The team uses the terminal actual clock as a proxy for the terminal event. Of the 830 pairs with a LAMP estimate, 826 monthly clocks equal the LAMP TransitMaster arrival field to the second. That supports this interpretation for these records, while the publisher’s endpoint-specific definition remains unresolved. [MBTA 2026 monthly data](https://www.arcgis.com/home/item.html?id=9d8a8cad277545c984c1b25ed10b7d3c)

**B · Validated LAMP estimates.** Use one qualified integrated stop arrival per scheduled trip. Validate the dated trip and terminal stop sequence, assert the scheduled time against the historical feed, compare the integrated datetime to the service-day seconds field, then classify the contributing source timestamps. **C · Monthly plus qualified LAMP.** Retain A wherever the monthly export has a time, including on pairs with large disagreement. Use B only to fill an empty A. An empty cell represents a missing estimate. No interpolation or cancellation assumption enters these datasets.

The 21 eligible dates exclude weekends and October 12. Nine date-specific GTFS feeds establish 378 Route 22 and 483 Route 23 terminal arrivals at stop 334. Outbound (direction 0) designates these trips ending at Ashmont. The monthly join uses date, route, direction, endpoint and scheduled clock. The LAMP join uses date, route, trip ID and terminal sequence. The half-trip ID belongs to the monthly source. Local GTFS arrival and departure times coincide at the study terminal. The monthly clocks encode HH:MM:SS on a placeholder date. LAMP plan_stop_departure_dt displays four hours earlier than the checked schedule, while plan_stop_departure_sam agrees with GTFS. Analysis uses service-day seconds. LAMP stop_arrival_dt agrees with stop_arrival_seconds wherever present. The publication code converts selected timestamps to local clocks and removes timezone labels. Build-specific conversion history remains uncertain. [MBTA export conversion](https://github.com/mbta/lamp/blob/88a4ad2bf79b23b1f951eb9921f91edd16937758/src/lamp_py/tableau/conversions/convert_bus_performance_data.py#L41-L63) · [Original extraction audit](LAMP_ALL_Ashmont_October_2026_Extraction_Audit.md)

## 1. Qualification of the recovered observations

At an endpoint, the public LAMP implementation considers the GTFS stopped-arrival event, the TransitMaster arrival and the final GTFS in-transit observation. It takes the latest available candidate, subject to a departure cap where applicable and chronological ordering across stops. Thus an in-transit observation alone can produce a published terminal estimate. An estimate may also follow the in-transit observation when a direct component exists earlier. The public dictionary describes the integrated field more briefly. The published snapshot and the source signatures in our records support the classification below. The local file does not identify its exact generating commit. [MBTA endpoint calculation](https://github.com/mbta/lamp/blob/88a4ad2bf79b23b1f951eb9921f91edd16937758/src/lamp_py/bus_performance_manager/events_metrics.py#L222-L271) · [GTFS event construction](https://github.com/mbta/lamp/blob/88a4ad2bf79b23b1f951eb9921f91edd16937758/src/lamp_py/bus_performance_manager/events_gtfs_rt.py#L150-L178) · [LAMP data dictionary](https://github.com/mbta/lamp/blob/88a4ad2bf79b23b1f951eb9921f91edd16937758/Data_Dictionary.md#L311-L334)

| Dataset B evidence class | Accepted trips | Meaning in this extract |
| --- | --- | --- |
| direct_component | 292 | Integrated clock equals a direct arrival field. |
| direct_and_proxy_tie | 30 | Direct and last in-transit clocks coincide. |
| proxy_with_direct_component | 506 | Last in-transit clock is later than an available direct arrival. |
| proxy_only | 24 | Last in-transit supplies the estimate. Both direct arrival fields are empty. |

‘Direct’ means that a component arrival field supplies timestamp support. Independent door-opening observations are unavailable. The GTFS stopped-arrival field is empty throughout this extract, so the direct support here comes from TransitMaster. For each accepted proxy the published arrival agrees with the last in-transit clock, the first in-transit clock is present and precedes or equals the last, and the dated terminal match succeeds. Delay sign and magnitude play no role in admission.

All 22 additions are proxy-only and have a single source row. Of these, 20 are on Route 22 and two on Route 23. Seventeen fill the recurring 16:45 gap (20 of 21 dates now covered). Recorded intervals from first to last in-transit timestamp span 63–1721 seconds, with median 96 seconds. The longest is Route 23 on 2026-10-14 at 18:55:00. This interval describes vehicle messages during the approach. It does not measure arrival error. A stress test omitting all 22 additions recovers A exactly.

## 2. Missing trips and multiple records

The table covers opportunities with neither terminal clock. Each has a LAMP endpoint row. The integrated clock, direct arrival fields and last in-transit timestamp are all empty. To investigate the gaps, the validation scanned the original LAMP trip records and the original monthly timepoints for the same dated trips. Counts are distinct earlier stops with at least one recorded time. The monthly product observes selected timepoints, while LAMP covers stops. A timestamp at a prior stop supports activity there. Assigning it to the terminal would introduce an unsupported arrival time.

| Date | Route | Scheduled | GTFS trip | LAMP prior stops timed | Monthly prior stops timed | Terminal waiver |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-10-01 | 23 | 17:58:00 | 78182211 | 1 | 0 | E |
| 2026-10-07 | 22 | 18:12:00 | 78181460 | 11 | 0 | — |
| 2026-10-16 | 22 | 18:12:00 | 79306584 | 1 | 0 | — |
| 2026-10-20 | 23 | 16:15:00 | 78182226 | 8 | 4 | D |
| 2026-10-21 | 22 | 16:05:00 | 78181435 | 0 | 0 | D |
| 2026-10-22 | 22 | 16:45:00 | 78182000 | 0 | 0 | D |
| 2026-10-22 | 22 | 17:46:00 | 78181453 | 15 | 2 | — |
| 2026-10-27 | 23 | 18:19:00 | 78182231 | 1 | 0 | B |

At least one of the two sources records earlier activity for 6 of these eight trips. For Route 22 at 16:45 on October 22, neither source supplies an earlier time on that trip. The missing-observations CSV identifies the furthest timed prior stop when available. Reasons for loss of terminal evidence remain unknown. Bus Ops waiver codes are reproduced as recorded and their case-specific meanings are unverified. One additional trip, Route 23 at 16:55 on October 22, has a monthly time of 16:43:42 and a missing LAMP estimate. C retains the monthly time. [MBTA waiver field](https://github.com/mbta/lamp/blob/88a4ad2bf79b23b1f951eb9921f91edd16937758/Data_Dictionary.md#L311-L334)

The filtered source contains 864 rows for 861 scheduled arrivals. For a repeated trip, accept a single supported published clock when all other records are empty or agree. When equivalent records give the same clock, the first supported row in original order represents that time and all row references are retained. Distinct non-null arrival times trigger manual review and leave B blank. No such conflict occurred here. A pair of empty rows leaves the trip missing. Each source row below is numbered from 1 in the original filtered Parquet.

| Date | Route | Schedule | Parquet row | Pullout | Vehicle | Arrival | Evidence | Selected |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-10-01 | 23 | 16:21:00 | 32 | 11315604 | 1795 | 16:49:12 | proxy_only | yes |
| 2026-10-01 | 23 | 16:21:00 | 35 | 11315604 | 1849 | — | missing | no |
| 2026-10-07 | 22 | 18:12:00 | 177 | 11325321 | 1869 | — | missing | no |
| 2026-10-07 | 22 | 18:12:00 | 180 | 11325321 | 1891 | — | missing | no |
| 2026-10-26 | 22 | 18:53:00 | 672 | 11355660 | 1890 | — | missing | no |
| 2026-10-26 | 22 | 18:53:00 | 675 | 11355660 | 1923 | 18:52:02 | proxy_only | yes |

## 3. Cross-source discrepancies

Signed difference is LAMP minus monthly, in seconds. The flag uses strictly greater than 18 seconds in absolute value. Eighteen seconds was a comparison point from an earlier sample. It is an investigation threshold, with no claim of measurement accuracy. The discrepancies CSV contains all paired trips, allowing the flagged subset to be reproduced.

| Route | Pairs included | n | Mean absolute s | Median s | P90 s | P95 s | Maximum s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 22 | all_paired | 353 | 11.29 | 2 | 14.80 | 32.40 | 616 |
| 22 | over_18_seconds | 32 | 95.62 | 33.50 | 281.00 | 471.85 | 616 |
| 23 | all_paired | 477 | 14.84 | 3 | 14.40 | 27.00 | 1071 |
| 23 | over_18_seconds | 34 | 159.06 | 47.00 | 423.40 | 532.30 | 1071 |
| all | all_paired | 830 | 13.33 | 3.00 | 15.00 | 31.10 | 1071 |
| all | over_18_seconds | 66 | 128.30 | 37.50 | 378.00 | 506.75 | 1071 |

Of 66 flagged trips, **62** have a monthly clock equal to TransitMaster while LAMP selects a later in-transit timestamp. For **2**, the LAMP row lacks a direct component and the monthly file has a time. For **2**, LAMP and its TransitMaster component agree with one another and disagree with the monthly time. Different source components explain the first group at the field level. Differing vehicle or event attribution and export revisions remain possible for the others. The records provide no ground truth for deciding which timestamp is closer to the actual transfer opportunity.

| Largest absolute differences | Route | Schedule | Monthly | LAMP | LAMP − monthly (s) |
| --- | --- | --- | --- | --- | --- |
| 2026-10-05 | 23 | 17:27:00 | 17:35:51 | 17:18:00 | -1071 |
| 2026-10-01 | 22 | 16:15:00 | 16:28:23 | 16:38:39 | 616 |
| 2026-10-20 | 23 | 18:19:00 | 18:20:39 | 18:10:30 | -609 |
| 2026-10-07 | 22 | 17:55:00 | 17:56:24 | 18:04:56 | 512 |
| 2026-10-06 | 23 | 17:27:00 | 17:20:10 | 17:28:21 | 491 |

Holding the sample fixed isolates timestamp disagreement from coverage changes. The third calculation below changes the monthly clock only on pairs exceeding 18 seconds. It is a diagnostic used to measure the effect of those cases.

| Route | Clock used on paired trips | n | Mean delay min | P90 min | P95 min |
| --- | --- | --- | --- | --- | --- |
| 22 | monthly | 353 | 6.38 | 14.52 | 17.10 |
| 22 | lamp | 353 | 6.57 | 14.66 | 17.67 |
| 22 | monthly_replacing_over_18s_only | 353 | 6.52 | 14.65 | 17.58 |
| 23 | monthly | 477 | 3.51 | 13.95 | 17.04 |
| 23 | lamp | 477 | 3.64 | 13.95 | 17.16 |
| 23 | monthly_replacing_over_18s_only | 477 | 3.59 | 13.95 | 17.04 |

On the matched trips, changing all clocks from monthly to LAMP raises mean delay by about 0.19 min on Route 22 and 0.13 min on Route 23. P95 increases by about 0.57 and 0.12 min, respectively. Changing only the flagged clocks raises Route 22 P95 by about 0.48 min and leaves Route 23 P95 unchanged at the reported precision. These shifts are small relative to the several-minute within-day spread. An individual difference can reach 17 min 51 s, which matters when evaluating whether a specific transfer can be made.

## 4. October distributions

Delay equals estimated terminal time minus GTFS scheduled arrival. A negative value is early, zero seconds is exactly on time, and a positive value is late. All delay summaries below use minutes. Standard deviation uses the sample denominator n − 1. Percentiles use linear interpolation at zero-based rank (n − 1)p. Each observed trip has equal weight within its dataset. Missing observations count toward coverage and are excluded from numeric summaries.

| Dataset | Route | Observed | Missing | Mean | Median | SD | Min | P05 | P25 | P75 | P90 | P95 | Max | Early | On time | Late |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | 22 | 353 | 25 | 6.38 | 6.17 | 6.99 | -10.50 | -4.04 | 1.75 | 10.38 | 14.52 | 17.10 | 41.02 | 57 | 1 | 295 |
| A | 23 | 478 | 5 | 3.48 | 2.33 | 8.23 | -15.55 | -8.26 | -2.58 | 8.75 | 13.93 | 17.04 | 33.62 | 179 | 1 | 298 |
| B | 22 | 373 | 5 | 6.61 | 6.28 | 7.12 | -10.50 | -3.80 | 1.85 | 10.47 | 14.66 | 17.93 | 41.02 | 58 | 0 | 315 |
| B | 23 | 479 | 4 | 3.71 | 2.47 | 8.25 | -15.40 | -8.20 | -2.29 | 8.97 | 14.14 | 17.70 | 33.62 | 175 | 2 | 302 |
| C | 22 | 373 | 5 | 6.43 | 6.08 | 7.11 | -10.50 | -4.04 | 1.77 | 10.38 | 14.52 | 17.38 | 41.02 | 60 | 1 | 312 |
| C | 23 | 480 | 3 | 3.55 | 2.36 | 8.28 | -15.55 | -8.25 | -2.57 | 8.82 | 14.12 | 17.64 | 33.62 | 179 | 1 | 300 |

The daily and weekly CSVs repeat the full set of statistics and denominators for A, B and C. Weeks begin on Monday. The first week contains October 1–2, and the October 12 holiday is excluded. The full-month A/B/C comparison includes both coverage differences and timestamp differences. The paired comparison above isolates the latter.

## 5. Can one daily delay represent every trip on a route?

A common route-level perturbation assigns the same time shift to all arrivals on a route in a scenario. A day could have a high average delay even if individual trips differ considerably. The following diagnostics measure how much variation remains among trips on the same route and date.

| Dataset | Route | Days with early and late trips / 21 | Median daily SD (min) | Daily SD range (min) | Median daily max − min (min) | Pooled within-day SD (min) | Within-day share of variation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | 22 | 18 | 6.45 | 4.10–11.05 | 23.05 | 6.71 | 87.1% |
| A | 23 | 21 | 7.57 | 5.14–10.92 | 28.00 | 7.56 | 80.8% |
| B | 22 | 18 | 6.30 | 4.07–11.35 | 23.28 | 6.87 | 88.0% |
| B | 23 | 21 | 7.54 | 5.12–10.88 | 28.00 | 7.52 | 79.6% |
| C | 22 | 18 | 6.45 | 4.04–11.36 | 23.18 | 6.84 | 87.6% |
| C | 23 | 21 | 7.57 | 5.14–10.92 | 28.00 | 7.59 | 80.5% |

The variation share divides the sum of squared deviations from each route-day mean by the sum of squared deviations from the route’s overall mean. Pooled SD uses the within-day sum of squares divided by observations minus observed days, then takes the square root. Dataset C retains substantial within-day spread on both routes. A common perturbation is defensible as a **controlled stress test** asking how a coherent route shift affects transfers. The October evidence supports trip-to-trip variation even on the same day. The joint distribution of delays across trips remains unestimated.

## 6. Reproduction and open issues

Place the scripts alongside the files in Data Dec 6 2026. Required inputs are the extracted LAMP Parquet, the full ALL Parquet (for earlier-stop checks), the 2026 monthly ZIP, the eight GTFS ZIPs in this directory and 20261014.zip in its parent directory. With Python 3.12 and PyArrow 26.0.1 installed, run the following from the data directory. The optional --output-dir can point to a verification directory.

```sh
python validate_scope_b.py
```

The [validation driver](validate_scope_b.py) checks source identity and clock consistency and writes the deliverables. The supporting modules [reconstruct the reference](scope_b_reference.py), [trace prior events](scope_b_missing.py), [calculate statistics](scope_b_statistics.py), and [render this memo](scope_b_report.py).

Output files: [Combined arrivals](Scope_B_Combined_Arrivals.csv) (one row per scheduled trip), [source discrepancies](Scope_B_Source_Discrepancies.csv) (all paired clocks and the 18-second flag), [missing observations](Scope_B_Missing_Observations.csv) (at least one source missing), [dataset comparison](Scope_B_Dataset_Comparison.csv), [daily statistics](Scope_B_Daily_Statistics.csv) and [weekly statistics](Scope_B_Weekly_Statistics.csv). Source row numbers refer to the preserved filtered Parquet. Empty numeric cells mean unavailable. The delimiter within multi-value fields is a vertical bar.

Open issues are the physical arrival error of the endpoint proxies, the monthly endpoint clock definition, the cause of the eight missing terminal times, the cause of the two large monthly–TransitMaster disagreements, and the exact build that produced the local export. A single October weekday sample also limits generalization to other service periods. The evidence here supports descriptive comparisons and leaves the uncertainty-set choice and any optimization results open.
