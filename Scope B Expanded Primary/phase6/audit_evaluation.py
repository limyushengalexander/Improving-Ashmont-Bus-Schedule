"""Independently reconstruct the six main reporting rows from frozen clocks and arrivals."""
import csv
import hashlib
import itertools
import json
import math
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent.parent
INPUT = HERE.parent / "inputs"
SCOPE_A = PROJECT / "MBTA_All_In_One_Validated_ScopeA_2026-11-22/model/inputs"
TABLES = HERE / "tables"
TEST5 = tuple(f"2026-10-{day}" for day in (26, 27, 28, 29, 30))
TEST4 = tuple(date for date in TEST5 if date != "2026-10-27")
TRAIN10 = tuple(f"2026-10-{day:02d}" for day in (2, 5, 6, 8, 9, 13, 14, 15, 19, 23))


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify_hash(path, expected):
    check(hashlib.sha256(path.read_bytes()).hexdigest() == expected, f"Checksum differs for {path.name}")


def freeze(directory):
    manifest = json.loads((directory / "freeze_manifest.json").read_text(encoding="utf-8-sig"))
    path = directory / "frozen_timetables.csv"
    verify_hash(path, manifest["frozen_csv_sha256"][path.name])
    fields = [f"shift_{time}_min" for time in ("1620", "1650", "1720", "1750", "1820", "1852")]
    return {row["experiment"]: tuple(int(row[field]) for field in fields) for row in rows(path)}


def panels(name, slots, checksum):
    path = INPUT / f"{name}_arrivals.csv"
    verify_hash(path, checksum[path.name])
    panel = defaultdict(dict)
    imputed = []
    for row in rows(path):
        date, key = row["service_date"], row["nominal_opportunity_id"]
        check(key not in panel[date], f"Repeated {date} {key}")
        check(row["scheduled_sec"] == slots[key]["arrival_sec"] and row["route_id"] == slots[key]["route_id"],
              f"Nominal slot changed on {date}")
        estimated = int(row["estimated_sec"])
        check(estimated - int(row["scheduled_sec"]) == int(row["delay_sec"]), f"Delay changed on {date}")
        panel[date][key] = estimated
        if row["imputed"] == "1":
            imputed.append((date, row["route_id"], row["scheduled_time"], row["estimated_time"],
                            int(row["delay_sec"]), row["confidence_flag"]))
    for date, clocks in panel.items():
        check(clocks.keys() == slots.keys() and Counter(slots[k]["route_id"] for k in clocks) == {"22": 18, "23": 23},
              f"Route/opportunity totals on {date}")
    return dict(panel), imputed


