"""Descriptive statistics for the October 2026 Ashmont validation cohort."""

import csv
from collections import defaultdict
from datetime import date, timedelta
from math import sqrt
from pathlib import Path
from statistics import mean, median, stdev
from tempfile import NamedTemporaryFile


ARRIVAL_FIELDS = {
    "A": "monthly_arrival_sec",
    "B": "lamp_arrival_sec",
    "C": "combined_arrival_sec",
}


def percentile(ordered, probability):
    """Linear interpolation at zero-based position (n - 1) * p (type 7)."""
    if not ordered:
        return None
    position = (len(ordered) - 1) * probability
    left = int(position)
    right = min(left + 1, len(ordered) - 1)
    return ordered[left] + (ordered[right] - ordered[left]) * (position - left)


def delay_seconds(rows, field):
    return [
        row[field] - row["scheduled_sec"]
        for row in rows
        if row[field] is not None
    ]


def summarize(rows, dataset, route):
    delays = delay_seconds(rows, ARRIVAL_FIELDS[dataset])
    minutes = sorted(delay / 60 for delay in delays)
    return {
        "dataset": dataset,
        "route_id": route,
        "scheduled_count": len(rows),
        "observation_count": len(minutes),
        "missing_count": len(rows) - len(minutes),
        "mean_delay_min": mean(minutes) if minutes else None,
        "median_delay_min": median(minutes) if minutes else None,
        "sample_sd_delay_min": stdev(minutes) if len(minutes) >= 2 else None,
        "min_delay_min": min(minutes, default=None),
        "p05_delay_min": percentile(minutes, .05),
        "p25_delay_min": percentile(minutes, .25),
        "p75_delay_min": percentile(minutes, .75),
        "p90_delay_min": percentile(minutes, .90),
        "p95_delay_min": percentile(minutes, .95),
        "max_delay_min": max(minutes, default=None),
        "early_count": sum(delay < 0 for delay in delays),
        "on_time_count": delays.count(0),
        "late_count": sum(delay > 0 for delay in delays),
    }


def write_csv(path, records):
    """Replace only completed CSVs so an interrupted write keeps the previous file."""
    stream = NamedTemporaryFile(
        mode="w", dir=path.parent, prefix=f".{path.stem}-", suffix=".tmp",
        encoding="utf-8", newline="", delete=False,
    )
    temporary = Path(stream.name)
    try:
        with stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]))
            writer.writeheader()
            for record in records:
                writer.writerow({
                    key: format(value, ".6f").rstrip("0").rstrip(".")
                    if isinstance(value, float) else value
                    for key, value in record.items()
                })
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def discrepancy_statistics(rows):
    """Compare paired estimates for a scheduled trip using absolute seconds."""
    values = defaultdict(list)
    for row in rows:
        monthly, lamp = row["monthly_arrival_sec"], row["lamp_arrival_sec"]
        if monthly is not None and lamp is not None:
            difference = abs(lamp - monthly)
            values[row["route_id"]].append(difference)
            values["all"].append(difference)

    summaries = []
    for route in sorted(values):
        pairs = sorted(values[route])
        for label, sample in [
            ("all_paired", pairs),
            ("over_18_seconds", [difference for difference in pairs if difference > 18]),
        ]:
            summaries.append({
                "route_id": route,
                "subset": label,
                "count": len(sample),
                "mean_abs_sec": mean(sample) if sample else None,
                "median_abs_sec": median(sample) if sample else None,
                "p90_abs_sec": percentile(sample, .90),
                "p95_abs_sec": percentile(sample, .95),
                "max_abs_sec": max(sample, default=None),
            })
    return summaries


