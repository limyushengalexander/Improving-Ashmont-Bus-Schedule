"""Independent, read-only checks of the expanded preparation and its source files."""
import csv
import hashlib
import json
import math
import statistics
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
DATA = PROJECT / "Data Dec 6 2026"
OUTPUT = HERE / "review_inputs"
ORIGINAL_SPLIT = DATA / "Scope B Training and Testing"
NOMINAL = PROJECT / "MBTA_All_In_One_Validated_ScopeA_2026-11-22/model/inputs/incoming.csv"
TRAIN = {f"2026-10-{d:02}" for d in (1, 2, 5, 6, 7, 8, 9, 13, 14, 15, 16, 19, 20, 21, 22, 23)}
TEST = {f"2026-10-{d}" for d in (26, 27, 28, 29, 30)}


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as src:
        return list(csv.DictReader(src))


def check(ok, label):
    if not ok:
        raise ValueError(label)


def preserved():
    before = json.loads((HERE / "audit/preserved_before.json").read_text())
    folders = (ORIGINAL_SPLIT, PROJECT / "Scope B Phase 5")
    files = {p.relative_to(PROJECT).as_posix() for f in folders for p in f.rglob("*") if p.is_file()}
    files.update(["Scope B Phase 5.zip", "Data Dec 6 2026/Scope_B_Combined_Arrivals.csv"])
    check(files == set(before), "Original file inventory changed")
    for name, digest in before.items():
        with (PROJECT / name).open("rb") as stream:
            check(hashlib.file_digest(stream, "sha256").hexdigest() == digest, f"Changed source: {name}")
    return len(before)


def key(row):
    return row["service_date"], row["route_id"], int(row["scheduled_sec"])


def q(values, p):
    return statistics.quantiles(values, n=100, method="inclusive")[p - 1]


def verify_arrivals():
    source_rows = read(DATA / "Scope_B_Combined_Arrivals.csv")
    source = {key(r): r for r in source_rows}
    check(len(source_rows) == len(source) == 861, "Dataset C opportunity identities")
    nominal = {(r["route_id"], int(r["arrival_sec"])): r["opportunity_id"] for r in read(NOMINAL)}
    check(len(nominal) == 41, "Nominal slot count")
    splits = {}
    for label, days, n, n_imputed in (("training", TRAIN, 656, 7), ("heldout", TEST, 205, 1)):
        result = read(OUTPUT / f"{label}_arrivals.csv")
        by_slot = {key(r): r for r in result}
        expected = {k for k in source if k[0] in days}
        check(set(by_slot) == expected and len(result) == len(by_slot) == n, f"{label} dates and slots")
        check(Counter((r["service_date"], r["route_id"]) for r in result)
              == {(day, rt): nrt for day in days for rt, nrt in (("22",18),("23",23))}, "Daily route counts")
        counted = 0
        for k, row in by_slot.items():
            raw = source[k]
            missing = not bool(raw["combined_delay_sec"])
            check(int(row["imputed"]) == int(missing), f"Imputation flag {k}")
            check(row["nominal_opportunity_id"] == nominal[k[1:]], f"Nominal identity {k}")
            check(row["trip_id"] == raw["trip_id"], f"Dated trip {k}")
            check(row["observed_delay_sec"] == raw["combined_delay_sec"], f"Original signed delay {k}")
            lo, central, hi = [int(row[f]) for f in ("lower_delay_sec", "delay_sec", "upper_delay_sec")]
            check(lo <= central <= hi, f"Sensitivity ordering {k}")
            check(int(row["estimated_sec"]) == k[2] + central, f"Signed delay arithmetic {k}")
            if missing:
                counted += 1
            else:
                check(lo == central == hi == int(raw["combined_delay_sec"]), f"Observed delay changed {k}")
                check(int(row["estimated_sec"]) == int(raw["combined_arrival_sec"]), f"Observed time changed {k}")
        check(counted == n_imputed, f"{label} missingness")
        original = read(ORIGINAL_SPLIT / f"{label}_arrivals.csv")
        for r in original:
            check(by_slot[key(r)]["delay_sec"] == r["delay_sec"], f"Original {label} assignment")
        splits[label] = by_slot
    return source, splits


