"""Independent earliest-connection replay and feasible one-pass heuristic, Phase 5 only."""

import argparse
from bisect import bisect_left
import csv
import hashlib
import json
from pathlib import Path
from time import perf_counter


HERE = Path(__file__).resolve().parent
INPUT = HERE.parent.parent / "MBTA_All_In_One_Validated_ScopeA_2026-11-22/model/inputs"
TRAIN = HERE.parent / "inputs"
CASES = ("nominal", "P75", "P90", "P95", "two_sided_P05_P95", "historical")
COUNTS = (1, 120, 256, 361, 644, 17)
ZERO = (0,) * 6


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, records):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, list(records[0]))
        writer.writeheader()
        writer.writerows(records)


class Schedule:
    def __init__(self):
        self.incoming = read_csv(INPUT / "incoming.csv")
        self.outgoing = sorted(read_csv(INPUT / "outgoing.csv"), key=lambda row: int(row["departure_sec"]))
        self.movable = [row for row in self.outgoing if row["is_adjustable"] == "1"]
        self.links = read_csv(INPUT / "vehicle_links.csv")
        self.headways = read_csv(INPUT / "headway_limits.csv")
        bounds = {r["departure"]: r for r in read_csv(INPUT / "shift_bounds_checked.csv")}
        self.domains = []
        for r in self.movable:
            bound = bounds[r["departure_time"][:5]]
            self.domains.append(range(int(bound["earliest_shift_min"]), int(bound["latest_shift_min"]) + 1))
        params = {r["parameter"]: int(r["value"]) for r in read_csv(INPUT / "model_parameters.csv")}
        self.allowance = params["transfer_allowance_seconds"]
        if (len(self.incoming), len(self.outgoing), len(self.domains), len(self.links),
                len(self.headways), self.allowance) != (41, 37, 6, 12, 7, 180):
            raise ValueError("Unexpected schedule dimensions or transfer allowance")

    def shifts_seconds(self, shifts):
        if len(shifts) != 6:
            raise ValueError("Six chronological shifts in whole minutes are required")
        return {r["trip_id"]: 60 * s for r, s in zip(self.movable, shifts)}

    def constraints(self, shifts):
        secs = self.shifts_seconds(shifts)
        for row, domain in zip(self.movable, self.domains):
            yield "shift", row["trip_id"], secs[row["trip_id"]], 60 * domain.start, 60 * (domain.stop - 1)
        for r in self.links:
            p, q = r["predecessor_trip_id"], r["successor_trip_id"]
            actual = int(r["successor_start_sec"]) + secs.get(q, 0) - int(r["predecessor_end_sec"]) - secs.get(p, 0)
            yield "vehicle", p + "/" + q, actual, int(r["minimum_gap_sec"]), None
        nominal = {r["trip_id"]: int(r["departure_sec"]) for r in self.outgoing}
        for r in self.headways:
            e, l = r["earlier_trip_id"], r["later_trip_id"]
            actual = nominal[l] + secs.get(l, 0) - nominal[e] - secs.get(e, 0)
            yield "headway", e + "/" + l, actual, int(r["minimum_headway_sec"]), int(r["maximum_headway_sec"])

    def feasible(self, shifts):
        return all(v >= lo and (hi is None or v <= hi) for _, _, v, lo, hi in self.constraints(shifts))

    def departures(self, shifts):
        secs = self.shifts_seconds(shifts)
        ordered = sorted((int(r["departure_sec"]) + secs.get(r["trip_id"], 0), r["trip_id"])
                         for r in self.outgoing)
        return tuple(zip(*ordered))


def scenarios(schedule):
    manifest = json.loads((TRAIN / "freeze_manifest.json").read_bytes())
    for name in ("approach_a_candidate_boxes.csv", "historical_training_scenarios.csv"):
        if hashlib.sha256((TRAIN / name).read_bytes()).hexdigest() != manifest["csv_sha256"][name]:
            raise ValueError(f"Frozen training input changed: {name}")
    routes = [r["route_id"] for r in schedule.incoming]
    arrivals = [int(r["arrival_sec"]) for r in schedule.incoming]
    headers = [f"R{r['route_id']}_{r['arrival_time'].replace(':', '')}" for r in schedule.incoming]
    result = {}
    for r in read_csv(TRAIN / "approach_a_candidate_boxes.csv"):
        patterns = []
        for d22 in range(int(r["route_22_lower_min"]), int(r["route_22_upper_min"]) + 1):
            for d23 in range(int(r["route_23_lower_min"]), int(r["route_23_upper_min"]) + 1):
                delay = [60 * (d22 if route == "22" else d23) for route in routes]
                patterns.append((f"r22_{d22:+d}_r23_{d23:+d}", delay))
        result[r["candidate_set"]] = patterns
    historical = read_csv(TRAIN / "historical_training_scenarios.csv")
    if list(historical[0])[2:] != headers:
        raise ValueError("Training delay headers disagree with the nominal opportunity order")
    result["historical"] = [(r["scenario_id"], [int(r[h]) for h in headers]) for r in historical]
    if tuple(len(result[k]) for k in CASES) != COUNTS:
        raise ValueError("Unexpected adopted scenario count")
    return {k: [(name, tuple(a + schedule.allowance + d for a, d in zip(arrivals, delay)))
                for name, delay in patterns] for k, patterns in result.items()}


