"""Rebuild the October 2026 Ashmont schedule and monthly operating-record reference.

Uses only the Python standard library. Run this module to print source coverage,
or import load_reference(data_dir) from the Scope B validation driver.
"""
from collections import Counter, defaultdict
from datetime import date, timedelta
import csv
import io
from pathlib import Path
from zipfile import ZipFile


ROUTES = {"22", "23"}
FEEDS = ("01", "02", "07", "09", "12", "14", "20", "23", "27")
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday")
OCTOBER = [date(2026, 10, 1) + timedelta(days=i) for i in range(31)]
STUDY_DAYS = [d for d in OCTOBER if d.weekday() < 5 and d.day != 12]
MONTHLY_ARCHIVE = "MBTA_Bus_Arrival_Departure_Times_2026.zip"


def _gtfs_seconds(clock):
    hours, minutes, seconds = map(int, clock.split(":"))
    return 3600 * hours + 60 * minutes + seconds


def _monthly_seconds(clock):
    # These date placeholders encode local service-clock readings in this CSV.
    # A literal UTC-to-Eastern conversion would shift the scheduled hours.
    if not clock:
        return None
    if len(clock) != 20 or clock[10] != "T" or not clock.endswith("Z"):
        raise ValueError(f"Unexpected monthly clock representation: {clock!r}")
    day_offset = (date.fromisoformat(clock[:10]) - date(1900, 1, 1)).days
    if day_offset not in (0, 1):
        raise ValueError(f"Unexpected monthly service-day offset: {clock!r}")
    return day_offset * 86400 + _gtfs_seconds(clock[11:19])


def _rows(archive, member):
    with archive.open(member) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as text:
        yield from csv.DictReader(text)


def _active_days_by_service(archive):
    feed, = _rows(archive, "feed_info.txt")
    calendars = list(_rows(archive, "calendar.txt"))
    overrides = list(_rows(archive, "calendar_dates.txt"))
    dates_by_service = defaultdict(list)
    for day in STUDY_DAYS:
        stamp = day.strftime("%Y%m%d")
        if not feed["feed_start_date"] <= stamp <= feed["feed_end_date"]:
            continue
        active = {row["service_id"] for row in calendars
                  if row["start_date"] <= stamp <= row["end_date"]
                  and row[WEEKDAYS[day.weekday()]] == "1"}
        for rule in overrides:
            if rule["date"] == stamp:
                if rule["exception_type"] == "1":
                    active.add(rule["service_id"])
                elif rule["exception_type"] == "2":
                    active.discard(rule["service_id"])
                else:
                    raise ValueError(f"Unexpected GTFS calendar exception: {rule}")
        for service in active:
            dates_by_service[service].append(day.isoformat())
    return dates_by_service


def _scheduled_arrivals(archive_path):
    with ZipFile(archive_path) as archive:
        days_by_service = _active_days_by_service(archive)
        trips = {row["trip_id"]: row for row in _rows(archive, "trips.txt")
                 if row["route_id"] in ROUTES and row["service_id"] in days_by_service}

        # A trip can visit many stops. Find its true final stop before testing stop 334.
        endpoints = {}
        with archive.open("stop_times.txt") as raw, io.TextIOWrapper(
                raw, encoding="utf-8-sig", newline="") as text:
            reader = csv.reader(text)
            fields = next(reader)
            trip_index = fields.index("trip_id")
            sequence_index = fields.index("stop_sequence")
            for cells in reader:
                trip_id = cells[trip_index]
                if trip_id not in trips:
                    continue
                sequence = int(cells[sequence_index])
                if trip_id not in endpoints or sequence > endpoints[trip_id][0]:
                    endpoints[trip_id] = (sequence, cells)

        for trip_id, (sequence, cells) in endpoints.items():
            stop = dict(zip(fields, cells))
            if stop["stop_id"] != "334":
                continue
            arrival = _gtfs_seconds(stop["arrival_time"])
            if not 16 * 3600 <= arrival < 19 * 3600:
                continue
            trip = trips[trip_id]
            if trip["direction_id"] != "0" or trip["trip_headsign"] != "Ashmont":
                raise ValueError(f"Unexpected terminal identity for trip {trip_id}")
            for service_date in days_by_service[trip["service_id"]]:
                yield dict(service_date=service_date, route_id=trip["route_id"], trip_id=trip_id,
                           stop_sequence=sequence, gtfs_arrival_sec=arrival,
                           gtfs_departure_sec=_gtfs_seconds(stop["departure_time"]),
                           direction_id=trip["direction_id"], stop_id=stop["stop_id"],
                           trip_headsign=trip["trip_headsign"], feed=archive_path.name)


def load_reference(data_dir):
    """Return one dict per scheduled opportunity, including monthly_actual_sec (int or None).

    service_date is ISO YYYY-MM-DD. route_id and trip_id are text, and stop_sequence,
    gtfs_arrival_sec and gtfs_departure_sec are integers. The comparison source also
    retains the original monthly clock strings and its own half_trip_id.
    """
    data_dir = Path(data_dir).resolve()
    expected = {}
    for suffix in FEEDS:
        name = f"202610{suffix}.zip"
        path = data_dir / name
        if suffix == "14" and not path.exists():
            path = data_dir.parent / name
        for row in _scheduled_arrivals(path):
            key = row["service_date"], row["route_id"], row["gtfs_arrival_sec"]
            if key in expected:
                raise ValueError(f"Duplicate schedule key in dated GTFS sources: {key}")
            expected[key] = row

    counts = Counter((r["service_date"], r["route_id"]) for r in expected.values())
    for day in STUDY_DAYS:
        if [counts[day.isoformat(), r] for r in ("22", "23")] != [18, 23]:
            raise ValueError(f"Unexpected Route 22/23 schedule counts on {day}")

    with ZipFile(data_dir / MONTHLY_ARCHIVE) as archive:
        member, = [name for name in archive.namelist() if name.endswith("2026-10.csv")]
        for record in _rows(archive, member):
            if (record["route_id"] not in ROUTES or record["stop_id"] != "334"
                    or record["direction_id"] != "Outbound" or record["point_type"] != "Endpoint"):
                continue
            key = record["service_date"], record["route_id"], _monthly_seconds(record["scheduled"])
            row = expected.get(key)
            if row is None:
                continue
            if "monthly_actual_sec" in row or record["time_point_id"] != "ashmt":
                raise ValueError(f"Ambiguous monthly endpoint record: {key}")
            row.update(monthly_actual_sec=_monthly_seconds(record["actual"]),
                       monthly_actual_raw=record["actual"], monthly_scheduled_raw=record["scheduled"],
                       monthly_half_trip_id=record["half_trip_id"], monthly_direction=record["direction_id"],
                       monthly_point_type=record["point_type"])

    missing_keys = [key for key, row in expected.items() if "monthly_actual_sec" not in row]
    if missing_keys:
        raise ValueError(f"Scheduled arrivals without a matching monthly endpoint row: {missing_keys}")
    return sorted(expected.values(), key=lambda r: (r["service_date"], r["gtfs_arrival_sec"], r["route_id"]))


if __name__ == "__main__":
    reference = load_reference(Path(__file__).resolve().parent)
    for route in sorted(ROUTES):
        rows = [r for r in reference if r["route_id"] == route]
        observed = sum(r["monthly_actual_sec"] is not None for r in rows)
        print(f"Route {route}: {observed} monthly estimates for {len(rows)} scheduled arrivals")

