# Scope B Phase 5 · Verified optimization results

December 7, 2026. Julia/JuMP solved all six adopted experiments to optimality. Exact enumeration and an independent earliest-connection replay verified the results. The six timetable records are frozen for Phase 6. The four held-out days were excluded from optimization, tie selection and replay.

**Start with the [frozen departure shifts](results/freeze/frozen_timetables.csv) and the [verification summary](results/freeze/verification_summary.csv).** The summary contains raw solver incumbents and bounds, primal and termination status, optimality gaps, elapsed times, independent scores and counts of alternative optimal timetables.

## Timetables selected

Shifts are minutes relative to **16:20, 16:50, 17:20, 17:50, 18:20 and 18:52**, in that order. A positive value means a later departure. Each mean is the largest scenario-average wait in that experiment, measured from the end of the three-minute transfer allowance.

| Experiment | Scenarios | Frozen shifts (min) | Exact worst total (s) | Worst mean (min) | Optimal timetables | Primary solver time (s) |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| Nominal | 1 | −2, 0, −2, −1, +2, 0 | 30,660 | 12.463415 | 1 | 0.10 |
| Approach A · P75 | 132 | +1, −2, −1, −1, 0, +1 | 37,560 | 15.268293 | 1 | 9.24 |
| Approach A · P90 | 256 | +1, −2, −1, +3, +3, +1 | 37,920 | 15.414634 | 1 | 11.13 |
| Approach A · P95 | 342 | +1, −1, −1, −2, +1, 0 | 38,580 | 15.682927 | **2** | 13.46 |
| Approach A · Two-sided | 594 | +1, −1, −1, −2, +1, 0 | 38,580 | 15.682927 | 1 | 11.22 |
| Approach B · Historical | 11 | −1, +2, 0, −2, −2, −1 | 38,503 | 15.651626 | 1 | 0.32 |

The **P95 box** gives departures at **16:21, 16:49, 17:19, 17:48, 18:21 and 18:52**. Its frozen timetable’s worst delay pair is +15 minutes on Route 22 and +11 on Route 23. The **historical model** gives **16:19, 16:52, 17:20, 17:48, 18:18 and 18:51**. Its worst training day is October 2. Each objective describes a different set of operating conditions. Comparing the two on common scenarios belongs to Phase 6.

**P95 tie.** The raw primary solver returned (+1, −2, +3, +1, +5, +1). It moves all six departures. The second optimum moves five and has the same worst total of 38,580 seconds. The [predeclared rule](experiment_protocol.md) selects the five-change timetable. The two-sided box has just one optimum, which happens to be the same five-change timetable. All exact optima are listed in [enumeration_optima.csv](results/enumeration_optima.csv).

## Computations and checks

1. **Archived Scope A.** The installed executable reported Julia 1.13.0. The existing reviewed JuMP script ran unmodified on an isolated input copy using JuMP 1.31.2 and HiGHS.jl 1.25.4 with native HiGHS 1.15.1. It returned `OPTIMAL`, zero gap, 13.512195122 baseline minutes and 12.463414634 optimized minutes. The new one-scenario robust solve reproduced the same unique shifts, 30,660 total waiting seconds and maximum individual wait of 1,620 seconds. The first sandboxed launch stopped during package loading. The subsequent run using the installed environment completed. See the [successful archived Julia log](logs/scope_a_jump_run.log) and [independent nominal enumeration audit](results/enumeration_nominal/audit.json).
2. **Common robust MILP.** The six shift decisions and the associated departure choices are shared across all scenarios. The model retains 12 scheduled vehicle constraints and seven scheduled headway constraints. It computes scenario-specific readiness and catchable connections using exact second-level delays. A connection at equality is allowed. The Julia objective scales the mathematical average-wait bound by 41 × 60 so the solver operates in total waiting seconds. Dividing by 2,460 reports the worst scenario-average in minutes. All six primary runs reported `OPTIMAL`, a feasible primal solution and zero relative gap. Floating-point objective/bound values are preserved in the summary alongside the integer replayed totals. [Julia implementation](solve_phase5.jl) · [Primary execution log](logs/robust_jump_run.log)
3. **Connection assignment.** Every readiness calculation considers the full eligible list of 37 onward departures. The code checks that the trip order is preserved under every allowed shift. Once a trip is guaranteed catchable, a later trip cannot reduce the wait. The model can therefore remove those later options for that readiness. Identical readiness times can share an assignment block because they face identical onward choices and there are no capacity constraints. Independently reported waits use the earliest catchable actual departure on the selected timetable, irrespective of solver assignments in nonbinding scenarios.
4. **Exact search and ties.** Independent NumPy enumeration generated 114,688 combinations of the six individually allowed shifts. Exactly 71,673 satisfy the joint operating constraints. All were scored using signed seconds. For the box sets the code explicitly checked every route-delay pair for every feasible timetable. For the historical set it used the ten frozen training patterns and the all-zero case. For every solve, the raw solver incumbent belongs to the exhaustive set of optima. The freeze then applies the tie rule. [Enumeration code](enumerate_phase5.py) · [Exact results](results/enumeration.json)
5. **Independent replay and feasibility.** A separate Python evaluator recomputed **54,776 individual waits** (41 per scenario across these six experiments). It checked the six individual shift bounds, 12 vehicle links and seven headways for each selected timetable, giving 150 passing checks. Every opportunity had onward service. On October 9, the Route 23 opportunity scheduled for 18:49 had a delay of 2,017 seconds. Its readiness was 19:25:37, and it caught the fixed 19:50 departure after waiting 1,463 seconds. This trip illustrates why the search for onward service extends past 19:20. [Connection-level replay](results/replay/selected_connections.csv) · [Scenario totals](results/replay/selected_scenarios.csv) · [Constraint checks](results/replay/selected_constraints.csv)
6. **Simple feasible benchmark.** Starting from the published timetable, the benchmark visits each departure in chronological order once and accepts a feasible shift only when it strictly improves the worst-scenario total. Among equally improving moves, it uses the smallest absolute shift, then the earlier departure. The rule matched the nominal optimum. Its excess worst-case mean waits were 0.3902 (P75), 0.6829 (P90), 0.4146 (P95), 0.4146 (two-sided) and 0.3659 (historical) minutes per opportunity. [Heuristic trace](results/replay/heuristic_trace.csv) · [Replay and benchmark summary](results/replay/summary.json)