def worst_total(ready_patterns, departures):
    worst = 0
    for _, readiness in ready_patterns:
        if max(readiness) > departures[-1]:
            raise ValueError("No onward departure for at least one opportunity")
        total = sum(departures[bisect_left(departures, ready)] - ready for ready in readiness)
        worst = max(worst, total)
    return worst


def heuristic(schedule, case, ready_patterns):
    """Scope A's single chronological pass, now scored on the worst training scenario."""
    if not schedule.feasible(ZERO):
        raise ValueError("The published timetable is infeasible")
    shifts = ZERO
    scores = {}
    trace = []

    def score(vector):
        if vector not in scores:
            departures, _ = schedule.departures(vector)
            scores[vector] = worst_total(ready_patterns, departures)
        return scores[vector]

    for j, domain in enumerate(schedule.domains):
        before = score(shifts)
        old = shifts[j]
        candidates = []
        for s in domain:
            candidate = shifts[:j] + (s,) + shifts[j + 1:]
            if schedule.feasible(candidate):
                candidates.append((score(candidate), abs(s), s, candidate))
        best, _, _, best_vector = min(candidates)
        if best < before:
            shifts = best_vector
        trace.append(dict(case=case, departure=schedule.movable[j]["departure_time"],
                          old_shift_min=old, new_shift_min=shifts[j],
                          before_total_sec=before, after_total_sec=score(shifts),
                          distinct_timetables_evaluated=len(scores)))
    return shifts, score(shifts), trace


