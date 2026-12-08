"""Fit same-slot and qualified upstream imputations exclusively on observed training endpoints."""
import csv
from collections import Counter, defaultdict
from fractions import Fraction
from math import floor, sqrt
from pathlib import Path
from statistics import mean, median


TRAIN = {f"2026-10-{d:02d}" for d in (1, 2, 5, 6, 7, 8, 9, 13, 14, 15, 16, 19, 20, 21, 22, 23)}
TEST = {f"2026-10-{d:02d}" for d in (26, 27, 28, 29, 30)}
MIN_PAIRS = 5


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def quantile(values, p):
    ordered = sorted(values)
    if not ordered:
        raise ValueError("An estimate needs at least one observed training donor")
    idx, rem = divmod((len(ordered) - 1) * p, 100)
    return Fraction(ordered[idx]) + (Fraction(rem, 100) * (ordered[idx + 1] - ordered[idx]) if rem else 0)


def quartiles(values):
    return tuple(quantile(values, p) for p in (25, 50, 75))


def seconds(value):
    # Round the absolute clock once; an exact half goes to the later clock second.
    return floor(value + Fraction(1, 2))


def fmt_clock(sec):
    return f"{sec // 3600:02}:{sec % 3600 // 60:02}:{sec % 60:02}"


def evidence_key(record):
    return record["service_date"], str(record["route_id"]), int(record["scheduled_sec"])


def paired_losses(observed, pairs, held_out_day=None):
    """Mask each eligible training donor's terminal before fitting both predictors."""
    dates = [d for d in pairs if d != held_out_day]
    if len(dates) < 2:
        return None, None
    errors_slot = []
    errors_up = []
    for day in dates:
        actual, anchor = observed[day], pairs[day]
        slot_pred = seconds(median(v for d, v in observed.items() if d not in (day, held_out_day)))
        slot_pred = max(anchor, slot_pred)
        remaining = [observed[d] - pairs[d] for d in dates if d != day]
        up_pred = anchor + seconds(median(remaining))
        errors_slot.append(abs(slot_pred - actual))
        errors_up.append(abs(up_pred - actual))
    return Fraction(sum(errors_slot), len(dates)), Fraction(sum(errors_up), len(dates))


def choose(observed, pairs, target_anchor, excluded_day=None):
    donors = [v for d, v in observed.items() if d != excluded_day]
    slot_q = quartiles(donors)
    if target_anchor is None:
        return slot_q, "same_slot_median", "No qualified upstream clock"
    bounded = tuple(max(q, target_anchor) for q in slot_q)
    remaining = [observed[d] - a for d, a in pairs.items() if d != excluded_day]
    if len(remaining) >= MIN_PAIRS:
        slot_loss, up_loss = paired_losses(observed, pairs, excluded_day)
        if up_loss < slot_loss or slot_q[1] < target_anchor:
            reason = ("Unconstrained slot median precedes the qualified upstream clock"
                      if slot_q[1] < target_anchor else "Lower paired training masking MAE")
            return tuple(target_anchor + q for q in quartiles(remaining)), "upstream_remaining_median", reason
        reason = "Upstream candidate did not improve paired training masking MAE"
    else:
        reason = f"Fewer than {MIN_PAIRS} qualified matching training duration donors"
    return bounded, "same_slot_median_with_anchor_floor", reason


def diagnostic_row(group, target_date, route, scheduled, day, actual, q, method):
    lo, pred, hi = map(seconds, q)
    return dict(group=group, missing_target_date=target_date, route_id=route,
                scheduled_sec=scheduled, masked_training_date=day, method=method,
                observed_delay_sec=actual-scheduled, lower_delay_sec=lo-scheduled,
                predicted_delay_sec=pred-scheduled, upper_delay_sec=hi-scheduled,
                error_sec=pred-actual)


def diagnostic_summary(method, group, rows):
    errors = [row["error_sec"] for row in rows]
    absolute = list(map(abs, errors))
    return dict(method=method, population=group, n=len(rows),
                mean_error_sec=round(mean(errors), 6), mae_sec=round(mean(absolute), 6),
                median_abs_error_sec=median(absolute), rmse_sec=round(sqrt(mean(x*x for x in errors)), 6),
                p90_abs_error_sec=float(quantile(absolute, 90)), max_abs_error_sec=max(absolute),
                within_180_sec_count=sum(a <= 180 for a in absolute),
                within_p25_p75_count=sum(r["lower_delay_sec"] <= r["observed_delay_sec"] <= r["upper_delay_sec"]
                                         for r in rows))


