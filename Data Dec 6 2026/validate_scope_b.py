"""Validate the October 2026 Ashmont cohort. Run with Python 3.12+ and PyArrow.

From the data directory: python validate_scope_b.py
Use --output-dir to reproduce the deliverables in another directory.
"""
import argparse
from collections import defaultdict
from datetime import datetime, time
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from uuid import uuid4

import pyarrow.parquet as pq

from scope_b_reference import load_reference
from scope_b_missing import trace_missing
from scope_b_statistics import write_csv, write_statistics
from scope_b_report import write_report


def clock(seconds):
    if seconds is None:
        return ""
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def seconds(event, field):
    value = event[field]
    if value is None:
        return None
    delta = (value - datetime.combine(event["service_date"], time())).total_seconds()
    if not delta.is_integer():
        raise ValueError(f"Unexpected fractional second in {field}")
    return int(delta)


def classify(event):
    """Project evidence labels for the published terminal arrival, using raw components."""
    integrated = event["stop_arrival_seconds"]
    if integrated != seconds(event, "stop_arrival_dt"):
        return "clock_mismatch", False
    tm = seconds(event, "tm_actual_arrival_dt")
    gtfs = seconds(event, "gtfs_arrival_dt")
    first = seconds(event, "gtfs_first_in_transit_dt")
    last = seconds(event, "gtfs_last_in_transit_dt")
    direct = [v for v in (tm, gtfs) if v is not None]
    if integrated is None:
        return "missing", False
    candidates = direct + ([last] if last is not None else [])
    if not candidates or max(candidates) != integrated:
        # Upstream sequencing may adjust an estimate. Send unmatched cases to review.
        return "review_component_or_sequence_adjustment", False
    if integrated in direct:
        return ("direct_and_proxy_tie" if integrated == last else "direct_component"), True
    if first is None or last < first:
        return "review_in_transit_sequence", False
    return ("proxy_with_direct_component" if direct else "proxy_only"), True


def decide(events):
    usable = [e for e in events if e["_usable"]]
    published = {e["stop_arrival_seconds"] for e in events if e["stop_arrival_seconds"] is not None}
    if len(published) > 1:
        return None, "conflicting_published_times_review"
    if not usable:
        return None, ("no_published_time" if not published else "unqualified_time_review")
    if len(events) == 1:
        return usable[0], "single_row"
    # Equal times give the same estimate. Preserve every source row reference.
    return usable[0], ("one_supported_time" if len(usable) == 1 else "identical_supported_times")


def identify(ref, event):
    expected = (ref["stop_id"], int(ref["direction_id"]), ref["gtfs_departure_sec"],
                ref["gtfs_arrival_sec"], ref["stop_sequence"])
    actual = (event["stop_id"], event["direction_id"], event["plan_stop_departure_sam"],
              event["plan_stop_departure_sam"], event["gtfs_stop_sequence"])
    if actual != expected or event["point_type"] != "end":
        raise ValueError(f"Endpoint or schedule mismatch for {ref['trip_id']}")
    if event["trip_id_gtfs"] not in (None, ref["trip_id"]):
        raise ValueError(f"Conflicting trip identifiers for {ref['trip_id']}")


def compare(ref, events):
    for e in events:
        identify(ref, e)
        e["_method"], e["_usable"] = classify(e)
    selected, decision = decide(events)
    # Keep the raw row available for documenting null fields when selection is impossible.
    evidence = selected if selected is not None else events[0]
    monthly = ref["monthly_actual_sec"]
    lamp = selected["stop_arrival_seconds"] if selected else None
    use_monthly = monthly is not None
    combined = monthly if use_monthly else lamp
    sched = ref["gtfs_arrival_sec"]
    method = selected["_method"] if selected else decision
    record = dict(service_date=ref["service_date"], route_id=ref["route_id"], trip_id=ref["trip_id"],
                  stop_id=ref["stop_id"], stop_sequence=ref["stop_sequence"],
                  monthly_half_trip_id=ref["monthly_half_trip_id"], scheduled_sec=sched,
                  scheduled_time=clock(sched), monthly_arrival_sec=monthly, lamp_arrival_sec=lamp,
                  combined_arrival_sec=combined, lamp_method=method,
                  combined_source="monthly" if use_monthly else ("lamp_" + method if selected else "missing"),
                  lamp_event_rows="|".join(str(e["_index"]) for e in events),
                  lamp_selected_row=selected["_index"] if selected else None,
                  lamp_event_count=len(events), selection_rule=decision)
    for prefix, value in (("monthly",monthly),("lamp",lamp),("combined",combined)):
        record[prefix + "_arrival_time"] = clock(value)
        record[prefix + "_delay_sec"] = value-sched if value is not None else None
    tm = seconds(evidence,"tm_actual_arrival_dt")
    gtfs = seconds(evidence,"gtfs_arrival_dt")
    first = seconds(evidence,"gtfs_first_in_transit_dt")
    last = seconds(evidence,"gtfs_last_in_transit_dt")
    diagnostics = dict(tm_arrival_time=clock(tm), gtfs_stopped_arrival_time=clock(gtfs),
                       first_in_transit_time=clock(first), last_in_transit_time=clock(last),
                       in_transit_span_sec=last-first if first is not None and last is not None else None,
                       terminal_vehicle_labels="|".join(str(e["vehicle_label"] or "") for e in events),
                       terminal_waiver_codes="|".join(str(e["waiver_remark"] or "") for e in events).strip("|"),
                       terminal_partial_trip=any(e["is_full_trip"] is False for e in events))
    if monthly is not None and lamp is not None:
        delta = lamp - monthly
        if not delta:
            pattern = "same_estimate"
        elif tm == monthly and last == lamp:
            pattern = "monthly_equals_tm_lamp_equals_last_in_transit"
        elif tm == lamp:
            pattern = "lamp_equals_tm_monthly_differs"
        elif tm is None and last == lamp:
            pattern = "tm_missing_lamp_equals_last_in_transit"
        else:
            pattern = "other"
        diagnostics.update(difference_sec=delta, absolute_difference_sec=abs(delta),
                           over_18_seconds=int(abs(delta)>18), component_pattern=pattern)
    return record, diagnostics


