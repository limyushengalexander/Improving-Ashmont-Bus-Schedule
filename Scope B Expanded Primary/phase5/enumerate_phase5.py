"""Independent finite-grid verifier. Run with Python and NumPy from any directory.

All waiting is evaluated from actual earliest catchable departures in seconds.
The historical input is explicitly restricted to the frozen training table.
"""
import csv
import hashlib
import itertools
import json
import time
from bisect import bisect_left
from collections import Counter
from pathlib import Path

import numpy as np


HERE = Path(__file__).resolve().parent
INPUT = HERE.parent.parent / "MBTA_All_In_One_Validated_ScopeA_2026-11-22/model/inputs"
TRAIN = HERE.parent / "inputs"
RESULTS = HERE / "results"
RT = (22, 23)
ALLOWANCE = 180
TRAINING_DATES = tuple(f"2026-10-{day:02d}" for day in (1, 2, 5, 6, 7, 8, 9, 13, 14, 15, 16, 19, 20, 21, 22, 23))
EXPECTED_AXES = ((0, 0, 0, 0), (0, 11, 0, 9), (0, 15, 0, 15), (0, 18, 0, 18), (-4, 18, -9, 18))
CASE_ORDER = ("nominal", "P75", "P90", "P95", "two_sided_P05_P95", "historical")