def detailed_replay(schedule, case, patterns, shifts, record_connection, scenario_rows, constraint_rows):
    actual, outgoing_ids = schedule.departures(shifts)
    worst = -1
    worst_ids = []
    max_wait = equals = later = 0
    for kind, key, val, lo, hi in schedule.constraints(shifts):
        passes = val >= lo and (hi is None or val <= hi)
        if not passes:
            raise ValueError(f"Infeasible {case} {kind} {key}")
        constraint_rows.append(dict(case=case, constraint=kind, key=key, value_sec=val,
                                    min_sec=lo, max_sec=hi, passes=passes))
    for name, readiness in patterns:
        total = 0
        max_scenario = eq_scenario = later_scenario = 0
        for incoming, ready in zip(schedule.incoming, readiness):
            # Deliberately scan from earliest to latest, independent of optimization/heuristic code.
            position = next((i for i, dep in enumerate(actual) if dep >= ready), None)
            if position is None:
                raise ValueError(f"Stranded {case} {name} {incoming['opportunity_id']}")
            when = actual[position]
            wait = when - ready
            total += wait
            eq_scenario += wait == 0
            later_scenario += when > 19 * 3600 + 20 * 60
            max_scenario = max(max_scenario, wait)
            nominal_arrival = int(incoming["arrival_sec"])
            record_connection((case, name, incoming["opportunity_id"], incoming["route_id"],
                               nominal_arrival, ready - nominal_arrival - schedule.allowance, ready,
                               outgoing_ids[position], when, wait))
        if total > worst:
            worst, worst_ids = total, [name]
        elif total == worst:
            worst_ids.append(name)
        max_wait = max(max_wait, max_scenario)
        equals += eq_scenario
        later += later_scenario
        scenario_rows.append(dict(case=case, scenario=name, total_wait_sec=total,
                                  mean_wait_min=total / 41 / 60, max_individual_wait_sec=max_scenario,
                                  zero_wait_count=eq_scenario, after_1920_count=later_scenario))
    return dict(shifts_min=list(shifts), scenario_count=len(patterns), worst_total_wait_sec=worst,
                worst_mean_wait_min=worst / 41 / 60, worst_scenarios=worst_ids,
                max_individual_wait_sec=max_wait, equality_connections=equals, after_1920_count=later,
                feasible=True, stranded=0, eligible_departures=37, replayed_waits=len(patterns) * 41)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--set", choices=CASES)
    parser.add_argument("--shifts", help="Use comma-separated whole-minute shifts with --set")
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--heuristic-only", action="store_true")
    args = parser.parse_args()
    if args.shifts is not None and (args.set is None or args.heuristic_only or args.output_dir is None):
        parser.error("Manual replay requires --set, --shifts and --output-dir")
    if args.set and not args.output_dir:
        parser.error("A single-set run requires --output-dir")
    started = perf_counter()
    schedule = Schedule()
    patterns = scenarios(schedule)
    out = args.output_dir or HERE / "results" / ("heuristic" if args.heuristic_only else "replay")
    out.mkdir(parents=True, exist_ok=True)
    cases = (args.set,) if args.set else CASES
    enumeration = {}
    if not args.heuristic_only and args.shifts is None:
        enumeration = json.loads((HERE / "results/enumeration.json").read_text(encoding="utf-8-sig"))["experiments"]
        reference_scores = {(r["experiment"], r["scenario"]):
                            (int(r["total_wait_sec"]), int(r["max_individual_wait_sec"]), int(r["zero_wait_opportunities"]))
                            for r in read_csv(HERE / "results/enumeration_training_scores.csv")}
    trace_rows, scenario_rows, constraint_rows = [], [], []
    summaries = {}
    connection_stream = None
    try:
        if not args.heuristic_only:
            connection_stream = (out / "selected_connections.csv").open("w", encoding="utf-8-sig", newline="")
            writer = csv.writer(connection_stream)
            writer.writerow(("case", "scenario", "opportunity_id", "route_id", "scheduled_arrival_sec",
                             "delay_sec", "ready_sec", "caught_trip_id", "departure_sec", "wait_sec"))
        for case in cases:
            case_start = perf_counter()
            shifts, score, trace = heuristic(schedule, case, patterns[case])
            trace_rows.extend(trace)
            summary = dict(heuristic_shifts_min=list(shifts), heuristic_worst_total_sec=score,
                           heuristic_worst_mean_min=score / 41 / 60)
            if not args.heuristic_only:
                selected = tuple(int(x) for x in args.shifts.split(",")) if args.shifts is not None else tuple(enumeration[case]["shift_minutes"])
                first_row = len(scenario_rows)
                summary.update(detailed_replay(schedule, case, patterns[case], selected, writer.writerow,
                                               scenario_rows, constraint_rows))
                if args.shifts is None:
                    recorded = enumeration[case]
                    for row in scenario_rows[first_row:]:
                        expected = reference_scores[case, row["scenario"]]
                        actual = row["total_wait_sec"], row["max_individual_wait_sec"], row["zero_wait_count"]
                        if actual != expected:
                            raise ValueError(f"Individual scenario replay disagrees in {case} {row['scenario']}")
                    if summary["worst_scenarios"] != recorded["worst_scenarios"]:
                        raise ValueError(f"Worst-case scenario identities differ in {case}")
                    summary["every_scenario_reconciled"] = True
                    if summary["worst_total_wait_sec"] != recorded["worst_total_wait_sec"]:
                        raise ValueError(f"Enumeration/replay objective mismatch in {case}")
                    if score < summary["worst_total_wait_sec"]:
                        raise ValueError(f"Heuristic improves the supposed optimum in {case}")
                    summary["optimal_timetable_count"] = recorded["optimal_timetable_count"]
                    summary["heuristic_excess_total_sec"] = score - summary["worst_total_wait_sec"]
                    summary["heuristic_excess_mean_min"] = summary["heuristic_excess_total_sec"] / 41 / 60
            summary["elapsed_sec"] = perf_counter() - case_start
            summaries[case] = summary
    finally:
        if connection_stream is not None:
            connection_stream.close()
    write_csv(out / "heuristic_trace.csv", trace_rows)
    if scenario_rows:
        write_csv(out / "selected_scenarios.csv", scenario_rows)
        write_csv(out / "selected_constraints.csv", constraint_rows)
    (out / "summary.json").write_text(json.dumps(dict(experiments=summaries, elapsed_sec=perf_counter()-started),
                                                 indent=2) + "\n", encoding="utf-8")
    for case, record in summaries.items():
        print(case, "heuristic", record["heuristic_shifts_min"], record["heuristic_worst_total_sec"],
              "selected", record.get("shifts_min"), record.get("worst_total_wait_sec"))


if __name__ == "__main__":
    main()
