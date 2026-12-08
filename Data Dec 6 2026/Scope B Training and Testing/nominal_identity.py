"""Verify dated Dataset C trips against GTFS and the October 15 Scope A opportunities."""

import csv
import io
import sys
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scope_b_reference import FEEDS, ROUTES, STUDY_DAYS, _active_days_by_service, _gtfs_seconds, _rows


NOMINAL_DATE = "2026-10-15"
PACKAGE = "MBTA_All_In_One_Validated_ScopeA_2026-11-22"


def _feed_arrivals(archive_path):
    """Reconstruct the trips serving the true Ashmont terminal under each active service."""
    with ZipFile(archive_path) as archive:
        days = _active_days_by_service(archive)
        trips = {}
        for trip in _rows(archive, "trips.txt"):
            if (trip["service_id"] in days and trip["route_id"] in ROUTES
                    and trip["direction_id"] == "0" and trip["trip_headsign"] == "Ashmont"):
                if trip["trip_id"] in trips:
                    raise ValueError(f"Duplicate GTFS trip {trip['trip_id']} in {archive_path.name}")
                trips[trip["trip_id"]] = trip

        # Stream stop_times and retain only the stop sequences and clocks needed for matching.
        stop_patterns = defaultdict(list)
        with archive.open("stop_times.txt") as raw, io.TextIOWrapper(
                raw, encoding="utf-8-sig", newline="") as text:
            reader = csv.reader(text)
            header = next(reader)
            trip_col, seq_col, stop_col, arr_col, dep_col = (
                header.index(name) for name in
                ("trip_id", "stop_sequence", "stop_id", "arrival_time", "departure_time"))
            for row in reader:
                trip_id = row[trip_col]
                if trip_id in trips:
                    stop_patterns[trip_id].append(
                        (int(row[seq_col]), row[stop_col], row[arr_col], row[dep_col]))

        for trip_id, pattern in stop_patterns.items():
            pattern.sort()
            seq, stop, arrival, departure = pattern[-1]
            if stop != "334":
                continue
            seconds = _gtfs_seconds(arrival)
            if not 16 * 3600 <= seconds < 19 * 3600:
                continue
            if len({s[0] for s in pattern}) != len(pattern):
                raise ValueError(f"Duplicate stop sequence for {trip_id} in {archive_path.name}")
            trip = trips[trip_id]
            record = dict(trip_id=trip_id, sequence=seq, stop_id=stop, departure=departure,
                          service_id=trip["service_id"], block_id=trip["block_id"],
                          route_pattern_id=trip["route_pattern_id"], pattern=tuple(pattern),
                          feed=archive_path.name)
            for day in days[trip["service_id"]]:
                yield (day, trip["route_id"], seconds), record


def verify_nominal_identities(data_dir, dataset_c_rows):
    """Return dated identity evidence keyed by (ISO date, route string, scheduled seconds).

    data_dir contains Dataset C and its dated feed ZIPs. dataset_c_rows are its 861
    DictReader records. Values include the official Scope A ID and 1-based row index.
    """
    data_dir = Path(data_dir).resolve()
    with (data_dir.parent / PACKAGE / "model/inputs/incoming.csv").open(
            encoding="utf-8-sig", newline="") as stream:
        nominal = list(csv.DictReader(stream))
    if Counter(r["route_id"] for r in nominal) != {"22": 18, "23": 23}:
        raise ValueError("Unexpected route counts in Scope A incoming.csv")

    gtfs = {}
    for suffix in FEEDS:
        feed = data_dir / f"202610{suffix}.zip"
        if suffix == "14" and not feed.is_file():
            feed = data_dir.parent / feed.name
        for key, record in _feed_arrivals(feed):
            if key in gtfs:
                raise ValueError(f"Multiple scheduled GTFS trips for opportunity {key}")
            gtfs[key] = record

    slots = {}
    for index, row in enumerate(nominal, 1):
        slot = row["route_id"], int(row["arrival_sec"])
        if slot in slots:
            raise ValueError(f"Ambiguous Scope A route/time slot {slot}")
        reference = gtfs[NOMINAL_DATE, *slot]
        true_id = f"{NOMINAL_DATE}:{reference['trip_id']}:{reference['sequence']}"
        expected = (NOMINAL_DATE, reference["trip_id"], str(reference["sequence"]),
                    reference["stop_id"], reference["service_id"], reference["block_id"],
                    reference["departure"], "0", "Ashmont", "1", true_id)
        actual = tuple(row[col] for col in ("service_date", "trip_id", "stop_sequence",
                       "stop_id", "service_id", "block_id", "departure_time",
                       "direction_id", "trip_headsign", "is_last_stop", "opportunity_id"))
        if actual != expected:
            raise ValueError(f"Scope A disagrees with the October 15 feed for {slot}")
        slots[slot] = (index, true_id, reference)

    expected_keys = {(day.isoformat(), *slot) for day in STUDY_DAYS for slot in slots}
    if gtfs.keys() != expected_keys:
        raise ValueError("Dated GTFS opportunities differ from the 41 Scope A slots on 21 dates")
    mapped = {}
    for row in dataset_c_rows:
        slot = str(row["route_id"]), int(row["scheduled_sec"])
        key = row["service_date"], *slot
        if key in mapped or key not in gtfs:
            raise ValueError(f"Ambiguous or unknown Dataset C opportunity {key}")
        dated = gtfs[key]
        if (str(row["trip_id"]), str(row["stop_id"]), int(row["stop_sequence"])) != (
                dated["trip_id"], dated["stop_id"], dated["sequence"]):
            raise ValueError(f"Dated trip or terminal identity disagrees with Dataset C at {key}")
        index, nominal_id, reference = slots[slot]
        if (dated["route_pattern_id"], dated["pattern"]) != (
                reference["route_pattern_id"], reference["pattern"]):
            raise ValueError(f"Dated trip pattern or scheduled stop times differ from nominal at {key}")
        mapped[key] = dict(opportunity_index=index, nominal_opportunity_id=nominal_id,
                           nominal_trip_id=reference["trip_id"], gtfs_feed=dated["feed"],
                           dated_trip_id=dated["trip_id"])
    if mapped.keys() != expected_keys:
        raise ValueError("Dataset C does not contain exactly the expected dated opportunities")
    return mapped
