"""Prepare and verify the frozen Scope B training and held-out inputs (standard library)."""
import argparse
import csv
import hashlib
import json
import shutil
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from nominal_identity import verify_nominal_identities
from training_statistics import write_heldout_daily_statistics, write_statistics


HERE = Path(__file__).resolve().parent
DATA = HERE.parent
TRAIN = tuple(f"2026-10-{d:02}" for d in (2, 5, 6, 8, 9, 13, 14, 15, 19, 23))
TEST = tuple(f"2026-10-{d:02}" for d in (26, 28, 29, 30))
EXCLUDED = tuple(f"2026-10-{d:02}" for d in (1, 7, 16, 20, 21, 22, 27))
ROUTE_COUNTS = {"22": 18, "23": 23}
FIELDS = ("service_date", "opportunity_index", "nominal_opportunity_id", "nominal_trip_id",
          "route_id", "trip_id", "gtfs_feed", "stop_id", "stop_sequence", "scheduled_time",
          "scheduled_sec", "estimated_time", "estimated_sec", "delay_sec", "combined_source")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def clock(seconds):
    return f"{seconds // 3600:02}:{seconds % 3600 // 60:02}:{seconds % 60:02}"


def checked_observation(raw, identity):
    """Check Dataset C source choice, signed seconds, and display clocks before export."""
    day = raw["service_date"]
    label = f"{day} trip {raw['trip_id']}"
    scheduled = int(raw["scheduled_sec"])
    require(identity["dated_trip_id"] == raw["trip_id"], f"Trip identity differs: {label}")
    require(raw["scheduled_time"] == clock(scheduled), f"Scheduled clock differs: {label}")
    source = raw["combined_source"]
    if raw["monthly_arrival_sec"]:
        require(source == "monthly", f"Monthly observation displaced: {label}")
        chosen = raw["monthly_arrival_sec"]
    elif raw["lamp_arrival_sec"]:
        require(source == "lamp_proxy_only" and raw["lamp_method"] == "proxy_only"
                and raw["lamp_selected_row"], f"Unqualified supplement: {label}")
        chosen = raw["lamp_arrival_sec"]
    else:
        require(source == "missing", f"Missing-source flag differs: {label}")
        chosen = ""
    require(chosen == raw["combined_arrival_sec"], f"Dataset C arrival differs: {label}")
    if chosen:
        arrival = int(chosen)
        delay = arrival - scheduled
        require(raw["combined_delay_sec"] == str(delay) and raw["combined_arrival_time"] == clock(arrival),
                f"Arrival clock or signed delay differs: {label}")
    else:
        arrival = delay = None
        require(not raw["combined_delay_sec"] and not raw["combined_arrival_time"],
                f"Missing time has a populated result: {label}")
    return dict(service_date=day, opportunity_index=identity["opportunity_index"],
                nominal_opportunity_id=identity["nominal_opportunity_id"],
                nominal_trip_id=identity["nominal_trip_id"], route_id=raw["route_id"],
                trip_id=raw["trip_id"], gtfs_feed=identity["gtfs_feed"], stop_id=raw["stop_id"],
                stop_sequence=raw["stop_sequence"], scheduled_time=raw["scheduled_time"],
                scheduled_sec=scheduled, estimated_time=raw["combined_arrival_time"],
                estimated_sec=arrival, delay_sec=delay, combined_source=source)


def partition(raw_rows, identities):
    by_day = defaultdict(list)
    for raw in raw_rows:
        key = raw["service_date"], raw["route_id"], int(raw["scheduled_sec"])
        by_day[key[0]].append(checked_observation(raw, identities[key]))
    require(set(by_day) == set(TRAIN + TEST + EXCLUDED), "Unexpected study dates")
    complete = set()
    for day, rows in by_day.items():
        rows.sort(key=lambda row: row["opportunity_index"])
        require([r["opportunity_index"] for r in rows] == list(range(1, 42)),
                f"Missing or duplicate nominal opportunity: {day}")
        require(Counter(r["route_id"] for r in rows) == ROUTE_COUNTS, f"Schedule counts: {day}")
        usable = Counter(r["route_id"] for r in rows if r["delay_sec"] is not None)
        if usable == ROUTE_COUNTS:
            complete.add(day)
    require(complete == set(TRAIN + TEST), "Complete dates differ from the specified split")
    return tuple([row for day in dates for row in by_day[day]] for dates in (TRAIN, TEST, EXCLUDED))