def records(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inputs():
    sources = ("historical_training_scenarios.csv", "approach_a_candidate_boxes.csv", "training_arrivals.csv")
    freeze = json.loads((TRAIN / "freeze_manifest.json").read_bytes())
    for name in sources:
        require(hashlib.sha256((TRAIN / name).read_bytes()).hexdigest() == freeze["csv_sha256"][name],
                f"Frozen input changed: {name}")
    config = json.loads((INPUT / "adopted_scope_a_config.json").read_bytes())
    require(config["transfer_allowance_seconds"] == ALLOWANCE, "Transfer allowance differs")
    incoming = records(INPUT / "incoming.csv")
    departing = sorted(records(INPUT / "outgoing.csv"), key=lambda r: int(r["departure_sec"]))
    slots = [f"R{r['route_id']}_{r['arrival_time'].replace(':', '')}" for r in incoming]
    require(Counter(r["route_id"] for r in incoming) == {"22": 18, "23": 23}
            and len(departing) == 37 and len(set(slots)) == 41, "Unexpected opportunity domain")
    scenarios = {}
    require(tuple(freeze["training_dates"]) == TRAINING_DATES, "Unexpected frozen training dates")
    for row in records(TRAIN / sources[0]):
        require(list(row)[2:] == slots, "Scenario columns differ from Scope A opportunity order")
        require(row["scenario_id"] not in scenarios, "Duplicate training scenario")
        scenarios[row["scenario_id"]] = np.array([int(row[s]) for s in slots], dtype=np.int32)
    require(list(scenarios) == ["nominal", *["day_" + d for d in freeze["training_dates"]]]
            and len(scenarios) == 17 and not scenarios["nominal"].any(), "Training dates or nominal changed")
    seen = set()
    imputed = 0
    for row in records(TRAIN / sources[2]):
        date = row["service_date"]
        index = int(row["opportunity_index"]) - 1
        require(date in TRAINING_DATES and 0 <= index < len(incoming), "Unexpected long-form observation")
        entry = incoming[index]
        require((date, index) not in seen and row["nominal_opportunity_id"] == entry["opportunity_id"]
                and row["nominal_trip_id"] == entry["trip_id"] and row["route_id"] == entry["route_id"]
                and int(row["scheduled_sec"]) == int(entry["arrival_sec"]), "Nominal opportunity mismatch")
        seen.add((date, index))
        delay = int(row["delay_sec"])
        require(delay == int(row["estimated_sec"]) - int(row["scheduled_sec"])
                and delay == scenarios["day_" + date][index], "Training delay disagrees with event times")
        imputed += int(row["imputed"])
        if date == "2026-10-07" and slots[index] == "R22_181200":
            require(int(row["estimated_sec"]) == 18 * 3600 + 20 * 60 + 45 and row["imputed"] == "1",
                    "October 7 central imputation changed")
    require(len(seen) == 656 and imputed == 7, "Incomplete frozen training panel")
    boxes = {}
    for row in records(TRAIN / sources[1]):
        axes = tuple(range(int(row[f"route_{r}_lower_min"]), int(row[f"route_{r}_upper_min"]) + 1)
                     for r in RT)
        require(len(axes[0]) * len(axes[1]) == int(row["scenario_count"]), "Box size differs")
        require(row["candidate_set"] not in boxes, "Duplicate adopted box")
        boxes[row["candidate_set"]] = axes
    require(tuple(boxes) == CASE_ORDER[:-1], "Adopted boxes differ")
    require(tuple((x.start, x.stop - 1, y.start, y.stop - 1) for x, y in boxes.values()) == EXPECTED_AXES,
            "Unapproved box axes")
    return incoming, departing, scenarios, boxes


def feasible_schedules(departing):
    movement = [i for i, r in enumerate(departing) if int(r["is_adjustable"])]
    limits = records(INPUT / "shift_bounds_checked.csv")
    require([departing[i]["departure_time"][:5] for i in movement] == [r["departure"] for r in limits]
            and len(movement) == 6, "Shift order differs from checked limits")
    ranges = [range(int(r["earliest_shift_min"]), int(r["latest_shift_min"]) + 1) for r in limits]
    shifts = np.array(list(itertools.product(*ranges)), dtype=np.int32)
    raw_count = len(shifts)
    by_id = {departing[i]["trip_id"]: shifts[:, k] * 60 for k, i in enumerate(movement)}
    feasible = np.ones(raw_count, dtype=bool)
    links = records(INPUT / "vehicle_links.csv")
    pairs = records(INPUT / "headway_limits.csv")
    require(len(links) == 12 and len(pairs) == 7, "Unexpected operating links")
    for r in links:
        gap = int(r["scheduled_gap_sec"]) + by_id.get(r["successor_trip_id"], 0) - by_id.get(r["predecessor_trip_id"], 0)
        feasible &= gap >= int(r["minimum_gap_sec"])
    for r in pairs:
        gap = int(r["scheduled_headway_sec"]) + by_id.get(r["later_trip_id"], 0) - by_id.get(r["earlier_trip_id"], 0)
        feasible &= (gap >= int(r["minimum_headway_sec"])) & (gap <= int(r["maximum_headway_sec"]))
    shifts = shifts[feasible]
    require(len(shifts) == 71_673 and np.any((shifts == 0).all(axis=1)), "Unexpected feasibility result")
    times = np.array([int(r["departure_sec"]) for r in departing], dtype=np.int32)
    # Each column below represents a timetable. All 37 eligible departures are retained.
    departures = np.tile(times[:, None], (1, len(shifts)))
    departures[movement] += 60 * shifts.T
    require(np.all(np.diff(departures, axis=0) > 0), "Departure ordering changed")
    return raw_count, shifts, departures


class EarliestWait:
    def __init__(self, departures):
        self.departures = departures
        self.earliest_time = departures.min(axis=1)
        self.latest_time = departures.max(axis=1)
        require(np.all(np.diff(self.earliest_time) > 0) and np.all(np.diff(self.latest_time) > 0),
                "Nonmonotone envelope for early departure search")

    def at(self, ready):
        # Bracket the first catch using envelopes computed across *all* feasible schedules.
        # At first, some timetable can make this departure. At last, every timetable can.
        first = int(np.searchsorted(self.latest_time, ready, side="left"))
        last = int(np.searchsorted(self.earliest_time, ready, side="left"))
        require(last < len(self.departures), f"No guaranteed onward service at {ready}")
        earliest = self.departures[last]
        for i in reversed(range(first, last)):
            candidate = self.departures[i]
            earliest = np.where(candidate >= ready, candidate, earliest)
        return earliest - ready

    def total(self, readiness):
        total = np.zeros(self.departures.shape[1], dtype=np.int32)
        for ready in readiness:
            total += self.at(int(ready))
        return total


def box_scores(axes, route_scores):
    # Explicitly visit every combined scenario for every feasible timetable, and compare
    # to the sum of route-specific maxima. Both calculations use integer waiting seconds.
    worst = np.zeros_like(next(iter(route_scores[22].values())))
    for a, b in itertools.product(*axes):
        np.maximum(worst, route_scores[22][a] + route_scores[23][b], out=worst)
    separated = sum(np.maximum.reduce([route_scores[r][d] for d in axis]) for r, axis in zip(RT, axes))
    require(np.array_equal(worst, separated), "Explicit Cartesian max differs from separate route maxima")
    return worst


def preference(shifts):
    signed = tuple(int(k) for k in shifts)
    return sum(k != 0 for k in signed), sum(abs(k) for k in signed), signed


def replay(readiness, departures):
    # Independent scalar lookup at the winning timetable; use all 37 ordered clocks.
    waits = []
    for ready in readiness:
        at = bisect_left(departures, ready)
        require(at < len(departures), "No catchable onward departure")
        waits.append(departures[at] - int(ready))
    return sum(waits), max(waits), waits.count(0)


def main():
    start = time.perf_counter()
    incoming, departing, historical, boxes = inputs()
    raw_count, shifts, departures = feasible_schedules(departing)
    evaluator = EarliestWait(departures)
    ready = np.array([int(r["arrival_sec"]) + ALLOWANCE for r in incoming], dtype=np.int32)
    routes = np.array([int(r["route_id"]) for r in incoming])
    route_scores = {}
    for i, route in enumerate(RT):
        values = sorted({k for axes in boxes.values() for k in axes[i]})
        route_scores[route] = {k: evaluator.total(ready[routes == route] + 60 * k) for k in values}
    shared_seconds = time.perf_counter() - start
    results, tied_rows, score_rows = {}, [], []
    columns = [r["departure_time"][:5] for r in departing if int(r["is_adjustable"])]
    for name in CASE_ORDER:
        case_start = time.perf_counter()
        if name == "historical":
            by_scenario = {k: evaluator.total(ready + v) for k, v in historical.items()}
            worst = np.maximum.reduce(list(by_scenario.values()))
            scenario_data = [(k, ready + v) for k, v in historical.items()]
        else:
            axes = boxes[name]
            worst = box_scores(axes, route_scores)
            scenario_data = [(f"r22_{a:+d}_r23_{b:+d}", ready + 60 * np.where(routes == 22, a, b))
                             for a, b in itertools.product(*axes)]

        best = int(worst.min())
        winners = np.flatnonzero(worst == best)
        representative = min(winners, key=lambda i: preference(shifts[i]))
        winner = shifts[representative].tolist()
        for i in winners:
            tied_rows.append(dict(experiment=name, **dict(zip(columns, shifts[i].tolist()))))
        clocks = departures[:, representative].tolist()
        worst_scenarios = []
        for ordinal, (label, times) in enumerate(scenario_data):
            total, longest, zero = replay(times.tolist(), clocks)
            if name == "historical":
                vector_total = by_scenario[label][representative]
            else:
                a = axes[0][ordinal // len(axes[1])]
                b = axes[1][ordinal % len(axes[1])]
                vector_total = route_scores[22][a][representative] + route_scores[23][b][representative]
            require(total == int(vector_total) and total <= best, f"Scalar replay mismatch for {name} {label}")
            if total == best:
                worst_scenarios.append(label)
            score_rows.append(dict(experiment=name, scenario=label, total_wait_sec=total,
                                   mean_wait_min=total / (41 * 60), max_individual_wait_sec=longest,
                                   zero_wait_opportunities=zero))
        require(worst_scenarios, "Worst scenario missing")
        if name == "nominal":
            require(best == 30660 and len(winners) == 1 and winner == [-2, 0, -2, -1, 2, 0],
                    "Nominal regression failure")
        results[name] = dict(scenario_count=len(scenario_data), feasible_count=len(shifts),
                             optimal_timetable_count=len(winners), worst_total_wait_sec=best,
                             mean_wait_min=best / (41 * 60), shift_minutes=winner,
                             worst_scenarios=worst_scenarios, earliest_scalar_replay_pass=True,
                             full_cartesian_vs_separate_max_schedules=len(shifts) if name != "historical" else None,
                             case_scoring_and_replay_elapsed_sec=time.perf_counter() - case_start)
        print(f"{name}: worst total {best}s, optimal timetables {len(winners)}, shifts {winner}", flush=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    write_csv(RESULTS / "enumeration_optima.csv", ["experiment", *columns], tied_rows)
    write_csv(RESULTS / "enumeration_training_scores.csv", list(score_rows[0]), score_rows)
    report = dict(engine="Python + NumPy exhaustive enumeration", numpy_version=np.__version__,
                  raw_timetable_count=raw_count, feasible_count=len(shifts), eligible_departures=len(departing),
                  tie_break="fewest nonzero shifts, then smallest absolute sum, then signed lexicographic chronological vector",
                  time_note="Each case time excludes shared input, feasibility and route-score preparation.",
                  shared_prep_seconds=shared_seconds, elapsed_seconds=time.perf_counter() - start,
                  experiments=results)
    (RESULTS / "enumeration.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