def scenario_cells(splits):
    total = 0
    for label, days in (("training",TRAIN),("heldout",TEST)):
        rows = read(OUTPUT / f"historical_{label}_scenarios.csv")
        by_day = {r["service_date"]: r for r in rows}
        wanted = set(days) | ({""} if label == "training" else set())
        check(set(by_day) == wanted and len(rows) == len(wanted), f"{label} historical vector dates")
        cols = {f"R{route}_{h // 3600:02}{h % 3600 // 60:02}{h % 60:02}" for _, route, h in splits[label]}
        check(len(cols) == 41 and all(set(r) == cols | {"scenario_id","service_date"} for r in rows),
              "Scenario column identities")
        if "" in by_day:
            check(by_day[""]["scenario_id"] == "nominal" and all(int(by_day[""][c]) == 0 for c in cols),
                  "Nominal vector")
            total += len(cols)
        for (date, route, seconds), r in splits[label].items():
            clock = f"{seconds // 3600:02}{seconds % 3600 // 60:02}{seconds % 60:02}"
            check(int(by_day[date][f"R{route}_{clock}"]) == int(r["delay_sec"]), f"Vector value: {date}/{route}/{clock}")
            total += 1
    return total


def get_values(train_rows, basis):
    name = {"observed_only": "observed_delay_sec", "central": "delay_sec", "lower": "lower_delay_sec",
            "upper": "upper_delay_sec"}[basis]
    return [int(r[name]) for r in train_rows if r[name] != ""]


def box_values(train, basis):
    route = {rt: get_values([r for k, r in train.items() if k[1] == rt], basis) for rt in ("22", "23")}
    out = {}
    for name, hi_p, lo_p in (("nominal",None,None),("P75",75,None),("P90",90,None),
                               ("P95",95,None),("two_sided_P05_P95",95,5)):
        a, b = [(math.floor(q(values,lo_p)/60) if lo_p else 0,
                 math.ceil(q(values,hi_p)/60) if hi_p else 0) for values in route.values()]
        out[name] = (*a, *b, (1+a[1]-a[0])*(1+b[1]-b[0]))
    return out


def verify_boxes(train):
    rows = read(OUTPUT / "approach_a_calibration.csv")
    count = 0
    for basis in ("observed_only","central","lower","upper"):
        expected = box_values(train,basis)
        actual = {r["candidate_set"]: r for r in rows if r["basis"] == basis}
        check(set(actual) == set(expected), f"Box set for {basis}")
        for name, values in expected.items():
            row = actual[name]
            fields = ("route_22_lower_min","route_22_upper_min","route_23_lower_min","route_23_upper_min","scenario_count")
            check(values == tuple(int(row[f]) for f in fields), f"{basis} {name}: Bounds or count")
            count += 1
    check(count == len(rows), "Duplicate or unknown calibration row")
    return count


def verify_training_stats(train):
    checked_cells = 0
    for filename, daily in (("training_route_statistics.csv",False),("training_daily_statistics.csv",True)):
        rows = read(OUTPUT / filename)
        expected_dates = TRAIN if daily else {""}
        bases = ("observed_only","central") if daily else ("observed_only","central","lower","upper")
        expected_keys = {(basis, date, route) for basis in bases for date in expected_dates for route in ("22","23")}
        check(len(rows) == len(expected_keys) and {(r["basis"],r.get("service_date",""),r["route_id"]) for r in rows}
              == expected_keys, f"{filename}: coverage")
        for r in rows:
            group = [v for (date,route,_),v in train.items()
                     if route == r["route_id"] and (not daily or date == r["service_date"])]
            values = get_values(group,r["basis"])
            n = len(values)
            early = sum(x < 0 for x in values)
            zero = values.count(0)
            late = n - early - zero
            expected = dict(observation_count=n,scheduled_count=len(group),
                            imputed_used=n-sum(v["imputed"]=="0" for v in group),
                            mean_delay_sec=statistics.fmean(values),median_delay_sec=statistics.median(values),
                            sample_sd_delay_sec=statistics.stdev(values),min_delay_sec=min(values),max_delay_sec=max(values),
                            iqr_delay_sec=q(values,75)-q(values,25), early_count=early,on_time_count=zero,late_count=late,
                            early_proportion=early/n,on_time_proportion=zero/n,late_proportion=late/n)
            if not daily:
                expected["measured_or_qualified_count"]=sum(x["imputed"]=="0" for x in group)
            for p in (5,25,75,90,95):
                expected[f"p{p:02}_delay_sec"]=q(values,p)
            for field, value in expected.items():
                check(math.isclose(float(r[field]),value,rel_tol=1e-9,abs_tol=0.000001),
                      f"{filename} {r['basis']} {r.get('service_date','')} {r['route_id']} {field}")
                checked_cells += 1
    return checked_cells


