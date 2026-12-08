# Phase 5 experiment protocol

Recorded December 7, 2026 before the robust experiments. Primary solver: Julia/JuMP with HiGHS. The frozen training inputs and the reviewed Scope A instance supply the data. Each run chooses one six-departure timetable using only the scenarios in its adopted set. The four held-out dates are reserved for Phase 6.

| Set | Route 22 shift (minutes) | Route 23 shift (minutes) | Scenarios |
| --- | --- | --- | ---: |
| Nominal | 0 | 0 | 1 |
| P75 | 0 through 11 | 0 through 10 | 132 |
| P90 | 0 through 15 | 0 through 15 | 256 |
| P95 | 0 through 18 | 0 through 17 | 342 |
| Two-sided | −3 through 18 | −9 through 17 | 594 |
| Historical | Ten complete training days with each opportunity's observed signed delay, plus the all-zero case | Same historical scenario for both routes | 11 |

The primary objective is the largest scenario-average post-allowance wait. With 41 equally weighted opportunities, the exact worst-scenario total in integer seconds orders timetables identically. Divide a total by 2,460 to obtain minutes per opportunity. Individual waits are measured from readiness after the 180-second transfer allowance. A departure at the exact readiness time is catchable. Search the full eligible timetable, including fixed service after 19:00.

**Tie rule.** Among all timetables with exactly the same minimum worst-scenario total in seconds, choose the one with the fewest changed departures. Then minimize the total absolute shift in minutes. For any remaining tie, take the lexicographically smallest signed shift vector in published departure order (16:20, 16:50, 17:20, 17:50, 18:20, 18:52). This adopts the archived Scope A rule for the robust experiments. Record both the solver's raw incumbent and the representative selected under this rule.

**Verification before freezing.** Require an optimal primary solve, agreement with exact enumeration, and a raw incumbent in the enumerated optimal set. Independently recompute earliest connections under the selected timetable, its objective, all 12 vehicle links and seven headways. Check the nominal objective, unique shift vector and original-timetable baseline against Scope A. Record the solver bound, gap and timing separately from end-to-end runtime. Store checksums for the frozen choices and their supporting inputs and outputs.

**Authorship.** Under the user's revised instructions, the Phase 5 implementation, runs, debugging, verification and working records are substantially AI-assisted. Page 4 of the course project description prohibits AI production of substantial project code or analysis and requests an AI-use disclosure. This record identifies the technical work performed. It does not certify the work for course submission.
