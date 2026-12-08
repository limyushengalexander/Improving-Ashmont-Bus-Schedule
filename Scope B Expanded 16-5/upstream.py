"""Check same-trip upstream events and obtain training-only remaining travel times."""
from collections import defaultdict
import argparse
import csv
from datetime import date
from pathlib import Path
from statistics import median
import sys
from zipfile import ZipFile

import pyarrow.dataset as ds

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "Data Dec 6 2026"
TRAIN = {f"2026-10-{v:02d}" for v in (1, 2, 5, 6, 7, 8, 9, 13, 14, 15, 16, 19, 20, 21, 22, 23)}

def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def key(r):
    return r["service_date"], r["route_id"], r["trip_id"]


def slot(r):
    return r["route_id"], r["scheduled_sec"]


def source_rows(data, selected):
    """Read only the trip/date subset required for the eight target slots."""
    keyed = {key(r): r for r in selected}
    trips = {k[2] for k in keyed}
    dates = {date.fromisoformat(k[0]) for k in keyed}
    columns = ["service_date", "route_id", "direction_id", "trip_id", "trip_id_gtfs",
               "vehicle_label", "stop_id", "gtfs_stop_sequence", "stop_sequence",
               "stop_arrival_seconds", "stop_departure_seconds", "plan_stop_departure_sam",
               "tm_actual_arrival_time_sam", "tm_actual_departure_time_sam", "waiver_remark",
               "is_full_trip", "schedule_joined", "gtfs_departure_dt", "gtfs_arrival_dt"]
    filt = (ds.field("service_date").isin(sorted(dates)) & ds.field("route_id").isin(["22", "23"])
            & (ds.field("direction_id") == 0)
            & (ds.field("trip_id").isin(sorted(trips)) | ds.field("trip_id_gtfs").isin(sorted(trips))))
    scanner = ds.dataset(data / "LAMP_ALL_Bus_Events.parquet", format="parquet").scanner(
        columns=columns, filter=filt, batch_size=32768, use_threads=False,
        batch_readahead=1, fragment_readahead=1)
    result = defaultdict(list)
    for batch in scanner.to_batches():
        for r in batch.to_pylist():
            day = r["service_date"].isoformat()
            keys = [(day, r["route_id"], t) for t in {r["trip_id"], r["trip_id_gtfs"]} if t is not None
                    and (day, r["route_id"], t) in keyed]
            if len(keys) > 1:
                raise ValueError(f"Conflicting GTFS/trip identifiers: {keys}")
            if keys:
                result[keys[0]].append(r)
    return result


def dated_patterns(data, selected):
    """Use the same calendar and true-terminal reconstruction as the verified 14-day study."""
    sys.path.insert(0, str(data / "Scope B Training and Testing"))
    from nominal_identity import FEEDS, _feed_arrivals
    needed = {key(r): r for r in selected}
    result = {}
    for suffix in FEEDS:
        path = data / f"202610{suffix}.zip"
        if not path.exists() and suffix == "14":
            path = data.parent / path.name
        for (day, route, sec), trip in _feed_arrivals(path):
            k = (day, route, trip["trip_id"])
            if k in needed:
                r = needed[k]
                if k in result or int(r["scheduled_sec"]) != sec or int(r["stop_sequence"]) != trip["sequence"]:
                    raise ValueError(f"Conflicting terminal schedule for {k}")
                result[k] = {seq: (stop, arr, dep) for seq, stop, arr, dep in trip["pattern"]}
    if result.keys() != needed.keys():
        raise ValueError(f"Missing dated trip patterns: {needed.keys()-result.keys()}")
    return result


def monthly_trace(data, targets, patterns):
    from scope_b_reference import MONTHLY_ARCHIVE, _monthly_seconds, _rows
    ids = {(r["service_date"], r["route_id"], r["monthly_half_trip_id"]): r for r in targets}
    seen_terminal, timed = {}, defaultdict(list)
    with ZipFile(data / MONTHLY_ARCHIVE) as monthly:
        member, = [s for s in monthly.namelist() if s.endswith("2026-10.csv")]
        for r in _rows(monthly, member):
            if r["direction_id"] != "Outbound":
                continue
            target = ids.get((r["service_date"], r["route_id"], r["half_trip_id"]))
            if target is None:
                continue
            k = key(target)
            if r["point_type"] == "Endpoint" and r["stop_id"] == "334":
                if k in seen_terminal or r["actual"] or _monthly_seconds(r["scheduled"]) != int(target["scheduled_sec"]):
                    raise ValueError(f"Unexpected monthly endpoint: {k}")
                seen_terminal[k] = int(r["time_point_order"])
            elif r["actual"]:
                timed[k].append((int(r["time_point_order"]), r["stop_id"], _monthly_seconds(r["actual"])))
    if set(seen_terminal) != {key(r) for r in targets}:
        raise ValueError("Monthly endpoint coverage changed")
    for k, observations in timed.items():
        for order, stop, _ in observations:
            if order >= seen_terminal[k] or stop not in {p[0] for p in patterns[k].values()}:
                raise ValueError(f"Unmatched earlier monthly timepoint {k} {stop}")
    return timed