def select_fields(row, fields):
    return {field: row[field] for field in fields.split()}


def process(data_dir, stage):
    reference = load_reference(data_dir)
    keyed = {(r["service_date"],r["route_id"],r["trip_id"]):r for r in reference}
    events = defaultdict(list)
    table = pq.ParquetFile(data_dir/"LAMP_ALL_Ashmont_October_2026.parquet",
                           page_checksum_verification=True).read()
    for i,e in enumerate(table.to_pylist(),1):
        k = (str(e["service_date"]), e["route_id"], e["trip_id"])
        e["_index"] = i
        events[k].append(e)
    if set(events) != set(keyed) or len(keyed) != len(reference):
        raise ValueError("LAMP rows and unique dated GTFS cohort differ")
    rows, pairs, missing, duplicates, recovery = [], [], [], [], []
    for k,ref in sorted(keyed.items(),key=lambda item:(item[0][0],item[1]["gtfs_arrival_sec"],item[0][1])):
        group = events[k]
        r, diag = compare(ref, group)
        rows.append(r)
        ids = select_fields(r,"service_date route_id trip_id stop_sequence scheduled_time")
        flags = select_fields(r,"lamp_event_rows lamp_selected_row lamp_method selection_rule")
        times = select_fields(r,"monthly_arrival_time lamp_arrival_time monthly_delay_sec lamp_delay_sec")
        if "difference_sec" in diag:
            pairs.append({**ids,**times,**flags,**select_fields(diag,"tm_arrival_time gtfs_stopped_arrival_time last_in_transit_time difference_sec absolute_difference_sec over_18_seconds component_pattern")})
        else:
            status = ("recovered_by_lamp" if r["lamp_arrival_sec"] is not None else
                      "monthly_only" if r["monthly_arrival_sec"] is not None else "unresolved_both")
            missing.append({**ids,**times,"coverage_decision":status,**flags,**diag})
            if status=="recovered_by_lamp":
                recovery.append(missing[-1])
        if len(group)>1:
            for e in group:
                duplicates.append({**ids,"row":e["_index"],"pullout":e["tm_pullout_id"],
                    "vehicle":e["vehicle_label"],"arrival":clock(e["stop_arrival_seconds"]),"method":e["_method"],
                    "decision":r["selection_rule"],"selected":e["_index"]==r["lamp_selected_row"]})
    traced=trace_missing(data_dir,[r for r in rows if r["lamp_arrival_sec"] is None])
    trace_fields=list(next(iter(traced.values())).keys())
    for r in missing:
        t=traced.get((r["service_date"],r["route_id"],r["trip_id"]),{})
        r.update({f:t.get(f) for f in trace_fields})
    write_csv(stage/"Scope_B_Combined_Arrivals.csv",rows)
    write_csv(stage/"Scope_B_Source_Discrepancies.csv",pairs)
    write_csv(stage/"Scope_B_Missing_Observations.csv",missing)
    stats=write_statistics(stage,rows)
    write_report(stage,rows,pairs,missing,duplicates,stats,table.num_rows,recovery)
    return len(rows)


def publish_file(source, output_dir):
    """Publish atomically using the output directory's inherited permissions."""
    pending = output_dir / f".scope-b-{uuid4().hex}.tmp"
    # A new ordinary file inherits the destination ACL. Renaming a private staging
    # file directly would carry its owner-only Windows permissions into the release.
    target = pending.open("xb")
    try:
        with target, source.open("rb") as reader:
            copyfileobj(reader, target)
        pending.replace(output_dir / source.name)
    finally:
        pending.unlink(missing_ok=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir",type=Path,default=Path(__file__).resolve().parent)
    parser.add_argument("--output-dir",type=Path)
    args=parser.parse_args()
    output=(args.output_dir or args.data_dir).resolve()
    output.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=output) as temp:
        stage=Path(temp)
        count=process(args.data_dir.resolve(),stage)
        for file in sorted(stage.iterdir()):
            publish_file(file, output)
    print(f"Validated {count} scheduled arrivals. Outputs: {output}")

