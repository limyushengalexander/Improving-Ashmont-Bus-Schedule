"""Build the 16/5 supplementary data review from Dataset C and qualified upstream evidence."""
import argparse
import csv
import hashlib
import json
import shutil
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "Data Dec 6 2026"
COMPLETE = DATA / "Scope B Training and Testing"
sys.path.insert(0, str(COMPLETE))
from prepare import checked_observation, clock, read_csv, require, write_csv, write_scenarios
from nominal_identity import verify_nominal_identities
from training_statistics import _candidate_boxes, _summarize, _write_csv
from impute import prepare_imputations


TRAIN = tuple(f"2026-10-{d:02}" for d in (1, 2, 5, 6, 7, 8, 9, 13, 14, 15, 16, 19, 20, 21, 22, 23))
TEST = tuple(f"2026-10-{d:02}" for d in (26, 27, 28, 29, 30))
ROUTE_COUNTS = {"22": 18, "23": 23}
DELAY_FIELDS = {"observed_only": "observed_delay_sec", "central": "delay_sec",
                "lower": "lower_delay_sec", "upper": "upper_delay_sec"}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def map_arrivals(raw, identities, fills):
    rows = []
    for r in raw:
        key = r["service_date"], r["route_id"], int(r["scheduled_sec"])
        row = checked_observation(r, identities[key])
        available = row["delay_sec"] is not None
        require(available == (key not in fills), f"Unexpected imputation for {key}")
        row["observed_delay_sec"] = row["delay_sec"]
        row["observed_arrival_sec"] = row["estimated_sec"]
        row["imputed"] = int(not available)
        if available:
            row.update(lower_delay_sec=row["delay_sec"], upper_delay_sec=row["delay_sec"],
                       estimate_method=row["combined_source"])
        else:
            proposal = fills[key]
            lower, central, upper = (proposal[f"{name}_delay_sec"] for name in ("lower", "central", "upper"))
            require(all(isinstance(v, int) for v in (lower, central, upper)) and lower <= central <= upper,
                    f"Invalid sensitivity range for {key}")
            estimated = row["scheduled_sec"] + central
            row.update(delay_sec=central, lower_delay_sec=lower, upper_delay_sec=upper,
                       estimated_sec=estimated, estimated_time=clock(estimated), estimate_method=proposal["method"])
        rows.append(row)
    require(len(rows) == 861 and len(fills) == sum(r["imputed"] for r in rows) == 8, "October totals")
    require(set(TRAIN).isdisjoint(TEST) and max(TRAIN) < min(TEST), "Split must be chronological")
    require({r["service_date"] for r in rows} == set(TRAIN + TEST), "Unexpected dates")
    return sorted(rows, key=lambda r: (r["service_date"], r["opportunity_index"]))


def check_original_assignment(records, dates, original_filename):
    lookup = {(r["service_date"], r["opportunity_index"]): r for r in records}
    original = read_csv(COMPLETE / original_filename)
    require({r["service_date"] for r in original} <= set(dates), "Original date moved between samples")
    for ref in original:
        row = lookup[ref["service_date"], int(ref["opportunity_index"])]
        require(not row["imputed"] and all(str(row[k]) == ref[k] for k in ref),
                f"Changed original record {ref['nominal_opportunity_id']} on {ref['service_date']}")
    return len(original)


def summarize_training(stage, train):
    route_stats, daily_stats, boxes = [], [], []
    for basis, field in DELAY_FIELDS.items():
        route_summaries = {}
        for route in ROUTE_COUNTS:
            group = [r for r in train if r["route_id"] == route]
            values = [r[field] for r in group if r[field] is not None]
            summary = _summarize(values)
            route_summaries[route] = summary
            route_stats.append(dict(basis=basis, route_id=route, scheduled_count=len(group),
                                    measured_or_qualified_count=sum(1-r["imputed"] for r in group),
                                    imputed_used=len(values)-sum(1-r["imputed"] for r in group), **summary))
            if basis in ("observed_only", "central"):
                for day in TRAIN:
                    day_rows = [r for r in group if r["service_date"] == day]
                    day_values = [r[field] for r in day_rows if r[field] is not None]
                    daily_stats.append(dict(basis=basis, service_date=day, route_id=route,
                                            scheduled_count=len(day_rows),
                                            imputed_used=sum(r["imputed"] for r in day_rows) if basis=="central" else 0,
                                            **_summarize(day_values)))
        boxes.extend(dict(basis=basis, **b) for b in _candidate_boxes(route_summaries))
    _write_csv(stage / "training_route_statistics.csv", route_stats)
    _write_csv(stage / "training_daily_statistics.csv", daily_stats)
    _write_csv(stage / "approach_a_calibration.csv", boxes)