def prepare_imputations(dataset_c_rows, output_dir, upstream_dir=None):
    """Write audit and training masking tables. Return proposals by (date, route, scheduled sec)."""
    output_dir = Path(output_dir)
    upstream_dir = Path(upstream_dir) if upstream_dir else output_dir
    targets = read_csv(upstream_dir / "upstream_targets.csv")
    target_map = {evidence_key(r): r for r in targets}
    raw = {evidence_key(r): r for r in dataset_c_rows}
    missing = {k for k, r in raw.items() if r["combined_arrival_sec"] in ("", None)}
    if (len(raw) != 861 or {k[0] for k in raw} != TRAIN | TEST or len(targets) != 8 or
            missing != target_map.keys() or sum(k[0] in TRAIN for k in missing) != 7):
        raise ValueError("Gap or date alignment differs from the approved eight-gap 16/5 design")
    slots = defaultdict(dict)
    for (day, route, sched), r in raw.items():
        if day in TRAIN and r["combined_arrival_sec"] not in ("", None):
            arr = int(r["combined_arrival_sec"])
            if arr - sched != int(r["combined_delay_sec"]):
                raise ValueError(f"Dataset C observed delay mismatch on {day} {route} {sched}")
            slots[route, sched][day] = arr
    if sum(map(len, slots.values())) != 649:
        raise ValueError("Expected exactly 649 originally available training endpoints")

    pairs_by_target = defaultdict(dict)
    for r in read_csv(upstream_dir / "upstream_training_donors.csv"):
        slot = str(r["route_id"]), int(r["scheduled_sec"])
        key = r["target_date"], *slot
        target = target_map[key]
        day = r["donor_date"]
        clock = int(r["anchor_time_sec"])
        term = int(r["terminal_sec"])
        if (day not in TRAIN or day in pairs_by_target[key] or slots[slot].get(day) != term
                or r["donor_trip_id"] != raw[(day, *slot)]["trip_id"]
                or r["terminal_source"] != raw[(day, *slot)]["combined_source"]
                or str(r["anchor_stop_id"]) != str(target["anchor_stop_id"])
                or int(r["anchor_seq"]) != int(target["anchor_seq"])
                or term - clock != int(r["remaining_sec"]) or term < clock):
            raise ValueError(f"Unverified upstream training pair at {key} {day}")
        pairs_by_target[key][day] = clock

    estimates = {}
    masks = []
    for (route, sched), observed in sorted(slots.items()):
        for day, actual in sorted(observed.items()):
            qs = quartiles([v for d,v in observed.items() if d != day])
            masks.append(diagnostic_row("all_training_slots", "", route, sched, day, actual, qs, "same_slot_median"))
    summary = []
    for group in ("all_training", "route_22", "route_23", "affected_slots"):
        selected = [r for r in masks if group == "all_training" or group == "route_" + r["route_id"]
                    or (group == "affected_slots" and (r["route_id"],r["scheduled_sec"]) in {k[1:] for k in missing})]
        summary.append(diagnostic_summary("same_slot_median", group, selected))
    for key in sorted(missing):
        day, route, sched = key
        target = target_map[key]
        observed = slots[route, sched]
        pairs = pairs_by_target[key]
        qualified = target["qualification"] == "qualified"
        anchor = int(target["anchor_time_sec"]) if qualified else None
        if pairs and not qualified:
            raise ValueError(f"Calibration supplied for unqualified target {key}")
        chosen_q, method, why = choose(observed, pairs, anchor)
        lower, central, upper = (seconds(q) - sched for q in chosen_q)
        if not lower <= central <= upper or (anchor is not None and lower + sched < anchor):
            raise ValueError(f"Chronology or interval ordering failed for {key}")
        qs = quartiles([v - sched for v in observed.values()])
        bounded_q = tuple(max(sched+q, anchor) if anchor is not None else sched+q for q in qs)
        rt = quartiles([observed[d] - clock for d, clock in pairs.items()]) if pairs else (None, None, None)
        slot_loss, up_loss = paired_losses(observed, pairs)
        sources = Counter(raw[(d, route, sched)]["combined_source"] for d in observed)
        estimates[key] = dict(
            service_date=day, split="training" if day in TRAIN else "heldout", route_id=route,
            scheduled_time=fmt_clock(sched), scheduled_sec=sched, trip_id=raw[key]["trip_id"],
            source="imputed", method=method, decision=why, slot_donors=len(observed),
            monthly_slot_donors=sources["monthly"], lamp_proxy_slot_donors=sources["lamp_proxy_only"],
            slot_donor_dates="|".join(sorted(observed)),
            slot_p25_delay_sec=float(qs[0]), slot_median_delay_sec=float(qs[1]), slot_p75_delay_sec=float(qs[2]),
            anchor_qualification=target["qualification"], anchor_reason=target["reason"],
            anchor_source=target["anchor_source"], anchor_event=target["anchor_event"],
            anchor_seq=target["anchor_seq"], terminal_seq=target["terminal_seq"], anchor_stop_id=target["anchor_stop_id"],
            anchor_time_sec=anchor if anchor is not None else "", vehicle_label=target["vehicle_label"],
            upstream_donors=len(pairs), upstream_donor_dates="|".join(sorted(pairs)),
            remaining_p25_sec=float(rt[0]) if rt[0] is not None else "",
            remaining_median_sec=float(rt[1]) if rt[1] is not None else "",
            remaining_p75_sec=float(rt[2]) if rt[2] is not None else "",
            paired_slot_floor_mae_sec=float(slot_loss) if slot_loss is not None else "",
            paired_upstream_mae_sec=float(up_loss) if up_loss is not None else "",
            upstream_candidate_delay_sec=seconds(anchor+rt[1])-sched if anchor is not None and pairs else "",
            chronology_constrained_slot_p25_delay_sec=seconds(bounded_q[0])-sched,
            chronology_constrained_slot_median_delay_sec=seconds(bounded_q[1])-sched,
            chronology_constrained_slot_p75_delay_sec=seconds(bounded_q[2])-sched,
            selected_p25_delay_before_rounding_sec=float(chosen_q[0]-sched),
            selected_median_delay_before_rounding_sec=float(chosen_q[1]-sched),
            selected_p75_delay_before_rounding_sec=float(chosen_q[2]-sched),
            lower_delay_sec=lower, central_delay_sec=central, upper_delay_sec=upper,
            imputed_arrival_time=fmt_clock(sched+central), imputed_arrival_sec=sched+central)
        target_name = f"{day} R{route} {fmt_clock(sched)}"
        base_scope = [r for r in masks if r["group"] == "all_training_slots" and r["route_id"] == route and r["scheduled_sec"] == sched]
        summary.append(diagnostic_summary("same_slot_median", target_name + " | all available slot days", base_scope))
        matched_rows = defaultdict(list)
        for donor_day, donor_anchor in sorted(pairs.items()):
            if len(pairs) < 2:
                break
            slot_fold = quartiles([a for d,a in observed.items() if d != donor_day])
            rem_fold = quartiles([observed[d]-a for d,a in pairs.items() if d != donor_day])
            nested_q, _, _ = choose(observed, pairs, donor_anchor, excluded_day=donor_day)
            for label, predictions in (
                ("same_slot_median", slot_fold),
                ("same_slot_median_with_anchor_floor", tuple(max(a, donor_anchor) for a in slot_fold)),
                ("upstream_remaining_median", tuple(donor_anchor+q for q in rem_fold)),
                ("rule_refit_without_masked_day", nested_q)):
                row = diagnostic_row("anchor_matched", day, route, sched, donor_day, observed[donor_day], predictions, label)
                matched_rows[label].append(row)
                masks.append(row)
        for label, rows in matched_rows.items():
            summary.append(diagnostic_summary(label, target_name + " | paired training days", rows))
    output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(output_dir / "imputations.csv", list(estimates.values()))
    write_csv(output_dir / "imputation_masked_training_predictions.csv", masks)
    write_csv(output_dir / "imputation_validation.csv", summary)
    return estimates