def scenario_column(row):
    return f"R{row['route_id']}_{row['scheduled_time'].replace(':', '')}"


def write_scenarios(path, rows, dates, with_nominal):
    by_day = defaultdict(list)
    for row in rows:
        by_day[row["service_date"]].append(row)
    reference = by_day[dates[0]]
    columns = [scenario_column(r) for r in reference]
    ids = [r["nominal_opportunity_id"] for r in reference]
    require(len(set(columns)) == len(set(ids)) == 41, "Scenario columns must be unique")
    patterns = []
    if with_nominal:
        patterns.append(dict(scenario_id="nominal", service_date="", **dict.fromkeys(columns, 0)))
    for day in dates:
        records = by_day[day]
        require([scenario_column(r) for r in records] == columns
                and [r["nominal_opportunity_id"] for r in records] == ids,
                f"Vector alignment differs: {day}")
        patterns.append(dict(scenario_id=f"day_{day}", service_date=day,
                             **dict(zip(columns, (r["delay_sec"] for r in records)))))
    write_csv(path, ["scenario_id", "service_date", *columns], patterns)
    # Read persisted matrix cells back using the route and clock printed in each header.
    saved = read_csv(path)
    require(len(saved) == len(dates) + int(with_nominal), f"Scenario row count: {path.name}")
    for pattern in saved:
        day = pattern["service_date"]
        for r in by_day[day] if day else reference:
            expected = r["delay_sec"] if day else 0
            require(int(pattern[scenario_column(r)]) == expected, f"Scenario cell differs: {day}")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build(stage):
    source = DATA / "Scope_B_Combined_Arrivals.csv"
    raw = read_csv(source)
    identities = verify_nominal_identities(DATA, raw)
    train, test, excluded = partition(raw, identities)
    for name, records in (("training_arrivals.csv", train), ("heldout_arrivals.csv", test)):
        path = stage / name
        write_csv(path, FIELDS, records)
        require(read_csv(path) == [{k: str(r[k]) for k in FIELDS} for r in records],
                f"Saved observations differ: {name}")
    write_statistics(stage, train, excluded)
    write_heldout_daily_statistics(stage, test)
    write_scenarios(stage / "historical_training_scenarios.csv", train, TRAIN, True)
    write_scenarios(stage / "historical_heldout_scenarios.csv", test, TEST, False)
    checksums = {p.name: digest(p) for p in sorted(stage.glob("*.csv"))}
    manifest = dict(dataset_c_sha256=digest(source), training_dates=TRAIN, heldout_dates=TEST,
                    excluded_dates=EXCLUDED, training_observations=len(train),
                    heldout_observations=len(test), excluded_scheduled=len(excluded),
                    csv_sha256=checksums)
    (stage / "freeze_manifest.json").write_bytes((json.dumps(manifest, indent=2) + "\n").encode())
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=HERE)
    parser.add_argument("--verify", action="store_true", help="Compare all rebuilt files to an existing freeze")
    args = parser.parse_args()
    dest = args.output_dir.resolve()
    if args.verify and not dest.is_dir():
        parser.error(f"Missing output folder: {dest}")
    dest.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as temp:
        stage = Path(temp)
        manifest = build(stage)
        files = sorted(stage.iterdir(), key=lambda p: (p.suffix == ".json", p.name))
        for path in files:
            target = dest / path.name
            if target.exists():
                require(digest(target) == digest(path), f"Frozen file differs: {target}. Use a new output directory.")
            elif args.verify:
                raise FileNotFoundError(target)
        if not args.verify:
            for path in files:
                target = dest / path.name
                if not target.exists():
                    with path.open("rb") as src, target.open("xb") as dst:
                        shutil.copyfileobj(src, dst)
    print(f"Verified {manifest['training_observations']} training and {manifest['heldout_observations']} held-out "
          f"observations, 41 aligned vector columns and {len(manifest['csv_sha256'])} CSV files.")


if __name__ == "__main__":
    main()