## Why the two box implementations agree

For any fixed feasible timetable, let $C_{22}(a)$ and $C_{23}(b)$ be the total waits on the two incoming routes after respective perturbations $a$ and $b$. Route 215 follows that timetable. Each route’s total depends only on its own perturbation and the shared timetable. With every permitted pair in the box and no capacity interaction, the route-specific maximizing delays can occur together. Consequently,

$$
\max_{(a,b)\in A\times B}\big[C_{22}(a)+C_{23}(b)\big]
=\max_{a\in A}C_{22}(a)+\max_{b\in B}C_{23}(b).
$$

The primary P95 MILP bounds the 19 Route 22 totals and the 18 Route 23 totals separately, then bounds their sum with one objective variable. A second P95 MILP placed an explicit bound on each of the 342 joint scenario totals. They reached the same optimum. We repeated both JuMP formulations for all four boxes. The full-grid solver times for P75, P90, P95 and two-sided were 10.48, 14.54, 15.21 and 17.36 seconds. These are individual runs on this machine. Independently, integer enumeration compared both objective calculations for every feasible timetable in each box and found exact equality. Approach B uses the scenario epigraph directly, preserving each day's joint pattern. [Explicit-grid Julia log](logs/explicit_box_jump_run.log)

## Verify or reproduce the freeze

From this folder, run `python -B verify_and_freeze.py` to check the saved evidence and freeze without rerunning any optimization. The script verifies the two primary training input tables and training observations against the Phase 2 manifest, all recorded original Scope A input and result files against their before-run hashes, objective bounds and optimality, membership of every raw solution in the exact optimal set, the tie rule, individual connections, and the saved [freeze manifest](results/freeze/freeze_manifest.json). Changes to solver runtimes or logs produce a different evidence fingerprint. Store recomputations in a new sibling folder. The published freeze is the reference for Phase 6.

The Julia scripts use CSV, DataFrames, JuMP and HiGHS. The recorded run used the already-installed Julia 1.13 environment, including CSV 0.10.17, DataFrames 1.8.2 and MathOptInterface 1.53.0. The supplied [Project.toml](Project.toml) pins the direct package versions. The independent robust enumerator uses Python and NumPy. The archived nominal enumeration also requires pandas. The exact enumeration evidence records NumPy 2.3.5 and the archived nominal audit records Python 3.12.14.

To rerun the solvers and regenerate a new freeze on Windows, use the [reproduction script](reproduce.ps1) from this folder. Supply the active Julia package environment with `-JuliaProject` if necessary, and the installed executables with `-JuliaExe` and `-PythonExe` if their command aliases are unavailable. The script requires a new sibling folder name.

```powershell
.\reproduce.ps1 -RunName 'Scope B Phase 5 Rerun'
```

## Interpretation and AI-use record

The primary computation and independent verification have no open solver discrepancy. The results depend on fixed Route 215 operation, the assumed transfer and vehicle allowances, equally weighted incoming trips and the adopted training scenarios. Fallback endpoint estimates and the complete-day selection retain the limitations described in the [Phase 2 and 3 documentation](../Data%20Dec%206%202026/Scope%20B%20Training%20and%20Testing/README.md). The retrospective held-out evaluation remains pending.

The team supplied the model, adopted uncertainty sets and directed the methodology. AI substantially authored the Phase 5 code, ran the experiments and produced this analysis. Page 4 of the [course project description](../MBTA_All_In_One_Validated_ScopeA_2026-11-22/course_requirements/Term_project_description.pdf) prohibits AI producing substantial parts of project code or analysis and requires disclosure. This working package records that authorship for the team and instructor.
