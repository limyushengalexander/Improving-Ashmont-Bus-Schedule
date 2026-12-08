# Ashmont technical edition

December 8, 2026. This edition collects revised documentation and source files for the October Ashmont transfer study. The reported waiting times, recommended departures and solver results come from the archived runs.

| Study | Files in this edition |
|---|---|
| Scope A, scheduled arrivals | [Validation memo (PDF)](Scope%20A/docs/Scope_A_Validation_Experiments_2026-11-22.pdf) · [Word](Scope%20A/docs/Scope_A_Validation_Experiments_2026-11-22.docx) · [Findings](Scope%20A/docs/VALIDATION_AND_EXPERIMENT_FINDINGS.md) · [Package guide](Scope%20A/README_FIRST.md) · [Experiment script](Scope%20A/experiments/scope_a_experiments.py) · [Memo generator](Scope%20A/docs/build_working_memo.py) |
| Scope B, original ten-day training set | [Phase 5 results](Scope%20B%20Phase%205/README.md) · [Experiment protocol](Scope%20B%20Phase%205/experiment_protocol.md) · [Julia solver](Scope%20B%20Phase%205/solve_phase5.jl) · [Download these three revised files together](Scope%20B%20Phase%205%20-%20Technical%20Files.zip) |
| Scope B, expanded sixteen-day training set | [Julia solver](Scope%20B%20Expanded%20Primary/phase5/solve_phase5.jl) · [Expanded study guide](../Scope%20B%20Expanded%20Primary/README.md) |

To reproduce a result, start with the [repository instructions](../README.md#reproduce-the-optimization). The technical-edition scripts use the same inputs and directory layout as their archived counterparts. To run one, place it at the matching path in a separate working copy of the full project. For example, the expanded solver belongs at `Scope B Expanded Primary/phase5/solve_phase5.jl`. The Scope A files belong under `MBTA_All_In_One_Validated_ScopeA_2026-11-22/`.

The [original project record](https://github.com/limyushengalexander/Improving-Ashmont-Bus-Schedule/tree/b347a10406e58b67104419d84445974608edb166) preserves the source files, experiment protocols and evidence used to verify the published results. The [complete original Phase 5 ZIP](../Scope%20B%20Phase%205.zip) includes the logs, inputs and results. The [edition checksums](SHA256SUMS.txt) identify the revised files distributed here.
