# Improving transfers at Ashmont

Can small changes to six Route 215 departures from Ashmont toward Quincy Center reduce waiting for riders arriving on Routes 22 and 23? The project compares the published timetable, a deterministic schedule, and robust schedules designed around route-wide delays or historical trip-by-trip delays.

The [technical edition](Technical%20Edition/README.md) collects the revised validation memo, experiment notes and source files. The reproduction instructions below use the verified experiment snapshots.

## The seven project phases

Scope A established the benchmark by choosing the six departure times under the assumption that every bus runs on schedule. The seven phases below describe how Scope B used October arrival estimates to design and test timetables for days when buses arrive early or late.

| Phase | What we did |
|---|---|
| 1. Data collection, preparation and validation | Matched October operations records to 861 scheduled arrivals at Ashmont. We retained 831 monthly arrival estimates and 22 additional MBTA LAMP estimates, and flagged the eight arrivals still missing. |
| 2. Training and testing dataset preparation | First split the 14 days with complete records into 10 training days and four test days. Then expanded the study to 16 training days and five test days, marking each value estimated to fill a gap. |
| 3. Uncertainty-set design | Used training data to define two kinds of delay scenarios. In Approach A, all arrivals on a route share one delay. In Approach B, each of the 41 arrivals keeps its own delay from a historical training day. Both include an all-on-time case. |
| 4. Mathematical formulation and robust counterpart | For each scenario set, chose one Route 215 timetable to minimize the largest scenario-average wait across the 41 transfers. The model allows time to walk and board, preserves vehicle assignments, and limits changes to the gaps between departures. |
| 5. Implementation, optimization and verification | Solved the models in Julia/JuMP, checked the answers independently against all 71,673 feasible timetables, and froze the verified departure times before testing. |
| 6. Common performance evaluation | Compared fixed timetables under the same delay scenarios. We reported the four complete test days separately from the full five-day test week, which includes one estimated value for a missing arrival. |
| 7. Interpretation and final deliverables | Explained which transfers gained or lost time and what the results mean for timetable planning. The [ten-page report](Phase%207/10-page%20report/Ashmont_Technical_Report_10_Pages.pdf), presentation and video materials communicate those findings. |

## Phase 7 deliverables

| Deliverable | Files |
|---|---|
| Technical report | [PDF](Phase%207/report/Ashmont_Technical_Report.pdf) · [Editable Word document](Phase%207/report/Ashmont_Technical_Report.docx) |
| Ten-minute presentation | [PowerPoint with speaker notes](Phase%207/presentation/Ashmont_Transfer_Planning.pptx) |
| Five-minute video | [Team recording page](Phase%207/video/README.md) · [Timed three-speaker script](Phase%207/video/Recording_Script.md) · [Silent slide sequence for recording](Phase%207/video/Ashmont_Recording_Visuals.mp4) |

The recording page is the stable link on page one of the report. The team will add the version with their own voices there after recording.

## Findings

Average waits below are modeled minutes per transfer opportunity **after** the three-minute walking and boarding allowance. Every incoming trip gets equal weight. Route 215 follows the selected timetable in each replay.

| Fixed Route 215 timetable | On-time mean | Worst average across the common 361 route-delay scenarios | Four complete test days | Five-day test week |
|---|---:|---:|---:|---:|
| Published MBTA | 13.51 | 16.51 | 15.62 | 15.65 |
| Scope A, deterministic | 12.46 | 16.73 | 16.11 | 16.32 |
| Scope B, expanded P95 box | 14.66 | 15.68 | 15.78 | 15.57 |
| Scope B, expanded historical | 13.34 | 16.68 | 14.95 | 14.90 |

The historical timetable saved 154 opportunity-minutes against the published service on the five held-out days. Of 205 transfers, 93 waits fell, 99 rose and 13 stayed the same. Eight opportunities lost a connection and waited 28 or 32 minutes longer. The four-day comparison covers October 26, 28, 29 and 30. The full five-day comparison adds October 27, with 40 available arrivals and one imputed arrival. The test is retrospective. [All comparison metrics](Scope%20B%20Expanded%20Primary/phase6/tables/main_comparison.csv) · [Individual held-out transfer records](Scope%20B%20Expanded%20Primary/phase6/tables/heldout_connections.csv)