def main():
    approved = freeze(HERE.parent / "phase5/results/freeze")
    original = freeze(PROJECT / "Scope B Phase 5/results/freeze")
    saved = json.loads((HERE / "evaluation_manifest.json").read_text(encoding="utf-8"))
    for name in ("main_comparison.csv", "heldout_by_day.csv", "heldout_connections.csv", "set_scores.csv"):
        verify_hash(TABLES / name, saved["output_sha256"][name])
    tables = rows(TABLES / "main_comparison.csv")
    check(original["nominal"] == approved["nominal"], "Scope A shift differs")
    vectors = {"published": (0,) * 6, "scope_a": approved["nominal"],
               "original_P95": original["P95"], "original_historical": original["historical"],
               "expanded_P95": approved["P95"], "expanded_historical": approved["historical"]}
    check({r["timetable"] for r in tables} == vectors.keys() and len(tables) == len(vectors), "Main timetable list")
    schedule = sorted(rows(SCOPE_A / "outgoing.csv"), key=lambda r: int(r["departure_sec"]))
    check(len(schedule) == 37 and sum(r["is_adjustable"] == "1" for r in schedule) == 6, "Departure domain")
    slots = {r["opportunity_id"]: r for r in rows(SCOPE_A / "incoming.csv")}
    calib = json.loads((INPUT / "freeze_manifest.json").read_text(encoding="utf-8-sig"))["csv_sha256"]
    test, imputed = panels("heldout", slots, calib)
    train, _ = panels("training", slots, calib)
    check(set(test) == set(TEST5) and len(train) == 16 and set(TRAIN10).issubset(train), "Calendar mismatch")
    check(imputed == [("2026-10-27", "23", "18:19:00", "18:49:38", 1838, "origin_only_completion_unconfirmed")],
          "Held-out imputation differs")
    nominal = {k: int(r["arrival_sec"]) for k, r in slots.items()}
    diagnostics = {}
    for record in tables:
        name = record["timetable"]
        vector = vectors[name]
        changes = iter(vector)
        departure = tuple((int(r["departure_sec"]) + (60 * next(changes) if r["is_adjustable"] == "1" else 0),
                           r["trip_id"]) for r in schedule)

        @lru_cache(maxsize=None)
        def catch(arrival):
            ready = arrival + 180
            when, trip_id = min((when, trip_id) for when, trip_id in departure if when >= ready)
            return when - ready, trip_id

        def day_waits(day):
            return {key: catch(time)[0] for key, time in day.items()}

        def daily_mean(waits):
            return sum(waits.values()) / (41 * 60)

        expected = {"nominal_mean_wait_min": daily_mean(day_waits(nominal)),
                    "changed_departures": sum(k != 0 for k in vector), "total_movement_min": sum(map(abs, vector))}
        p95_totals = [sum(catch(t + 60 * (a if slots[k]["route_id"] == "22" else b))[0]
                           for k, t in nominal.items()) for a, b in itertools.product(range(19), range(19))]
        expected["common_expanded_P95_worst_mean_min"] = max(p95_totals) / (41 * 60)
        train_means = {d: daily_mean(day_waits(day)) for d, day in train.items()}
        expected["original_10_train_worst_daily_mean_min"] = max(train_means[d] for d in TRAIN10)
        expected["expanded_16_train_worst_daily_mean_min"] = max(train_means.values())
        test_waits = {d: day_waits(day) for d, day in test.items()}
        summary = {}
        for prefix, dates in (("test4", TEST4), ("test5", TEST5)):
            means = {d: daily_mean(test_waits[d]) for d in dates}
            waits = [w for d in dates for w in test_waits[d].values()]
            expected.update({prefix + "_mean_min": sum(waits) / (len(waits) * 60),
                             prefix + "_worst_daily_mean_min": max(means.values()),
                             prefix + "_max_individual_min": max(waits) / 60})
            summary[prefix] = {"count": len(waits), "worst_days": [d for d in means if means[d] == max(means.values())],
                               "mean_min": expected[prefix + "_mean_min"], "worst_daily_min": max(means.values()),
                               "max_individual_sec": max(waits)}
        diagnostics[name] = {"expected": expected, "heldout": summary, "test_waits": test_waits,
                             "nominal_catch": {k: catch(t)[1] for k, t in nominal.items()},
                             "test_catches": {d: {k: catch(t)[1] for k, t in day.items()} for d, day in test.items()}}

    scope_a = diagnostics["scope_a"]["expected"]
    for record in tables:
        name = record["timetable"]
        expected = diagnostics[name]["expected"]
        expected.update({"nominal_price_vs_scope_a_min": expected["nominal_mean_wait_min"] - scope_a["nominal_mean_wait_min"],
                         "P95_worst_mean_reduction_vs_scope_a_min": scope_a["common_expanded_P95_worst_mean_min"]
                         - expected["common_expanded_P95_worst_mean_min"]})
        for field, number in expected.items():
            check(math.isclose(float(record[field]), number, rel_tol=0, abs_tol=1e-8),
                  f"{name}, {field}: expected {number}, saved {record[field]}")

    validate_detail(diagnostics, test, slots, {r["trip_id"]: i for i, r in enumerate(schedule)})
    report = {"heldout_dates": TEST5, "complete_test_dates": TEST4, "imputed_heldout": imputed[0],
              "verified_main_timetables": {k: v["heldout"] for k, v in diagnostics.items()},
              "common_p95_scenarios_per_timetable": 361, "checks_passed": True}
    (HERE / "independent_audit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Independent Phase 6 checks passed across the six main timetables.")