def clock_seconds(dt, day):
    if dt is None:
        return None
    return ((dt.date() - date.fromisoformat(day)).days * 86400
            + dt.hour * 3600 + dt.minute * 60 + dt.second)


def stop_events(row, events, pattern):
    """Identify trip-bound, real-time supported departures. Keep vehicle traces separate."""
    trip = row["trip_id"]
    terminal = int(row["stop_sequence"])
    results = defaultdict(dict)
    terminal_rows = []
    for event in events:
        if event["stop_id"] == "334" and event["gtfs_stop_sequence"] == terminal:
            terminal_rows.append(event)
        seq = event["gtfs_stop_sequence"]
        if seq is None or not 0 < seq < terminal or event["stop_departure_seconds"] is None:
            continue
        if event["schedule_joined"] != "JOIN" or event["trip_id_gtfs"] != trip:
            continue
        stop = event["stop_id"]
        label = event["vehicle_label"]
        if not label or label == "____" or seq not in pattern or pattern[seq][0] != stop:
            continue
        ar, dep = event["stop_arrival_seconds"], event["stop_departure_seconds"]
        if ar is not None and ar > dep:
            continue
        gtfs = clock_seconds(event["gtfs_departure_dt"], row["service_date"])
        tm = event["tm_actual_departure_time_sam"]
        if dep != gtfs and dep != tm:
            continue
        method = "GTFS+TM" if dep == gtfs == tm else ("GTFS" if dep == gtfs else "TM")
        details = (stop, dep, method, event["waiver_remark"] or "")
        if seq in results[label] and results[label][seq] != details:
            raise ValueError(f"Conflicting repeated upstream departure: {key(row)} {label} {seq}")
        results[label][seq] = details
    return results, terminal_rows


def median_cell(values):
    return median(values) if values else ""


