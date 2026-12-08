"""Verify the six primary solves, exact enumeration and earliest-catch replay before Phase 6."""
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent
PROJECT = PACKAGE.parent
RESULTS = HERE / "results"
sys.path.insert(0, str(PACKAGE))
from freeze_inputs import csv_content, csv_rows, require, sha, write_freeze

CASES = {"nominal": 1, "P75": 120, "P90": 256, "P95": 361, "two_sided_P05_P95": 644, "historical": 17}
ORDER = ["16:20", "16:50", "17:20", "17:50", "18:20", "18:52"]
MODEL = PROJECT / "MBTA_All_In_One_Validated_ScopeA_2026-11-22/model"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def preference(v):
    return sum(n != 0 for n in v), sum(abs(n) for n in v), v


def protected_files():
    original = PROJECT / "Scope B Expanded 16-5/audit/preserved_before.json"
    baseline = PROJECT / "Scope B Phase 5/logs/scope_a_before.csv"
    saved = read_json(original)
    for name, checksum in saved.items():
        require(digest(PROJECT / name) == checksum, f"Protected source changed: {name}")
    scope_a = csv_rows(baseline)
    for r in scope_a:
        require(digest(MODEL / r["relative"]) == r["sha256"].lower(), r["relative"])
    return {original, baseline}, len(saved), len(scope_a)