def paired_delay_effects(by_route):
    """Hold the opportunity set constant to isolate changes from using LAMP clocks."""
    comparisons = []
    for route, group in sorted(by_route.items()):
        paired = [r for r in group if r["monthly_arrival_sec"] is not None
                  and r["lamp_arrival_sec"] is not None]
        monthly = delay_seconds(paired, "monthly_arrival_sec")
        lamp = delay_seconds(paired, "lamp_arrival_sec")
        flags_only = [b if abs(b - a) > 18 else a for a, b in zip(monthly, lamp)]
        for method, delays in [("monthly", monthly), ("lamp", lamp),
                               ("monthly_replacing_over_18s_only", flags_only)]:
            minutes = sorted(delay / 60 for delay in delays)
            comparisons.append({
                "route_id": route, "method": method, "paired_count": len(paired),
                "mean_delay_min": mean(minutes) if minutes else None,
                "p90_delay_min": percentile(minutes, .90),
                "p95_delay_min": percentile(minutes, .95),
            })
    return comparisons


def within_day_statistics(by_day, dataset, route):
    """Partition variation among observed trips about their overall route mean."""
    field = ARRIVAL_FIELDS[dataset]
    day_values = [delay_seconds(group, field)
                  for (day, group_route), group in sorted(by_day.items())
                  if group_route == route]
    observed_days = [day for day in day_values if day]
    all_delays = [value for day in observed_days for value in day]
    daily_sd = [stdev(day) / 60 for day in observed_days if len(day) >= 2]
    daily_ranges = [(max(day) - min(day)) / 60 for day in observed_days]
    within_ss = 0
    for day in observed_days:
        day_mean = mean(day)
        within_ss += sum((value - day_mean) ** 2 for value in day)
    total_ss = 0
    if all_delays:
        route_mean = mean(all_delays)
        total_ss = sum((value - route_mean) ** 2 for value in all_delays)
    within_df = len(all_delays) - len(observed_days)
    return {
        "dataset": dataset, "route_id": route,
        "scheduled_days": len(day_values), "observed_days": len(observed_days),
        "days_with_at_least_two_estimates": len(daily_sd),
        "days_with_early_and_late": sum(min(day) < 0 < max(day) for day in observed_days),
        "min_daily_sd_min": min(daily_sd, default=None),
        "median_daily_sd_min": median(daily_sd) if daily_sd else None,
        "max_daily_sd_min": max(daily_sd, default=None),
        "median_daily_range_min": median(daily_ranges) if daily_ranges else None,
        "pooled_within_day_sd_min": sqrt(within_ss / within_df) / 60 if within_df else None,
        "within_day_share_of_total_ss": within_ss / total_ss if total_ss else None,
    }


def write_statistics(data_dir, rows):
    """Rows carry one unique scheduled opportunity and nullable source arrival seconds."""
    directory = Path(data_dir)
    by_route = defaultdict(list)
    by_day = defaultdict(list)
    by_week = defaultdict(list)
    seen = set()
    for row in rows:
        day = date.fromisoformat(row["service_date"])
        route = row["route_id"]
        key = (day, route, row["scheduled_sec"])
        if key in seen:
            raise ValueError(f"Repeated scheduled cohort key: {key}")
        seen.add(key)
        week = day - timedelta(days=day.weekday())
        by_route[route].append(row)
        by_day[(day.isoformat(), route)].append(row)
        by_week[(week.isoformat(), route)].append(row)
    if not seen:
        raise ValueError("The reference schedule has no opportunities.")

    monthly = [summarize(by_route[route], dataset, route)
               for dataset in ARRIVAL_FIELDS for route in sorted(by_route)]
    write_csv(directory / "Scope_B_Dataset_Comparison.csv", monthly)
    for name, column, groups in [
        ("Daily", "service_date", by_day), ("Weekly", "week_start_monday", by_week)
    ]:
        stats = [{column: period, **summarize(group, dataset, route)}
                 for dataset in ARRIVAL_FIELDS for (period, route), group in sorted(groups.items())]
        write_csv(directory / f"Scope_B_{name}_Statistics.csv", stats)
    return {
        "monthly": monthly,
        "within_day": [within_day_statistics(by_day, dataset, route)
                       for dataset in ARRIVAL_FIELDS for route in sorted(by_route)],
        "discrepancies": discrepancy_statistics(rows),
        "paired_delay_effects": paired_delay_effects(by_route),
    }
