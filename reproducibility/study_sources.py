"""Export October study-trip records, or verify the published extracts in a temporary copy."""
import argparse
import csv
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import pyarrow as pa
import pyarrow.dataset as ds
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "Data Dec 6 2026"
EXTRACT = DATA / "study_extracts"
LAMP_ARCHIVE = "LAMP_ALL_Bus_Events.parquet"
MONTHLY_ARCHIVE = "MBTA_Bus_Arrival_Departure_Times_2026.zip"
LAMP_FILE = "lamp_study_trips.parquet"
MONTHLY_FILE = "monthly_study_trips.zip"
LAMP_FIELDS = [
    "service_date", "route_id", "direction_id", "trip_id", "trip_id_gtfs", "vehicle_label",
    "stop_id", "gtfs_stop_sequence", "stop_sequence", "stop_arrival_seconds",
    "stop_departure_seconds", "plan_stop_departure_sam", "tm_actual_arrival_time_sam",
    "tm_actual_departure_time_sam", "waiver_remark", "is_full_trip", "schedule_joined",
    "gtfs_departure_dt", "gtfs_arrival_dt",
]
GTFS_DAYS = ("01", "02", "07", "09", "12", "14", "20", "23", "27")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def export(destination):
    destination.mkdir(parents=True, exist_ok=True)
    if any((destination / name).exists() for name in (LAMP_FILE, MONTHLY_FILE, "manifest.json")):
        raise FileExistsError("Choose an empty output location to regenerate the extracts.")
    with (DATA / "Scope_B_Combined_Arrivals.csv").open(encoding="utf-8-sig", newline="") as f:
        slots = list(csv.DictReader(f))
    monthly_keys = {(r["service_date"], r["route_id"], r["monthly_half_trip_id"]) for r in slots}
    lamp_keys = {(date.fromisoformat(r["service_date"]), r["route_id"], r["trip_id"]) for r in slots}
    if len(monthly_keys) != 861 or len(lamp_keys) != 861:
        raise ValueError("Expected 861 distinct dated trips in each source.")
    month_count = 0
    with ZipFile(DATA / MONTHLY_ARCHIVE) as full, ZipFile(destination / MONTHLY_FILE, "w") as small:
        member, = [m for m in full.namelist() if m.endswith("2026-10.csv")]
        zi = ZipInfo("study-trips-2026-10.csv", date_time=(2026,12,7,0,0,0))
        zi.compress_type = ZIP_DEFLATED
        with full.open(member) as raw_in, small.open(zi, "w") as raw_out:
            with io.TextIOWrapper(raw_in, encoding="utf-8-sig", newline="") as src, io.TextIOWrapper(
                    raw_out, encoding="utf-8", newline="") as dst:
                reader = csv.DictReader(src)
                writer = csv.DictWriter(dst, fieldnames=reader.fieldnames, lineterminator="\n")
                writer.writeheader()
                for row in reader:
                    if row["direction_id"] == "Outbound" and (
                        row["service_date"], row["route_id"], row["half_trip_id"]) in monthly_keys:
                        writer.writerow(row)
                        month_count += 1
    source = ds.dataset(DATA / LAMP_ARCHIVE, format="parquet")
    dates = sorted({k[0] for k in lamp_keys})
    trips = sorted({k[2] for k in lamp_keys})
    predicate = (ds.field("service_date").isin(dates) & ds.field("route_id").isin(["22", "23"])
                 & (ds.field("direction_id") == 0)
                 & (ds.field("trip_id").isin(trips) | ds.field("trip_id_gtfs").isin(trips)))
    scanner = source.scanner(columns=LAMP_FIELDS, filter=predicate, batch_size=32768,
                             use_threads=False, batch_readahead=1, fragment_readahead=1)
    lamp_count = 0
    with pq.ParquetWriter(destination / LAMP_FILE, scanner.projected_schema, compression="zstd") as writer:
        for batch in scanner.to_batches():
            keys = [batch.column(field).to_pylist() for field in ("service_date","route_id","trip_id","trip_id_gtfs")]
            mask = [((day,route,trip) in lamp_keys or (day,route,gtfs) in lamp_keys)
                    for day,route,trip,gtfs in zip(*keys)]
            if any(mask):
                selected = batch.filter(pa.array(mask))
                writer.write_batch(selected)
                lamp_count += selected.num_rows
    manifest = {
        "selection": "861 dated Route 22/23 study trips from Dataset C, all stops, outbound direction.",
        "study_slots": len(slots), "service_days": len(dates), "monthly_timepoint_rows": month_count,
        "lamp_stop_rows": lamp_count, "lamp_columns": LAMP_FIELDS, "pyarrow": pa.__version__,
        "source_sizes_bytes": {n:(DATA/n).stat().st_size for n in (LAMP_ARCHIVE,MONTHLY_ARCHIVE)},
        "dataset_c_sha256": digest(DATA / "Scope_B_Combined_Arrivals.csv"),
        "extract_sha256": {n:digest(destination / n) for n in (LAMP_FILE,MONTHLY_FILE)},
    }
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")
    print(f"Packaged {month_count:,} monthly time points and {lamp_count:,} LAMP stop events.")


def link_or_copy(source, target):
    try:
        os.link(source, target)
    except OSError:
        shutil.copyfile(source, target)


def verify():
    manifest = json.loads((EXTRACT / "manifest.json").read_text(encoding="utf-8"))
    for name, checksum in manifest["extract_sha256"].items():
        if digest(EXTRACT / name) != checksum:
            raise ValueError(f"Changed extract: {name}")
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        data = work / "data"
        data.mkdir()
        for suffix in GTFS_DAYS:
            name = f"202610{suffix}.zip"
            source = (ROOT / name) if suffix == "14" else DATA / name
            link_or_copy(source, data / name)
        for name in ("LAMP_ALL_Ashmont_October_2026.parquet","Scope_B_Combined_Arrivals.csv"):
            link_or_copy(DATA / name, data / name)
        shutil.copytree(DATA / "Scope B Training and Testing", data / "Scope B Training and Testing")
        link_or_copy(EXTRACT / LAMP_FILE, data / LAMP_ARCHIVE)
        link_or_copy(EXTRACT / MONTHLY_FILE, data / MONTHLY_ARCHIVE)
        environment = dict(os.environ)
        environment["PYTHONPATH"] = os.pathsep.join([str(DATA), environment.get("PYTHONPATH","")])
        validation = work / "validation"
        upstream = work / "upstream"
        for script, folder, original in (
                (DATA/"validate_scope_b.py", validation, DATA),
                (ROOT/"Scope B Expanded 16-5/upstream.py", upstream, ROOT/"Scope B Expanded 16-5/evidence")):
            subprocess.run([sys.executable, "-B", str(script), "--data-dir", str(data),
                            "--output-dir", str(folder)], check=True, env=environment)
            csvs = sorted(folder.glob("*.csv"))
            pattern = "Scope_B_*.csv" if original == DATA else "upstream_*.csv"
            expected = {p.name for p in original.glob(pattern)}
            if {p.name for p in csvs} != expected:
                raise ValueError(f"{script.name}: expected {sorted(expected)}, generated {[p.name for p in csvs]}")
            for p in csvs:
                if digest(p) != digest(original / p.name):
                    raise ValueError(f"Regenerated data differ: {p.name}")
            print(f"{len(csvs)} {script.stem} CSVs match the archived results byte for byte.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("export","verify"))
    parser.add_argument("--output", type=Path, default=EXTRACT, help="New directory for export")
    args = parser.parse_args()
    if args.mode == "export":
        export(args.output)
    else:
        verify()
