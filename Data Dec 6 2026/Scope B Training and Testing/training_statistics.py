"""Summarize signed Dataset C delays and construct candidate route-level boxes."""

import csv
from collections import defaultdict
from fractions import Fraction
from math import ceil, floor
from pathlib import Path
from statistics import mean, median, stdev


ROUTE_DAY_COUNTS = {"22": 18, "23": 23}
PERCENTILES = (5, 25, 75, 90, 95)


def _percentile(ordered, percent):
    """Type-7 linear interpolation, with exact arithmetic for rounding bounds."""
    index, remainder = divmod((len(ordered) - 1) * percent, 100)
    if remainder == 0:
        return Fraction(ordered[index])
    return ordered[index] + Fraction(remainder, 100) * (ordered[index + 1] - ordered[index])


def _summarize(values):
    ordered = sorted(values)
    n = len(ordered)
    quantiles = {p: _percentile(ordered, p) for p in PERCENTILES}
    early = sum(value < 0 for value in ordered)
    on_time = ordered.count(0)
    late = n - early - on_time
    return {
        "observation_count": n,
        "mean_delay_sec": mean(ordered),
        "median_delay_sec": median(ordered),
        "sample_sd_delay_sec": stdev(ordered),
        "min_delay_sec": ordered[0],
        **{f"p{p:02}_delay_sec": q for p, q in quantiles.items()},
        "max_delay_sec": ordered[-1],
        "iqr_delay_sec": quantiles[75] - quantiles[25],
        "early_count": early,
        "on_time_count": on_time,
        "late_count": late,
        "early_proportion": early / n,
        "on_time_proportion": on_time / n,
        "late_proportion": late / n,
    }


def _complete_day_groups(rows, expected_days):
    """Require a complete 18 + 23 observations per day before summarizing."""
    groups = defaultdict(list)
    for row in rows:
        key = row["service_date"], str(row["route_id"])
        if row["delay_sec"] in (None, ""):
            raise ValueError(f"Missing delay on included date/route {key}")
        groups[key].append(int(row["delay_sec"]))
    days = {day for day, route in groups}
    expected_keys = {(day, route) for day in days for route in ROUTE_DAY_COUNTS}
    if len(days) != expected_days or set(groups) != expected_keys:
        raise ValueError(f"Expected {expected_days} complete dates for Routes 22 and 23")
    for (day, route), values in groups.items():
        if len(values) != ROUTE_DAY_COUNTS[route]:
            raise ValueError(f"Wrong observation count: {day}, route {route}, {len(values)}")
    return groups


def _daily_records(groups):
    return [
        {"service_date": day, "route_id": route, **_summarize(values)}
        for (day, route), values in sorted(groups.items())
    ]


def _candidate_boxes(summaries):
    records = []
    for name, lower_p, upper_p in (
        ("nominal", None, None),
        ("P75", None, 75),
        ("P90", None, 90),
        ("P95", None, 95),
        ("two_sided_P05_P95", 5, 95),
    ):
        record = {"candidate_set": name}
        count = 1
        for route, summary in summaries.items():
            lower = floor(summary[f"p{lower_p:02}_delay_sec"] / 60) if lower_p else 0
            upper = ceil(summary[f"p{upper_p:02}_delay_sec"] / 60) if upper_p else 0
            if upper < lower:
                raise ValueError(f"Empty candidate interval for {name}, route {route}")
            record[f"route_{route}_lower_min"] = lower
            record[f"route_{route}_upper_min"] = upper
            count *= upper - lower + 1
        record["scenario_count"] = count
        records.append(record)
    return records


def _excluded_days(rows):
    """Count scheduled and available estimates, retaining missing as missing."""
    by_day = defaultdict(list)
    for row in rows:
        by_day[row["service_date"]].append(row)
    records = []
    for day, day_rows in sorted(by_day.items()):
        record = {"service_date": day}
        missing_day = 0
        for route, expected in ROUTE_DAY_COUNTS.items():
            route_rows = [row for row in day_rows if str(row["route_id"]) == route]
            if len(route_rows) != expected:
                raise ValueError(f"Wrong scheduled count on excluded {day}, route {route}")
            missing = sum(row["delay_sec"] in (None, "") for row in route_rows)
            record[f"route_{route}_scheduled"] = expected
            record[f"route_{route}_observed"] = expected - missing
            record[f"route_{route}_missing"] = missing
            missing_day += missing
        if missing_day == 0 or len(day_rows) != sum(ROUTE_DAY_COUNTS.values()):
            raise ValueError(f"Excluded date {day} is complete or has unexpected opportunities")
        record.update(scheduled_count=len(day_rows), observation_count=len(day_rows) - missing_day,
                      missing_count=missing_day)
        records.append(record)
    return records


def _write_csv(path, records):
    """Write UTF-8 with BOM and CRLF for Excel. Rounded display never feeds bounds."""
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        for row in records:
            writer.writerow({
                key: format(float(value), ".9f").rstrip("0").rstrip(".")
                if isinstance(value, (Fraction, float)) else value
                for key, value in row.items()
            })


def write_statistics(output_dir, train_rows, excluded_rows):
    """Write the training statistics, candidate boxes, and excluded-day counts."""
    output_dir = Path(output_dir)
    groups = _complete_day_groups(train_rows, 10)
    by_route = defaultdict(list)
    for (day, route), values in sorted(groups.items()):
        by_route[route].extend(values)
    summaries = {route: _summarize(by_route[route]) for route in ROUTE_DAY_COUNTS}
    route_records = [{"route_id": route, **summary} for route, summary in summaries.items()]
    excluded = _excluded_days(excluded_rows)
    if len(excluded) != 7 or sum(row["missing_count"] for row in excluded) != 8:
        raise ValueError("Expected seven incomplete dates with eight missing estimates")
    boxes = _candidate_boxes(summaries)
    _write_csv(output_dir / "training_route_statistics.csv", route_records)
    _write_csv(output_dir / "training_daily_route_statistics.csv", _daily_records(groups))
    _write_csv(output_dir / "approach_a_candidate_boxes.csv", boxes)
    _write_csv(output_dir / "excluded_incomplete_days.csv", excluded)


def write_heldout_daily_statistics(output_dir, test_rows):
    """Write test-day descriptive summaries in isolation from candidate calibration."""
    groups = _complete_day_groups(test_rows, 4)
    path = Path(output_dir) / "heldout_daily_route_statistics.csv"
    _write_csv(path, _daily_records(groups))