def extract(data_dir, output_dir):
    data, out = Path(data_dir).resolve(), Path(output_dir).resolve()
    source = read_csv(data / "Scope_B_Combined_Arrivals.csv")
    targets = [r for r in source if not r["combined_arrival_sec"]]
    targets_by_key = {key(r): r for r in targets}
    if len(targets) != 8 or sum(r["service_date"] in TRAIN for r in targets) != 7:
        raise ValueError("Expected seven training and one held-out target")
    slots = {slot(r) for r in targets}
    selected = [r for r in source if key(r) in targets_by_key or (slot(r) in slots and r["service_date"] in TRAIN)]
    patterns = dated_patterns(data, selected)
    raw = source_rows(data, selected)
    monthly = monthly_trace(data, targets, patterns)
    parsed = {key(r): stop_events(r, raw[key(r)], patterns[key(r)]) for r in selected}
    donors_out, target_out, alternatives, diagnostics = [], [], [], []

    for target in targets:
        k = key(target)
        vehicles, terms = parsed[k]
        if any(v["stop_arrival_seconds"] is not None for v in terms):
            raise ValueError(f"A target has a published LAMP terminal arrival: {k}")
        terminal_vehicles = {v["vehicle_label"] for v in terms}
        base = dict(service_date=k[0], route_id=k[1], scheduled_sec=int(target["scheduled_sec"]),
                    scheduled_time=target["scheduled_time"], trip_id=k[2])
        monthly_events = sorted(monthly[k])
        day_info = dict(terminal_seq=int(target["stop_sequence"]), monthly_half_trip_id=target["monthly_half_trip_id"],
                        monthly_timed_prior_count=len(monthly_events),
                        monthly_last_stop_id=monthly_events[-1][1] if monthly_events else "",
                        monthly_last_time_sec=monthly_events[-1][2] if monthly_events else "",
                        terminal_vehicle_labels="|".join(sorted(x or "" for x in terminal_vehicles)),
                        terminal_waiver_codes="|".join(sorted({v["waiver_remark"] for v in terms if v["waiver_remark"]})))
        details, td = [], []
        for vehicle, trace in sorted(vehicles.items()):
            seq = max(trace)
            stop, sec, support, waiver = trace[seq]
            times = [val[1] for _,val in sorted(trace.items())]
            verified = times == sorted(times) and vehicle in terminal_vehicles
            valid_donors = []
            for other in selected:
                if slot(other) != slot(target) or other["service_date"] not in TRAIN or not other["combined_arrival_sec"]:
                    continue
                ok = key(other)
                other_traces, other_terms = parsed[ok]
                # Couple the donor's upstream vehicle to the same trip's validated LAMP terminal row;
                # retain Dataset C's monthly-first clock for the outcome.
                lamp_clock = other["lamp_arrival_sec"]
                term_vehicles = {t["vehicle_label"] for t in other_terms
                                 if lamp_clock and t["stop_arrival_seconds"] == int(lamp_clock)}
                matching = [(v, tr) for v, tr in other_traces.items() if v in term_vehicles
                            and seq in tr and tr[seq][0] == stop]
                reason = ""
                if len(term_vehicles) != 1 or len(matching) != 1:
                    reason = "no_unique_vehicle_with_matching_anchor_and_LAMP_terminal"
                else:
                    v, tr = matching[0]
                    dstop, dsec, dsupport, _ = tr[seq]
                    end = int(other["combined_arrival_sec"])
                    if end < dsec:
                        reason = "terminal_precedes_upstream_departure"
                    else:
                        valid_donors.append(dict(target_date=k[0], route_id=k[1],
                            scheduled_sec=int(target["scheduled_sec"]), donor_date=ok[0],
                            donor_trip_id=ok[2], anchor_stop_id=stop, anchor_seq=seq,
                            anchor_time_sec=dsec, terminal_sec=end, remaining_sec=end-dsec,
                            terminal_source=other["combined_source"], donor_vehicle_label=v,
                            anchor_support=dsupport, donor_LAMP_terminal_sec=int(lamp_clock),
                            endpoint_clock_difference_sec=end-int(lamp_clock)))
                if reason:
                    diagnostics.append(dict(target_date=k[0],route_id=k[1],target_trip_id=k[2],
                        anchor_vehicle=vehicle,anchor_stop_id=stop,anchor_seq=seq,donor_date=ok[0],donor_trip_id=ok[2],reason=reason))
            median_rem = median_cell([r["remaining_sec"] for r in valid_donors])
            a = dict(**base, candidate_vehicle=vehicle, anchor_stop_id=stop, anchor_seq=seq,
                     anchor_time_sec=sec, anchor_support=support, anchor_waiver=waiver,
                     checked_timed_stops=len(trace), ordered_trace_and_terminal_label=verified,
                     donor_count=len(valid_donors), median_remaining_sec=median_rem,
                     conditional_terminal_sec=sec+median_rem if median_rem!="" else "")
            alternatives.append(a)
            if verified:
                details.append(a)
                td.extend(valid_donors)
        # Two vehicles actually reporting stop departures is an ambiguity even if one
        # traveled farther along the scheduled trip. Never mix their clocks or donors.
        if len(vehicles) > 1:
            qual, reason = "ambiguous_vehicle", "Distinct timed vehicles share this trip; neither has a terminal clock."
        elif len(details) == 1:
            qual, reason = "qualified", "Trace matches GTFS trip/sequence/stop, real-time departure and terminal vehicle label."
        else:
            qual, reason = "unavailable", "No uniquely attributable upstream real-time departure."
        chosen = details[0] if qual == "qualified" else {}
        if chosen and chosen["anchor_seq"] == 1:
            reason += " Origin-only anchor; downstream movement is unconfirmed."
        if day_info["terminal_waiver_codes"]:
            reason += " Terminal carries an exception/waiver code; completion is unconfirmed."
        target_out.append(dict(**base, anchor_stop_id=chosen.get("anchor_stop_id", ""),
                               anchor_seq=chosen.get("anchor_seq",""), anchor_time_sec=chosen.get("anchor_time_sec",""),
                               anchor_event="departure" if chosen else "", anchor_source="LAMP" if chosen else "",
                               vehicle_label=chosen.get("candidate_vehicle",""), qualification=qual, reason=reason,
                               anchor_support=chosen.get("anchor_support",""), qualifying_timed_vehicle_count=len(vehicles),
                               donor_count=len(td) if chosen else 0, **day_info))
        if chosen:
            donors_out.extend(td)
    out.mkdir(parents=True, exist_ok=True)
    for name, table in (("upstream_targets.csv",target_out),("upstream_training_donors.csv",donors_out),
                        ("upstream_alternatives.csv",alternatives),("upstream_donor_exclusions.csv",diagnostics)):
        write_csv(out/name, table)
    return target_out, donors_out


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DATA)
    parser.add_argument("--output-dir", type=Path, default=HERE/"evidence")
    args=parser.parse_args()
    targets, donors = extract(args.data_dir, args.output_dir)
    print(f"Checked {len(targets)} missing trips; {len(donors)} matched training donor pairs.")