def main():
    evidence, num_original, num_scope_a = protected_files()
    inputs = PACKAGE / "inputs"
    input_manifest = inputs / "freeze_manifest.json"
    for name, checksum in read_json(input_manifest)["csv_sha256"].items():
        require(digest(inputs / name) == checksum, f"Frozen input changed: {name}")
    evidence.update((input_manifest, PACKAGE/"freeze_inputs.py", HERE/Path(__file__).name,
                     HERE/"experiment_protocol.md", HERE/"Project.toml", HERE/"solve_phase5.jl",
                     HERE/"enumerate_phase5.py", HERE/"replay_phase5.py"))
    enum_path = RESULTS / "enumeration.json"
    enum = read_json(enum_path)
    require((enum["raw_timetable_count"], enum["feasible_count"], enum["eligible_departures"]) ==
            (114688, 71673, 37), "Enumeration universe")
    ties = defaultdict(list)
    for row in csv_rows(RESULTS / "enumeration_optima.csv"):
        ties[row["experiment"]].append(tuple(int(row[t]) for t in ORDER))
    summary = read_json(RESULTS / "replay/summary.json")["experiments"]
    constraints = csv_rows(RESULTS / "replay/selected_constraints.csv")
    require(all(r["passes"] == "True" for r in constraints) and
            Counter(r["case"] for r in constraints) == {k:25 for k in CASES}, "Operating constraints")
    def connection_key(row):
        return row["case"], row["scenario"]
    connections = defaultdict(dict)
    with (RESULTS / "replay/selected_connections.csv").open(encoding="utf-8-sig", newline="") as stream:
        for r in csv.DictReader(stream):
            group = connections[connection_key(r)]
            op = r["opportunity_id"]
            w = int(r["departure_sec"]) - int(r["ready_sec"])
            require(op not in group and w == int(r["wait_sec"]) and w >= 0, "Individual connection")
            require(int(r["ready_sec"]) == int(r["scheduled_arrival_sec"]) + int(r["delay_sec"]) + 180, "Readiness")
            group[op] = w
    all_opps = {r["opportunity_id"] for r in csv_rows(MODEL / "inputs/incoming.csv")}
    exact = {(r["experiment"], r["scenario"]):int(r["total_wait_sec"])
             for r in csv_rows(RESULTS/"enumeration_training_scores.csv")}
    require(len(exact) == sum(CASES.values()) and set(exact) == set(connections), "All scenarios accounted for")
    require(all(set(group) == all_opps and sum(group.values()) == exact[key]
                for key,group in connections.items()), "Opportunity register and scenario totals")
    choices, metrics = [], []
    for case, size in CASES.items():
        enum_case, replay = enum["experiments"][case], summary[case]
        primary = RESULTS / f"jump_{case}.csv"
        solver_replay = RESULTS / f"jump_replay_{case}.csv"
        log = HERE / f"logs/jump_{case}.log"
        solver, = csv_rows(primary)
        evidence.update((primary, solver_replay, log))
        require(log.stat().st_size > 0 and solver["termination_status"] == "OPTIMAL"
                and solver["primal_status"] == "FEASIBLE_POINT", f"{case}: Julia termination")
        sol_scores = csv_rows(solver_replay)
        require(len(sol_scores) == len({r["scenario_id"] for r in sol_scores}) == size == int(solver["scenarios"])
                == enum_case["scenario_count"], f"{case}: Scenario count")
        totals = [v for (name, _), v in exact.items() if name == case]
        score = enum_case["worst_total_wait_sec"]
        require(len(totals) == size and max(totals) == score == replay["worst_total_wait_sec"]
                == max(int(r["total_wait_sec"]) for r in sol_scores), f"{case}: Worst score")
        require(all(abs(float(solver[k]) - score) < 1e-4 for k in (
            "objective_total_sec","objective_bound_total_sec","replay_worst_total_sec"))
            and abs(float(solver["relative_gap"])) <= 1e-9, f"{case}: Objective and bound")
        raw = tuple(map(int, solver["solver_shifts_min"].split(";")))
        optimal = ties[case]
        preferred = min(optimal, key=preference)
        require(len(set(optimal)) == len(optimal) == enum_case["optimal_timetable_count"] and raw in optimal
                and preferred == tuple(enum_case["shift_minutes"]) == tuple(replay["shifts_min"]), f"{case}: Tie-break")
        require(replay["stranded"] == 0 and replay["feasible"] and replay["every_scenario_reconciled"]
                and replay["replayed_waits"] == size*41 and replay["heuristic_worst_total_sec"] >= score,
                f"{case}: Replay")
        if case != "historical":
            require(enum_case["full_cartesian_vs_separate_max_schedules"] == 71673, f"{case}: Box maxima")
        if case == "nominal":
            require(preferred == (-2,0,-2,-1,2,0) and score == 30660 and len(optimal) == 1, "Scope A regression")
        choices.append({"experiment":case, **{f"shift_{t.replace(':','')}_min":v for t,v in zip(ORDER,preferred)}})
        metrics.append(dict(experiment=case, scenario_count=size, formulation=solver["formulation"],
            termination=solver["termination_status"], primal=solver["primal_status"], worst_total_wait_sec=score,
            worst_mean_wait_min=score/2460, solver_incumbent_total_sec=solver["objective_total_sec"],
            solver_bound_total_sec=solver["objective_bound_total_sec"], relative_gap=solver["relative_gap"],
            absolute_gap_total_sec=solver["absolute_gap_total_sec"], build_sec=solver["build_sec"],
            solver_sec=solver["solver_sec"], build_and_solve_sec=solver["elapsed_sec"], enumeration_optima=len(optimal),
            raw_solver_shifts=solver["solver_shifts_min"], frozen_shifts=";".join(map(str,preferred)),
            heuristic_worst_total_sec=replay["heuristic_worst_total_sec"], verified_individual_waits=size*41))
    evidence.update((enum_path, RESULTS/"enumeration_optima.csv", RESULTS/"enumeration_training_scores.csv"))
    evidence.update(p for p in (RESULTS/"replay").iterdir() if p.is_file())
    evidence.update((HERE/"run_julia.ps1", HERE/"logs/primary_execution.log"))
    output = {"frozen_timetables.csv":csv_content(choices), "verification_summary.csv":csv_content(metrics)}
    manifest_file = RESULTS / "freeze/freeze_manifest.json"
    sealed = (read_json(manifest_file)["sealed_at_utc"] if manifest_file.exists()
              else datetime.now(timezone.utc).isoformat())
    manifest = dict(phase=5, experiments=list(CASES), sealed_at_utc=sealed, heldout_evaluated=False,
                    protected_previous_files=num_original, protected_scope_a_model_files=num_scope_a,
                    verified_waits=sum(CASES.values())*41, verified_operating_checks=len(constraints),
                    frozen_csv_sha256={k:sha(v) for k,v in output.items()},
                    evidence_sha256={p.relative_to(PROJECT).as_posix():digest(p) for p in sorted(evidence)})
    output["freeze_manifest.json"] = (json.dumps(manifest, indent=2)+"\n").encode()
    write_freeze(RESULTS / "freeze", output)
    print(f"Sealed 6 verified timetable vectors, 57,359 waits, 150 operating checks. "
          f"Preserved {num_original} previous and {num_scope_a} Scope A files.")


if __name__ == "__main__":
    main()
