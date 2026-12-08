"""Freeze the reviewed central 16/5 inputs and independently reconstruct the adopted boxes."""
import csv
import hashlib
import io
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from uuid import uuid4

HERE = Path(__file__).resolve().parent
REVIEW = HERE.parent / "Scope B Expanded 16-5" / "review_inputs"
TARGET = HERE / "inputs"
TRAIN = [f"2026-10-{d:02}" for d in (1, 2, 5, 6, 7, 8, 9, 13, 14, 15, 16, 19, 20, 21, 22, 23)]
TEST = [f"2026-10-{d}" for d in (26, 27, 28, 29, 30)]


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def csv_content(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_freeze(target, files):
    if target.exists():
        for name, data in files.items():
            require((target / name).read_bytes() == data, f"Changed frozen file: {name}")
        return
    # A normal sibling directory inherits the project owner's Windows permissions.
    stage = target.with_name("." + target.name + "-" + uuid4().hex)
    stage.mkdir()
    try:
        for name, data in files.items():
            (stage / name).write_bytes(data)
        stage.rename(target)
    finally:
        if stage.exists():
            for name in files:
                (stage / name).unlink(missing_ok=True)
            stage.rmdir()


def percentile(values, percent):
    values = sorted(values)
    quotient, remainder = divmod((len(values) - 1) * percent, 100)
    return (values[quotient] * (100 - remainder) + values[quotient + 1] * remainder) / 100


def main():
    review = json.loads((REVIEW / "review_manifest.json").read_text(encoding="utf-8-sig"))
    for folder, mapping in [(REVIEW, review["outputs_sha256"]),
                            (REVIEW.parent / "evidence", review["upstream_evidence_sha256"])]:
        for name, checksum in mapping.items():
            require(sha((folder / name).read_bytes()) == checksum, name)
    output = {}
    calibration = defaultdict(list)
    flags = []
    for sample, dates, fill_count in (("training", TRAIN, 7), ("heldout", TEST, 1)):
        arrivals = csv_rows(REVIEW / f"{sample}_arrivals.csv")
        matrix_name = f"historical_{sample}_scenarios.csv"
        matrix = csv_rows(REVIEW / matrix_name)
        require(review[f"{sample}_dates"] == dates, sample)
        require(len(arrivals) == 41 * len(dates) and sum(int(r["imputed"]) for r in arrivals) == fill_count, sample)
        slots = [key for key in matrix[0] if key not in ("scenario_id", "service_date")]
        require(len(slots) == len(set(slots)) == 41, "Matrix width")
        if sample == "training":
            nominal, *matrix = matrix
            require(nominal["scenario_id"] == "nominal" and all(int(nominal[k]) == 0 for k in slots), "Nominal")
        require([r["service_date"] for r in matrix] == dates, "Dates")
        for scenario in matrix:
            date = scenario["service_date"]
            day = sorted((r for r in arrivals if r["service_date"] == date), key=lambda r: int(r["opportunity_index"]))
            require(Counter(r["route_id"] for r in day) == {"22": 18, "23": 23}, date)
            require([int(r["opportunity_index"]) for r in day] == list(range(1, 42)), date)
            for row, slot in zip(day, slots):
                delay = int(row["delay_sec"])
                require(slot == "R" + row["route_id"] + "_" + row["scheduled_time"].replace(":", "") and
                        int(scenario[slot]) == delay == int(row["estimated_sec"]) - int(row["scheduled_sec"]), (date, slot))
                row.pop("lower_delay_sec")
                row.pop("upper_delay_sec")
                row["confidence_flag"] = ""
                if row["imputed"] == "1":
                    row["confidence_flag"] = "imputed"
                    if date == "2026-10-07" and slot == "R22_181200":
                        require(delay == 525 and row["estimated_time"] == "18:20:45", "October 7 value")
                        row["confidence_flag"] = "low_confidence_vehicle_ambiguity"
                    if date == "2026-10-27":
                        require(slot == "R23_181900" and delay == 1838, "October 27 value")
                        row["confidence_flag"] = "origin_only_completion_unconfirmed"
                    flags.append({"split": sample, **{k: row[k] for k in (
                        "service_date","route_id","trip_id","scheduled_time","estimated_time","delay_sec",
                        "estimate_method","confidence_flag")}})
                else:
                    require(delay == int(row["observed_delay_sec"]), (date, slot))
                    if sample == "training":
                        calibration[row["route_id"]].append(delay)
        output[f"{sample}_arrivals.csv"] = csv_content(arrivals)
        output[matrix_name] = (REVIEW / matrix_name).read_bytes()
    require(len(flags) == 8 and sum(r["confidence_flag"].startswith("low_confidence") for r in flags) == 1, "Flags")
    require(sum(map(len, calibration.values())) == 649, "Calibration sample")
    output["imputation_flags.csv"] = csv_content(flags)
    boxes = [r for r in csv_rows(REVIEW / "approach_a_calibration.csv") if r.pop("basis") == "observed_only"]
    require([int(r["scenario_count"]) for r in boxes] == [1,120,256,361,644], "Approved box counts")
    for r in boxes:
        size = 1
        for route, values in calibration.items():
            name = r["candidate_set"]
            low = math.floor(percentile(values, 5) / 60) if name.startswith("two_sided") else 0
            high = 0 if name == "nominal" else math.ceil(percentile(values, int(name[-2:])) / 60)
            require((low, high) == (int(r[f"route_{route}_lower_min"]), int(r[f"route_{route}_upper_min"])), name)
            size *= high - low + 1
        require(size == int(r["scenario_count"]), name)
    output["approach_a_candidate_boxes.csv"] = csv_content(boxes)
    manifest = dict(training_dates=TRAIN, heldout_dates=TEST, historical_training_including_nominal=17,
                    approach_a_observed_training_by_route={k:len(v) for k,v in sorted(calibration.items())},
                    review_manifest_sha256=sha((REVIEW / "review_manifest.json").read_bytes()),
                    protected_files_manifest_sha256=sha((REVIEW.parent / "audit/preserved_before.json").read_bytes()),
                    csv_sha256={name:sha(data) for name,data in sorted(output.items())})
    output["freeze_manifest.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
    write_freeze(TARGET, output)
    print("Frozen central 16/5 inputs. Calibration N=649. Boxes 1/120/256/361/644. B=17.")


if __name__ == "__main__":
    main()
