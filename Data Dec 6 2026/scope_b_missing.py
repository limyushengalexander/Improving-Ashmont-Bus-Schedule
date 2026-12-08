"""Trace earlier stops for trips with a missing LAMP terminal timestamp.

The diagnostics describe source evidence at recorded stops. They never generate
an arrival estimate for the terminal. Monthly actual times are time-point events.
"""
from collections import defaultdict
from datetime import date
from pathlib import Path
from zipfile import ZipFile

import pyarrow.dataset as ds

from scope_b_reference import MONTHLY_ARCHIVE, _monthly_seconds, _rows


def _clock(seconds):
    hours, rest = divmod(int(seconds), 3600)
    minutes, seconds = divmod(rest, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def _trip_key(row):
    return row["service_date"], row["route_id"], row["trip_id"]


def _describe_prior(prefix, rows):
    """rows is (sequence, stop_id, arrival_sec, departure_sec) per source event."""
    with_time = [r for r in rows if r[2] is not None or r[3] is not None]
    last = max((r[0] for r in with_time), default=None)
    last_events = sorted({(stop, _clock(t)) for seq, stop, arrival, departure in with_time
                          if seq == last for t in (arrival, departure) if t is not None})
    return {f"{prefix}_prior_rows": len(rows),
            f"{prefix}_prior_unique_stops": len({r[1] for r in rows}),
            f"{prefix}_prior_stops_with_time": len({r[1] for r in with_time}),
            f"{prefix}_last_timed_prior_seq": last,
            f"{prefix}_last_timed_prior_stop_clocks": " | ".join(f"{s} @ {t}" for s,t in last_events)}


def trace_missing(data_dir, selected):
    """Return previous-stop evidence for each requested (ISO date, route, trip ID) key.

    Inputs are reference records with service_date, route_id, trip_id, stop_sequence
    and monthly_half_trip_id. LAMP sequences are GTFS stop sequence when available
    and otherwise the operational stop_sequence. Monthly sequences are time-point
    orders within the actual monthly trip. Counts use unique physical stop IDs.
    """
    data_dir = Path(data_dir)
    targets = {_trip_key(r): r for r in selected}
    if len(targets) != len(selected):
        raise ValueError("Pass one reference row per scheduled terminal opportunity.")
    if not targets:
        return {}

    dates = {date.fromisoformat(key[0]) for key in targets}
    routes = {key[1] for key in targets}
    trips = {key[2] for key in targets}
    columns = ["service_date", "route_id", "trip_id", "trip_id_gtfs", "direction_id",
               "stop_id", "gtfs_stop_sequence", "stop_sequence", "stop_arrival_seconds",
               "stop_departure_seconds"]
    source = ds.dataset(data_dir / "LAMP_ALL_Bus_Events.parquet", format="parquet")
    selection = (ds.field("service_date").isin(sorted(dates))
                 & ds.field("route_id").isin(sorted(routes))
                 & (ds.field("direction_id") == 0)
                 & (ds.field("trip_id").isin(sorted(trips))
                    | ds.field("trip_id_gtfs").isin(sorted(trips))))
    scanner = source.scanner(columns=columns, filter=selection, batch_size=32768,
                             use_threads=False, batch_readahead=1, fragment_readahead=1)
    lamp_rows = defaultdict(list)
    for batch in scanner.to_batches():
        for row in batch.to_pylist():
            pair = row["service_date"].isoformat(), row["route_id"]
            ids = {row["trip_id"], row["trip_id_gtfs"]} - {None}
            keys = [(*pair, ident) for ident in ids if (*pair, ident) in targets]
            if len(keys) > 1:
                raise ValueError(f"Inconsistent trip identifiers: {keys}")
            if keys:
                key, = keys
                seq = row["gtfs_stop_sequence"]
                if seq is None:
                    seq = row["stop_sequence"]
                if seq is not None and seq < int(targets[key]["stop_sequence"]):
                    lamp_rows[key].append((seq, row["stop_id"], row["stop_arrival_seconds"],
                                          row["stop_departure_seconds"]))

    lookup = {(r["service_date"], r["route_id"], r["monthly_half_trip_id"]): k
              for k, r in targets.items()}
    if len(lookup) != len(targets):
        raise ValueError("Monthly half-trip IDs do not distinguish these study trips.")
    monthly_rows = defaultdict(list)
    terminal_orders = defaultdict(list)
    with ZipFile(data_dir / MONTHLY_ARCHIVE) as archive:
        member, = [name for name in archive.namelist() if name.endswith("2026-10.csv")]
        for row in _rows(archive, member):
            key = lookup.get((row["service_date"], row["route_id"], row["half_trip_id"]))
            if key is None or row["direction_id"] != "Outbound":
                continue
            seq = int(row["time_point_order"])
            if row["point_type"] == "Endpoint" and row["stop_id"] == "334":
                terminal_orders[key].append(seq)
            monthly_rows[key].append((seq, row["stop_id"], _monthly_seconds(row["actual"]), None))

    details = {}
    for key in targets:
        if len(terminal_orders[key]) != 1:
            raise ValueError(f"Expected one monthly endpoint order for {key}: {terminal_orders[key]}")
        terminal_order, = terminal_orders[key]
        earlier = [r for r in monthly_rows[key] if r[0] < terminal_order]
        lamp = lamp_rows[key]
        details[key] = {**_describe_prior("lamp", lamp),
                        "lamp_prior_stops_with_arrival": len({r[1] for r in lamp if r[2] is not None}),
                        "lamp_prior_stops_with_departure": len({r[1] for r in lamp if r[3] is not None}),
                        **_describe_prior("monthly", earlier)}
    return details

