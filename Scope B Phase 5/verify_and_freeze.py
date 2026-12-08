"""Reconcile primary and cross-check results; freeze only fully verified timetables."""
import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
MODEL = PROJECT / "MBTA_All_In_One_Validated_ScopeA_2026-11-22/model"
TRAIN = PROJECT / "Data Dec 6 2026/Scope B Training and Testing"
RESULTS = ROOT / "results"
SETS = {"nominal": 1, "P75": 132, "P90": 256, "P95": 342, "two_sided_P05_P95": 594, "historical": 11}
DEPARTURES = ["16:20", "16:50", "17:20", "17:50", "18:20", "18:52"]


def require(check, message):
    if not check:
        raise ValueError(message)


def records(path):
    with path.open(encoding="utf-8-sig", newline="") as src:
        return list(csv.DictReader(src))


def json_file(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def csv_bytes(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8-sig")


def nominal_evidence():
    rows = records(ROOT / "scope_a_copy/results/jump_optimized_connections.csv")
    audit = json_file(RESULTS / "enumeration_nominal/audit.json")
    require(len(rows) == 41 and sum(int(r["wait_seconds"]) for r in rows) == 30660
            and max(int(r["wait_seconds"]) for r in rows) == 1620, "Archived Julia nominal regression")
    require(audit["eligible_departures_scanned"] == 37 and audit["earliest_connections_verified"] == 41
            and audit["feasible_count"] == 71673 and audit["optimum_count"] == 1, "Archived Python regression")
    base = records(ROOT / "scope_a_copy/results/jump_baseline_connections.csv")
    require(sum(int(r["wait_seconds"]) for r in base) == 33240, "Published nominal timetable")


def checked_solver(case, size, score, optima, evidence):
    path = RESULTS / f"jump_{case}.csv"
    result, = records(path)
    replay_path = RESULTS / f"jump_replay_{case}.csv"
    replay = records(replay_path)
    log = ROOT / f"logs/jump_{case}.log"
    evidence.update([path, replay_path, log])
    require(result["termination_status"] == "OPTIMAL" and result["primal_status"] == "FEASIBLE_POINT",
            f"{case}: Solver status")
    require(int(result["scenarios"]) == len(replay) == size and log.stat().st_size > 0,
            f"{case}: Saved scenarios/log")
    require(float(result["relative_gap"]) <= 1e-9, f"{case}: Relative gap")
    for field in ("objective_total_sec", "objective_bound_total_sec", "replay_worst_total_sec"):
        require(abs(float(result[field]) - score) <= 1e-4, f"{case}: {field} disagrees with enumeration")
    retimed = tuple(map(int, result["solver_shifts_min"].split(";")))
    require(retimed in optima, f"{case}: Raw solver timetable absent from complete optimal set")
    require(max(int(r["total_wait_sec"]) for r in replay) == score, f"{case}: Independent solver replay")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", action="store_true", help="Create the freeze if all verifications pass")
    args = parser.parse_args()
    nominal_evidence()
    evidence = set()
    originals = records(ROOT / "logs/scope_a_before.csv")
    for row in originals:
        path = MODEL / row["relative"].replace("\\", "/")
        require(digest(path) == row["sha256"].lower(), f"Original Scope A file changed: {path}")
        evidence.add(path)
    frozen_inputs = json_file(TRAIN / "freeze_manifest.json")["csv_sha256"]
    for name in ("approach_a_candidate_boxes.csv", "training_arrivals.csv", "historical_training_scenarios.csv"):
        require(digest(TRAIN / name) == frozen_inputs[name], f"Frozen training input changed: {name}")
        evidence.add(TRAIN / name)
    enum = json_file(RESULTS / "enumeration.json")
    replay = json_file(RESULTS / "replay/summary.json")["experiments"]
    require(enum["feasible_count"] == 71673 and enum["eligible_departures"] == 37, "Enumeration universe")
    ties = defaultdict(list)
    for row in records(RESULTS / "enumeration_optima.csv"):
        ties[row["experiment"]].append(tuple(int(row[t]) for t in DEPARTURES))
    connections = records(RESULTS / "replay/selected_connections.csv")
    detailed = defaultdict(dict)
    for r in connections:
        key = r["case"], r["scenario"]
        require(r["opportunity_id"] not in detailed[key], f"Duplicate opportunity at {key}")
        wait = int(r["departure_sec"]) - int(r["ready_sec"])
        require(wait == int(r["wait_sec"]) and wait >= 0, f"Wait or catchability at {key}")
        detailed[key][r["opportunity_id"]] = wait
    constraints = records(RESULTS / "replay/selected_constraints.csv")
    require(all(r["passes"] == "True" for r in constraints), "Failed operating constraint")
    require(Counter(r["case"] for r in constraints) == {s: 25 for s in SETS}, "Operating constraint count")
    choices, metrics = [], []
    for case, size in SETS.items():
        e, d = enum["experiments"][case], replay[case]
        score = e["worst_total_wait_sec"]
        preferred = tuple(e["shift_minutes"])
        optimal = ties[case]
        rank = lambda v: (sum(n != 0 for n in v), sum(abs(n) for n in v), v)
        require(len(set(optimal)) == len(optimal) == e["optimal_timetable_count"]
                and min(optimal, key=rank) == preferred == tuple(d["shifts_min"]), f"{case}: Tie selection")
        per_scenario = [group for (s, _), group in detailed.items() if s == case]
        require(len(per_scenario) == size and all(len(group) == 41 for group in per_scenario),
                f"{case}: Missing independent connections")
        require(max(sum(group.values()) for group in per_scenario) == d["worst_total_wait_sec"] == score
                and d["feasible"] and d["stranded"] == 0 and d["replayed_waits"] == size * 41
                and d["heuristic_worst_total_sec"] >= score, f"{case}: Exact replay or heuristic")
        result = checked_solver(case, size, score, optimal, evidence)
        full = None
        if case not in ("nominal", "historical"):
            require(e["full_cartesian_vs_separate_max_schedules"] == 71673, f"{case}: Cartesian equivalence")
            full = checked_solver(case + "_full", size, score, optimal, evidence)
        if case == "nominal":
            require(preferred == (-2,0,-2,-1,2,0) and score == 30660 and d["max_individual_wait_sec"] == 1620,
                    "Robust zero-uncertainty regression")
        row = {"experiment": case, **{f"shift_{t.replace(':','')}_min": n for t,n in zip(DEPARTURES,preferred)}}
        choices.append(row)
        metrics.append(dict(experiment=case, scenario_count=size, formulation=result["formulation"],
                            termination=result["termination_status"], primal=result["primal_status"],
                            worst_total_wait_sec=score, worst_mean_wait_min=score/2460,
                            solver_incumbent_total_sec=result["objective_total_sec"],
                            solver_bound_total_sec=result["objective_bound_total_sec"], relative_gap=result["relative_gap"],
                            absolute_gap_total_sec=result["absolute_gap_total_sec"], build_sec=result["build_sec"],
                            solver_sec=result["solver_sec"], build_and_solve_sec=result["elapsed_sec"],
                            explicit_box_solver_sec=full["solver_sec"] if full else "",
                            enumeration_optima=len(optimal), raw_solver_shifts=result["solver_shifts_min"],
                            frozen_shifts=";".join(map(str,preferred)),
                            heuristic_worst_total_sec=d["heuristic_worst_total_sec"],
                            heuristic_excess_mean_min=d["heuristic_excess_total_sec"]/2460,
                            verified_individual_waits=d["replayed_waits"]))
    evidence.update([ROOT / name for name in ("solve_phase5.jl","enumerate_phase5.py","replay_phase5.py",
                    "verify_and_freeze.py","experiment_protocol.md","Project.toml","logs/scope_a_before.csv",
                    "logs/scope_a_jump_run.log")])
    evidence.update([RESULTS / name for name in ("enumeration.json","enumeration_optima.csv",
                    "enumeration_training_scores.csv","enumeration_nominal/audit.json")])
    evidence.update(p for p in (RESULTS / "replay").iterdir() if p.is_file())
    frozen = {"frozen_timetables.csv": csv_bytes(choices), "verification_summary.csv": csv_bytes(metrics)}
    manifest = dict(phase=5, experiments=list(SETS), heldout_evaluated=False,
                    frozen_csv_sha256={name:hashlib.sha256(content).hexdigest() for name,content in frozen.items()},
                    evidence_sha256={p.relative_to(PROJECT).as_posix():digest(p) for p in sorted(evidence)})
    frozen["freeze_manifest.json"] = (json.dumps(manifest,indent=2)+"\n").encode()
    folder = RESULTS / "freeze"
    if args.freeze:
        folder.mkdir(exist_ok=True)
    for name, content in frozen.items():
        target = folder / name
        if target.exists():
            require(target.read_bytes() == content, f"Freeze differs: {target}")
        else:
            require(args.freeze, f"Missing frozen file: {target}")
    if args.freeze:
        for name, content in frozen.items():
            target = folder / name
            if not target.exists():
                with target.open("xb") as out:
                    out.write(content)
    print(f"Verified six solutions, four explicit box solves, {len(connections):,} waits, "
          f"{len(constraints)} operating checks and {len(originals)} unchanged Scope A files.")


if __name__ == "__main__":
    main()