## Reproduce the optimization

Clone the repository and run these commands from its root. The published solver inputs and checksums are included. The Julia models use HiGHS through JuMP. The saved runs used Julia 1.13.0, JuMP 1.31.2 and HiGHS.jl 1.25.4. The [Julia environment](reproducibility/julia/Project.toml) and its lockfile are included.

```text
julia --project=reproducibility/julia -e "using Pkg; Pkg.instantiate()"
```

On Windows PowerShell, run all six expanded optimizations with this command. Choose a fresh output directory on each run. The driver checks the frozen inputs and saves separate solver logs and results.

```powershell
& "./Scope B Expanded Primary/phase5/run_julia.ps1" -JuliaProject (Resolve-Path "reproducibility/julia").Path -OutputDirectory "./rerun-expanded"
```

On macOS or Linux, run the same Julia implementation with the following commands.

```sh
mkdir rerun-expanded
MBTA_EXPANDED_SOLVER_OUTPUT="$PWD/rerun-expanded" julia --project=reproducibility/julia "Scope B Expanded Primary/phase5/solve_phase5.jl" all
```

The nominal run should return **12.463414634 minutes** with shifts **(−2, 0, −2, −1, +2, 0)**. The historical run should return **39,343 total seconds** in its worst training scenario, equivalent to **15.993089431 minutes** per opportunity. P95 has two exact optima. The [verification summary](Scope%20B%20Expanded%20Primary/phase5/results/freeze/verification_summary.csv) gives all six objective values and the tie-broken timetable alongside the raw solver choice.

### Verify the saved results

With Python 3.12, the following commands check the input freeze, all six solver solutions and operating checks, and the independent held-out replay. The full Python environment also supports regeneration of the figures. The frozen expanded experiment guide gives the sequence for fresh enumeration in a separate working copy.

```text
python -m pip install -r reproducibility/requirements.txt
python -B "Scope B Expanded Primary/freeze_inputs.py"
python -B reproducibility/verify_repository.py
python -B "Scope B Expanded Primary/phase6/audit_evaluation.py"
python -B reproducibility/study_sources.py verify
```

The archived Windows freeze procedure also directly reconciles Julia and enumeration evidence. To repeat that check on Windows, run `python -B "Scope B Expanded Primary/phase5/verify_and_freeze.py"`.

The last command rebuilds the six compact validation CSVs and four upstream imputation evidence CSVs in temporary storage from the [study extracts](Data%20Dec%206%202026/study_extracts/manifest.json) and dated GTFS feeds, then checks the outputs against the saved files. The extract includes 8,232 monthly time points and 24,676 LAMP stop events matching the 861 scheduled study trips, plus the separately preserved original 864-row [Ashmont terminal extract](Data%20Dec%206%202026/LAMP_ALL_Ashmont_October_2026.parquet). The system-wide ALL and RECENT Parquet exports and the full-year monthly ZIP are local bulk sources. Their study-relevant records are available here. To export again from the original ALL Parquet and monthly ZIP, put them in the data folder and run `python reproducibility/study_sources.py export --output new-study-extracts`.

## Project files

| Directory or file | Purpose |
|---|---|
| [Scope A master](MBTA_All_In_One_Validated_ScopeA_2026-11-22/README_FIRST.md) | Published schedule, assumptions, nominal model, original data and interim materials. Later evidence of the actual Julia runs is in the Scope B archives. |
| [Data Dec 6 2026](Data%20Dec%206%202026/Scope_B_Final_Data_Validation.md) | Historical schedules, operational estimates, source reconciliation, missing-data flags and the original complete-day training/test inputs. The October 14 GTFS ZIP is at the repository root as expected by the preparation scripts. |
| [Scope B Phase 5](Scope%20B%20Phase%205/README.md) | Original ten-training-day models, Julia results, enumeration and frozen schedules. The root `Scope B Phase 5.zip` is also an input to the preservation check. |
| [Expanded 16/5 preparation](Scope%20B%20Expanded%2016-5/README.md) | Sixteen training days, five test days, imputation evidence and training-only calibration. |
| [Expanded primary analysis](Scope%20B%20Expanded%20Primary/README.md) | Verified primary models, all fixed timetables, common comparisons, figures, limitations and future work. |
