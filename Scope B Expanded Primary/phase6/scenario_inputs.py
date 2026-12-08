"""Phase 6 inputs, timeline and freeze checks."""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
INPUTS = HERE.parent / "inputs"
MODEL = ROOT / "MBTA_All_In_One_Validated_ScopeA_2026-11-22" / "model" / "inputs"
OLD_INPUTS = ROOT / "Data Dec 6 2026" / "Scope B Training and Testing"
RESULTS = {"original": ROOT / "Scope B Phase 5" / "results", "expanded": HERE.parent / "phase5" / "results"}
CASES = ("nominal", "P75", "P90", "P95", "two_sided_P05_P95", "historical")
SHIFT_TIMES = ("1620", "1650", "1720", "1750", "1820", "1852")
SHIFT_COLS = [f"shift_{t}_min" for t in SHIFT_TIMES]
PRIMARY = ("published", "scope_a", "original_P95", "original_historical", "expanded_P95", "expanded_historical")
TEST = [f"2026-10-{day}" for day in (26, 27, 28, 29, 30)]
COMPLETE = [day for day in TEST if day != "2026-10-27"]
SHORT_SEC = 600
TRACKED = {}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def track(path):
    TRACKED[path.relative_to(ROOT).as_posix()] = sha256(path)
    return path


def read_rows(path):
    with track(path).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def read_json(path):
    return json.loads(track(path).read_text(encoding="utf-8-sig"))


def check(condition, message):
    if not condition:
        raise ValueError(message)


def write_rows(name, rows):
    folder = HERE / "tables"
    folder.mkdir(exist_ok=True)
    with (folder / (name + ".csv")).open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def read_frozen():
    shifts = {"published": (0,) * 6}
    evidence = {}
    for fit, folder in RESULTS.items():
        manifest = read_json(folder / "freeze" / "freeze_manifest.json")
        frozen = folder / "freeze" / "frozen_timetables.csv"
        verification = folder / "freeze" / "verification_summary.csv"
        for artifact in (frozen, verification):
            check(sha256(artifact) == manifest["frozen_csv_sha256"][artifact.name], f"{fit} freeze digest differs")
        replay = folder / "replay" / "summary.json"
        check(sha256(replay) in manifest["evidence_sha256"].values(), f"{fit} heuristic evidence digest differs")
        verify = {r["experiment"]: r for r in read_rows(verification)}
        recorded = read_json(replay)["experiments"]
        rows = read_rows(frozen)
        check([r["experiment"] for r in rows] == list(CASES), f"Unexpected {fit} freeze rows")
        for row in rows:
            case = row["experiment"]
            check(verify[case]["termination"] == "OPTIMAL", f"Unverified {fit} {case}")
            key = "scope_a" if case == "nominal" else f"{fit}_{case}"
            shift = tuple(int(row[k]) for k in SHIFT_COLS)
            check(shifts.get(key, shift) == shift, "Nominal freezes disagree")
            shifts[key] = shift
            heur = f"{fit}_heuristic_{case}"
            shifts[heur] = tuple(recorded[case]["heuristic_shifts_min"])
            check(len(shifts[heur]) == 6, "Expected six heuristic shifts")
            evidence[fit,case] = (key, heur, int(verify[case]["worst_total_wait_sec"]),
                                  int(recorded[case]["heuristic_worst_total_sec"]))
    check(shifts["scope_a"] == (-2,0,-2,-1,2,0), "Nominal timetable mismatch")
    return shifts, evidence