def validate_detail(diagnostics, test, slots, position):
    seen_rows, seen_days, seen_sets = set(), set(), set()
    totals = defaultdict(Counter)
    for row in rows(TABLES / "heldout_connections.csv"):
        name, date, key = (row[k] for k in ("timetable", "service_date", "nominal_opportunity_id"))
        if name not in diagnostics:
            continue
        check((name, date, key) not in seen_rows, "Duplicate held-out transfer")
        seen_rows.add((name, date, key))
        wait = diagnostics[name]["test_waits"][date][key]
        published = diagnostics["published"]["test_waits"][date][key]
        boarded = diagnostics[name]["test_catches"][date][key]
        planned = diagnostics[name]["nominal_catch"][key]
        estimated = test[date][key]
        scheduled = int(slots[key]["arrival_sec"])
        short = wait <= 600
        missed = position[boarded] > position[planned]
        predicted = {"incoming_delay_sec": estimated - scheduled, "estimated_arrival_sec": estimated,
                     "scheduled_arrival_sec": scheduled, "ready_sec": estimated + 180,
                     "boarded_departure_sec": estimated + 180 + wait, "wait_sec": wait,
                     "missed_own_nominal": missed, "short_wait_le_10_min": short,
                     "wait_change_vs_published_sec": wait - published,
                     "imputed": date == "2026-10-27" and slots[key]["route_id"] == "23" and scheduled == 65940}
        for field, value in predicted.items():
            check(int(row[field]) == value, f"Held-out {name} {date} {key} {field}")
        check(row["boarded_215_trip_id"] == boarded and row["nominal_boarding_trip_id"] == planned,
              f"Held-out trip mismatch for {name} {date} {key}")
        totals[name, date].update({"opportunities": 1, "total_wait_sec": wait, "short_wait_le_10_min": int(short),
                                   "missed_own_nominal": int(missed), "longer_vs_published": int(wait > published),
                                   "shorter_vs_published": int(wait < published),
                                   "unchanged_vs_published": int(wait == published)})
    check(len(seen_rows) == len(diagnostics) * 205, "Missing transfer-level records")
    for row in rows(TABLES / "heldout_by_day.csv"):
        name, date = row["timetable"], row["scenario"]
        if name not in diagnostics:
            continue
        check((name, date) not in seen_days, "Duplicate test-day result")
        seen_days.add((name, date))
        expected = totals[name, date]
        check(all(int(row[k]) == v for k, v in expected.items()), f"Daily totals differ for {name} {date}")
        check(math.isclose(float(row["mean_wait_min"]), expected["total_wait_sec"] / 2460, abs_tol=1e-8)
              and int(row["max_individual_wait_sec"]) == max(diagnostics[name]["test_waits"][date].values()),
              f"Daily wait statistic differs for {name} {date}")
    check(len(seen_days) == len(diagnostics) * 5, "Missing date scores")
    groups = {"complete_test_4": ("test4", TEST4), "full_test_5": ("test5", TEST5)}
    for row in rows(TABLES / "set_scores.csv"):
        name, group = row["timetable"], row["evaluation_set"]
        if name not in diagnostics or group not in groups:
            continue
        check((name, group) not in seen_sets, "Duplicate test set")
        seen_sets.add((name, group))
        prefix, dates = groups[group]
        aggregate = Counter()
        for date in dates:
            aggregate.update(totals[name, date])
        check(int(row["scenarios"]) == len(dates) and all(int(row[k]) == v for k, v in aggregate.items()),
              f"Test set totals differ for {name} {group}")
        data = diagnostics[name]["heldout"][prefix]
        check(row["worst_scenarios"].split("|") == data["worst_days"] and
              all(math.isclose(float(row[k]), v, abs_tol=1e-8) for k, v in (
                  ("worst_scenario_mean_min", data["worst_daily_min"]), ("mean_wait_min", data["mean_min"]),
                  ("max_individual_wait_min", data["max_individual_sec"] / 60))), f"Worst day/mean for {name} {group}")
    check(len(seen_sets) == 2 * len(diagnostics), "Missing held-out summary set")


if __name__ == "__main__":
    main()
