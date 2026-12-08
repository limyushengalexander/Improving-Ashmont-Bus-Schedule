# Scope B phases and checklist

Updated December 6, 2026. Does representing delays trip by trip change the six Route 215 departures we would recommend, and how well does each timetable perform on the same four historical weekdays?

| Timetable | How the six departures are chosen |
| --- | --- |
| Original MBTA | The published timetable provides the operating benchmark. |
| Scope A optimum | Minimize average transfer waiting when all trips operate on schedule. |
| Scope B · Approach A | Minimize the worst scenario-average wait when the 18 Route 22 trips share one delay and the 23 Route 23 trips share another. |
| Scope B · Approach B | Minimize the worst scenario-average wait when individual trips experience the pattern of early and late arrivals observed on a training day, or all arrive on time. |

**Priority for December 7.** Prepare the common training and test datasets. Run the main Approach A (P95 box) and Approach B (historical scenarios) models, verify both timetables, then compare them on the four held-out days. The smaller boxes and the two-sided box are supplementary experiments.

## Phase 1 · Data collection, preparation and validation — substantially complete

- [x] Audit the October schedules and operational estimates. The study covers 861 scheduled Route 22/23 arrivals at Ashmont across 21 comparable weekdays, excluding weekends and the October 12 holiday. October 15 supplies the representative Scope A schedule and vehicle links.
- [x] Match monthly and LAMP observations to dated trips, review duplicate records and source disagreements, and document missing arrivals. Dataset C combines 831 monthly estimates with 22 qualified LAMP fallback estimates. Eight arrivals remain missing.
- [x] Compare data sources and calculate full-month, daily and weekly delay statistics. In Dataset C, 87.6% of Route 22 delay variation and 80.5% of Route 23 delay variation occurs among trips on the same day. This qualifies Approach A as a controlled route-wide stress test.
- [x] Identify the 14 weekdays with all 41 estimates. Retain the qualifications about endpoint clock definitions, fallback accuracy and original export provenance. See the [validation findings](Scope_B_Final_Data_Validation.md) and [daily counts](Scope_B_Daily_Statistics.csv).

## Phase 2 · Training and testing dataset preparation — in progress

| Dataset C allocation | October 2026 dates | Use |
| --- | --- | --- |
| Ten complete training days | 2, 5, 6, 8, 9, 13, 14, 15, 19, 23 | 410 arrival estimates for primary calibration of **both** approaches |
| Four complete test days | 26, 28, 29, 30 | 164 arrival estimates for evaluating frozen timetables |
| Seven incomplete weekdays | 1, 7, 16, 20, 21, 22, 27 | Supplementary descriptive evidence and assessment of possible selection bias |

- [x] Adopt Dataset C and identify the common training and test dates.
- [ ] Construct both datasets. Check that every included date contains exactly one estimate for each of the same 41 scheduled opportunities. Preserve the source and fallback flags.
- [ ] Freeze the two datasets and recalculate route-specific delay statistics using only the 410 training estimates. The full-month P95 values are descriptive references. Full-month statistics have already been inspected, so describe testing as retrospective.

## Phase 3 · Uncertainty-set design — concept established

- [x] Select a discretized route-level box for Approach A and a finite set of observed trip-level delay patterns for Approach B.
- [ ] **Approach A.** Calculate P75, P90 and P95 upper bounds separately for each route from the ten training days. Round upward to whole minutes and count the scenarios in each nested box. Include the nominal case and construct a supplementary two-sided box with outward-rounded P05 and P95 bounds for early and late arrivals. The full-month result of 18 minutes per route does not determine the training bounds.
- [ ] **Approach B.** Construct and verify one vector of 41 delays for each training day. Preserve the observed early and late arrivals at second-level precision. Add the all-on-time vector for **11 scenarios**.
- [ ] Document what each set covers. Approach A explores every whole-minute pair inside its bounds. Approach B preserves the observed trip-to-trip patterns on the selected dates. Neither set assigns probabilities to scenarios.

## Phase 4 · Mathematical formulation and robust counterpart — concept established

- [x] Adopt one objective for both models. Choose a feasible timetable that makes the largest scenario-average wait as small as possible. Each of the 41 opportunities receives equal weight.
- [ ] Write and review the common formulation using Lecture 14 terminology. Keep the six departure shifts, vehicle availability and headway constraints from Scope A. In each scenario, add the three-minute transfer allowance to the perturbed arrival, identify the earliest catchable Route 215 departure and calculate waiting after the allowance.
- [ ] Write the finite-scenario mixed-integer model. Use one timetable across all scenarios and minimize an upper bound (T) on every scenario’s average wait. Check that both proposed uncertainty sets can be supplied to this formulation and review it with the team.

## Phase 5 · Implementation, optimization and verification — pending

- [ ] Verify the Scope A Julia/JuMP implementation. Extend it to accept either scenario set and reproduce the Scope A optimum of **12.4634 minutes** under zero uncertainty.
- [ ] Solve the Approach A P95 model and the Approach B historical model as the two primary experiments. Use the training data to define a simple delay-aware heuristic benchmark.
- [ ] Verify each solution against independent exhaustive enumeration and check every recommended shift, affected headway and vehicle link. Save the solver status, objective, timetable and run log. Freeze decisions before evaluating the held-out days.
- [ ] Solve and verify the supplementary Approach A P75, P90 and two-sided models. Apply the same freeze and evaluation procedure.

## Phase 6 · Common performance evaluation — pending

- [ ] Score the original MBTA timetable, the Scope A optimum, both robust timetables and the heuristic under the same nominal conditions, route-delay grid, historical training scenarios and four held-out historical days. Include the supplementary timetables as they become available.
- [ ] For each timetable report its on-time mean wait, worst scenario-average wait in the common P95 box, worst daily mean across the ten historical training days, mean across the four test days and worst test-day mean. Report waits in minutes after the transfer allowance. The established on-time means are **13.5122** for the original timetable and **12.4634** for the Scope A optimum.
- [ ] Compare the six shifts, maximum individual wait, missed nominal connections and short-wait opportunities. Document the short-wait threshold. Report the nominal wait given up for worst-case protection (the price of robustness) and how the recommended shifts change across nested boxes.
- [ ] Interpret the replay as modeled transfer waiting based on estimated incoming arrivals. Route 215 is assumed to follow the timetable being evaluated. The four held-out days provide a common retrospective comparison.

## Phase 7 · Interpretation and final deliverables — completion unconfirmed

- [ ] Prepare uncertainty-set diagrams, price-of-robustness figures and historical comparisons. Explain whether trip-level modeling changes the six recommendations or their performance and what that means for timetable planning.
- [ ] Discuss the limits of one month of incoming arrival estimates, the treatment of incomplete days, and future work on broader trip-level uncertainty and outgoing delay propagation.
- [ ] Consolidate reproducible code, input data and results. Complete the technical report, slides and presentation video. Review the final submission against the [course requirements](../MBTA_All_In_One_Validated_ScopeA_2026-11-22/course_requirements/Term_project_description.pdf).

**Current stopping point.** The dates and expected counts are established. The frozen datasets, training-only bounds, verified scenario files, robust solutions and common evaluation results remain pending.
