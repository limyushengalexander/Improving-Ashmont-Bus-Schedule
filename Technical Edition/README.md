# Ashmont technical edition

December 8, 2026. This edition collects revised documentation and source files for the October Ashmont transfer study. The reported waiting times, recommended departures and solver results come from the archived runs.

| Study | Files in this edition |
|---|---|
| Scope A, scheduled arrivals | [Validation memo (PDF)](Scope%20A/docs/Scope_A_Validation_Experiments_2026-11-22.pdf) · [Word](Scope%20A/docs/Scope_A_Validation_Experiments_2026-11-22.docx) · [Findings](Scope%20A/docs/VALIDATION_AND_EXPERIMENT_FINDINGS.md) · [Package guide](Scope%20A/README_FIRST.md) · [Experiment script](Scope%20A/experiments/scope_a_experiments.py) · [Memo generator](Scope%20A/docs/build_working_memo.py) |
| Scope B, original ten-day training set | [Phase 5 results](Scope%20B%20Phase%205/README.md) · [Experiment protocol](Scope%20B%20Phase%205/experiment_protocol.md) · [Julia solver](Scope%20B%20Phase%205/solve_phase5.jl) · [Download these three revised files together](Scope%20B%20Phase%205%20-%20Technical%20Files.zip) |
| Scope B, expanded sixteen-day training set | [Julia solver](Scope%20B%20Expanded%20Primary/phase5/solve_phase5.jl) · [Expanded study guide](../Scope%20B%20Expanded%20Primary/README.md) |

To run the models, follow the [repository instructions](../README.md#reproduce-the-optimization). The preparation command places the scripts shown above beside the correct input tables in a new run directory. Both Scope B solvers use the same Julia environment.

The [edition checksums](SHA256SUMS.txt) identify the files distributed here. The saved [original](../Scope%20B%20Phase%205/results/freeze) and [expanded](../Scope%20B%20Expanded%20Primary/phase5/results/freeze) timetable results are available in the current checkout. The [historical revision](https://github.com/limyushengalexander/Improving-Ashmont-Bus-Schedule/tree/52874677d625c4e599c59919e7ba8a2205772648) contains the exact files used for the original archive checks.