def build(stage, evidence_dir):
    raw_path = DATA / "Scope_B_Combined_Arrivals.csv"
    source_hash = digest(raw_path)
    reference_manifest = json.loads((COMPLETE / "freeze_manifest.json").read_text())
    require(source_hash == reference_manifest["dataset_c_sha256"], "Dataset C differs from original freeze")
    raw = read_csv(raw_path)
    fills = prepare_imputations(raw, stage, evidence_dir)
    identities = verify_nominal_identities(DATA, raw)
    all_rows = map_arrivals(raw, identities, fills)
    sample_counts = []
    preserved = {}
    fields = list(all_rows[0])
    for name, dates, missing_count in (("training", TRAIN, 7), ("heldout", TEST, 1)):
        sample = [r for r in all_rows if r["service_date"] in dates]
        require(len(sample) == 41*len(dates) and sum(r["imputed"] for r in sample) == missing_count,
                f"Wrong sample sizes: {name}")
        for day in dates:
            day_rows = [r for r in sample if r["service_date"] == day]
            require(Counter(r["route_id"] for r in day_rows) == ROUTE_COUNTS
                    and [r["opportunity_index"] for r in day_rows] == list(range(1,42)), f"Slots on {day}")
            counts = Counter(r["combined_source"] for r in day_rows)
            sample_counts.append(dict(sample=name, service_date=day, monthly=counts["monthly"],
                                      qualified_lamp=counts["lamp_proxy_only"], imputed=counts["missing"],
                                      available=len(day_rows)-counts["missing"], total=len(day_rows)))
        filename = f"{name}_arrivals.csv"
        preserved[name] = check_original_assignment(sample, dates, filename)
        write_csv(stage / filename, fields, sample)
        write_scenarios(stage / f"historical_{name}_scenarios.csv", sample, dates, name=="training")
        if name == "training":
            summarize_training(stage, sample)
    require(preserved == {"training":410, "heldout":164}, "Original complete-day totals")
    _write_csv(stage / "date_allocations.csv", sample_counts)
    manifest = dict(status="prepared_for_review", training_dates=TRAIN, heldout_dates=TEST,
                    observed_training=649, imputed_training=7, observed_heldout=204, imputed_heldout=1,
                    approach_b_training_scenarios=17, heldout_scenarios=5,
                    original_complete_day_rows_preserved=preserved, dataset_c_sha256=source_hash,
                    upstream_evidence_sha256={p.name:digest(p) for p in sorted(evidence_dir.glob("*.csv"))},
                    outputs_sha256={p.name:digest(p) for p in sorted(stage.glob("*.csv"))})
    (stage / "review_manifest.json").write_bytes((json.dumps(manifest, indent=2)+"\n").encode())
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=HERE / "review_inputs")
    parser.add_argument("--evidence-dir", type=Path, default=HERE / "evidence")
    parser.add_argument("--verify", action="store_true", help="Regenerate in temp and compare the review files")
    args = parser.parse_args()
    dest = args.output_dir.resolve()
    evidence = args.evidence_dir.resolve()
    if not evidence.is_dir():
        parser.error(f"Missing upstream evidence directory: {evidence}")
    with TemporaryDirectory() as tmp:
        stage = Path(tmp)
        manifest = build(stage, evidence)
        files = sorted(stage.iterdir(), key=lambda p: (p.suffix == ".json", p.name))
        for p in files:
            target = dest / p.name
            if target.exists():
                require(digest(target) == digest(p), f"Existing review differs: {target}. Use a new output directory.")
            elif args.verify:
                raise FileNotFoundError(target)
        if not args.verify:
            dest.mkdir(parents=True, exist_ok=True)
            for p in files:
                target = dest / p.name
                if not target.exists():
                    with p.open("rb") as src, target.open("xb") as dst:
                        shutil.copyfileobj(src, dst)
    print(f"Verified 861 slots, 574 original complete-day records and {len(manifest['outputs_sha256'])} CSVs.")


if __name__ == "__main__":
    main()