def load_scenarios(incoming):
    prep_manifest = read_json(INPUTS / "freeze_manifest.json")
    for name in ("approach_a_candidate_boxes.csv", "historical_training_scenarios.csv",
                 "historical_heldout_scenarios.csv", "heldout_arrivals.csv"):
        check(sha256(INPUTS / name) == prep_manifest["csv_sha256"][name], f"Frozen input digest differs for {name}")
    headers = [f"R{r['route_id']}_{r['arrival_time'].replace(':', '')}" for r in incoming]
    routes = np.array([int(r["route_id"]) for r in incoming])
    patterns, groups, origins = {}, {"nominal": ["nominal"]}, {}

    def add(name, delays, kind):
        values = np.asarray(delays, dtype=np.int64)
        check(values.shape == (41,), f"Wrong number of delays for {name}")
        if name in patterns:
            check(np.array_equal(patterns[name], values), f"Conflicting {name} delays")
        patterns[name], origins[name] = values, kind

    add("nominal", np.zeros(41, dtype=int), "nominal")
    for fit, src, counts in (("original", OLD_INPUTS, [1,132,256,342,594]), ("expanded", INPUTS, [1,120,256,361,644])):
        config = read_rows(src / "approach_a_candidate_boxes.csv")
        for case, expected in zip(CASES[:-1], counts):
            row, = [r for r in config if r["candidate_set"] == case]
            names = []
            for a in range(int(row["route_22_lower_min"]), int(row["route_22_upper_min"]) + 1):
                for b in range(int(row["route_23_lower_min"]), int(row["route_23_upper_min"]) + 1):
                    name = "nominal" if a == b == 0 else f"r22_{a}_r23_{b}"
                    add(name, 60 * np.where(routes == 22, a, b), "nominal" if name == "nominal" else "box")
                    names.append(name)
            check(len(names) == int(row["scenario_count"]) == expected, f"Unexpected {fit} {case} box")
            if case != "nominal":
                groups[f"{fit}_{case}"] = names
        rows = read_rows(src / "historical_training_scenarios.csv")
        check(list(rows[0])[2:] == headers and rows[0]["scenario_id"] == "nominal", "Training headers/order")
        check(len(rows) == (11 if fit == "original" else 17), "Training scenario count")
        days = []
        for row in rows:
            date = row["service_date"] or "nominal"
            check(date == "nominal" or date < TEST[0], "Test date present in training")
            add(date, [int(row[h]) for h in headers], "nominal" if date == "nominal" else "training")
            days.append(date)
        check(len(set(days)) == len(days), f"{fit} duplicate training dates")
        groups[f"{fit}_historical"], groups[f"{fit}_training_days"] = days, days[1:]
    check(set(groups["original_training_days"]) <= set(groups["expanded_training_days"]), "Training nesting")
    held = read_rows(INPUTS / "historical_heldout_scenarios.csv")
    check(list(held[0])[2:] == headers and [r["service_date"] for r in held] == TEST, "Held-out dates/headers")
    for row in held:
        add(row["service_date"], [int(row[h]) for h in headers], "heldout")
    old_test = read_rows(OLD_INPUTS / "historical_heldout_scenarios.csv")
    check(list(old_test[0])[2:] == headers and [r["service_date"] for r in old_test] == COMPLETE,
          "Complete-case held-out header/dates")
    for row in old_test:
        check(np.array_equal(patterns[row["service_date"]], [int(row[h]) for h in headers]),
              "Original held-out delays changed in the expanded inputs")
    groups["complete_test_4"], groups["full_test_5"] = COMPLETE, TEST
    detail = {(r["service_date"], int(r["opportunity_index"]) - 1): r for r in read_rows(INPUTS / "heldout_arrivals.csv")}
    check(len(detail) == 205, "Expected 205 held-out opportunity records")
    for day in TEST:
        for i, inc in enumerate(incoming):
            r = detail[day, i]
            check(r["nominal_opportunity_id"] == inc["opportunity_id"] and r["route_id"] == inc["route_id"]
                  and int(r["scheduled_sec"]) == int(inc["arrival_sec"])
                  and int(r["estimated_sec"]) - int(r["scheduled_sec"]) == int(r["delay_sec"]) == patterns[day][i],
                  f"Held-out detail mismatch at {day}, {i+1}")
    imputed = [(day,i) for (day,i),r in detail.items() if int(r["imputed"])]
    check(len(imputed) == 1 and imputed[0][0] == "2026-10-27", "Unexpected held-out imputation mask")
    return patterns, groups, origins, detail