def verify_imputation_inputs(source):
    donors = read(HERE / "evidence/upstream_training_donors.csv")
    masked = read(OUTPUT / "imputation_masked_training_predictions.csv")
    gap_rows = read(OUTPUT / "imputations.csv")
    missing = {k for k,v in source.items() if not v["combined_delay_sec"]}
    check({key(r) for r in gap_rows} == missing and len(gap_rows) == 8, "Gap ledger")
    baselines = set()
    for r in masked:
        route, sched, date = r["route_id"], int(r["scheduled_sec"]), r["masked_training_date"]
        check(date in TRAIN, "A held-out date entered the masking diagnostic")
        actual = int(source[date,route,sched]["combined_delay_sec"])
        check(actual == int(r["observed_delay_sec"]) and int(r["error_sec"]) == int(r["predicted_delay_sec"])-actual,
              f"Masked outcome or signed error: {date} {route} {sched}")
        if r["group"] == "all_training_slots":
            other = [int(v["combined_delay_sec"]) for (d,rt,t),v in source.items()
                     if d in TRAIN and d != date and (rt,t) == (route,sched) and v["combined_delay_sec"]]
            values = [math.floor(q(other,p)+0.5) for p in (25,50,75)]
            check(values == [int(r[f]) for f in ("lower_delay_sec","predicted_delay_sec","upper_delay_sec")],
                  "Masked baseline trained with target day or wrong donor")
            baselines.add((date,route,sched))
    check(len(baselines) == 649, "Missing baseline masking scores")

    for r in gap_rows:
        d,rt,t = key(r)
        slot = {day:int(v["combined_delay_sec"]) for (day,route,sched),v in source.items()
                if (rt,t)==(route,sched) and day in TRAIN and v["combined_delay_sec"]}
        check(set(slot) == set(r["slot_donor_dates"].split("|")), "Slot donor date provenance")
        quartiles = [q(list(slot.values()),p) for p in (25,50,75)]
        check(quartiles == [float(r[f]) for f in ("slot_p25_delay_sec","slot_median_delay_sec","slot_p75_delay_sec")],
              f"Independent donor quartiles {d}/{rt}/{t}")
        selected = [v for v in donors if (v["target_date"],v["route_id"],int(v["scheduled_sec"]))==(d,rt,t)]
        remaining = []
        for v in selected:
            day = v["donor_date"]
            delta = slot[day]
            check(day in TRAIN and source[day,rt,t]["trip_id"] == v["donor_trip_id"],
                  f"Upstream donor membership {v}")
            dur = (t + delta) - int(v["anchor_time_sec"])
            check(dur >= 0 and dur == int(v["remaining_sec"]), "Remaining travel time arithmetic")
            remaining.append(dur)
        check(int(r["upstream_donors"]) == len(remaining), "Upstream donor count")
        method = r["method"]
        if method == "upstream_remaining_median":
            check(len(remaining) >= 5 and r["anchor_qualification"] == "qualified",
                  "Upstream choice qualification")
            shift = int(r["anchor_time_sec"]) - t
            selected_q = [shift+q(remaining,p) for p in (25,50,75)]
        elif method == "same_slot_median_with_anchor_floor":
            selected_q = [max(v,int(r["anchor_time_sec"])-t) for v in quartiles]
        else:
            check(method=="same_slot_median", f"Unknown method {method}")
            selected_q = quartiles
        check([math.floor(v+0.5) for v in selected_q] == [int(r[f]) for f in
              ("lower_delay_sec","central_delay_sec","upper_delay_sec")], f"Final integer-second predictions {d}/{rt}/{t}")
    return len(masked), len(donors)


def test_heldout_invariance(source):
    """Counterfactual only: change held-out endpoint labels in memory and recompute imputations."""
    sys.dont_write_bytecode=True
    from impute import prepare_imputations
    perturbed = [r.copy() for r in source.values()]
    changed = 0
    for r in perturbed:
        if r["service_date"] in TEST and r["combined_arrival_sec"]:
            # Deliberately unrealistic labels make accidental use readily detectable.
            r["combined_arrival_sec"] = str(int(r["combined_arrival_sec"]) + 10000)
            r["combined_delay_sec"] = str(int(r["combined_delay_sec"]) + 10000)
            changed += 1
    check(changed==204, "Counterfactual held-out observation count")
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        prepare_imputations(perturbed,out,HERE/"evidence")
        for name in ("imputations.csv","imputation_masked_training_predictions.csv","imputation_validation.csv"):
            check((out/name).read_bytes()==(OUTPUT/name).read_bytes(), f"Held-out label leakage: {name}")
    return changed


def main():
    files = preserved()
    source, splits = verify_arrivals()
    matrices = scenario_cells(splits)
    boxes = verify_boxes(splits["training"])
    stats = verify_training_stats(splits["training"])
    masked, donors = verify_imputation_inputs(source)
    changed = test_heldout_invariance(source)
    print(f"{files} protected files byte-identical; {len(source)} dated slots; {matrices} scenario cells; "
          f"{boxes} boxes; {stats} statistics cells; {masked} training masking records; "
          f"{donors} training duration records; all imputation outputs invariant to {changed} perturbed held-out labels")


if __name__ == "__main__":
    main()
