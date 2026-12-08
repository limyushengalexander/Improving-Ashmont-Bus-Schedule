"""Evaluate fixed schedules only; no timetable search, model fitting or calibration."""
import json
import platform
from datetime import datetime, timezone

import numpy as np

from scenario_inputs import (
    HERE, ROOT, MODEL, SHIFT_COLS, SHIFT_TIMES, PRIMARY, TEST, SHORT_SEC, TRACKED,
    read_rows, write_rows, check, sha256, read_frozen, load_scenarios,
)


def replay(shift, outgoing, adjustable, ready):
    dep = np.array([int(r["departure_sec"]) for r in outgoing])
    dep[adjustable] += 60 * np.asarray(shift, dtype=int)
    check(np.all(np.diff(dep) > 0), "Changed departure order")
    index = np.searchsorted(dep, ready, side="left")
    check(np.all(index < len(dep)), "Stranded transfer")
    waits = dep[index] - ready
    check(np.all(waits >= 0) and np.all((index == 0) | (dep[np.maximum(index - 1,0)] < ready)),
          "Earliest-catchable verification failed")
    return dep, index, waits


def minutes(seconds, n=1):
    return round(int(seconds) / (60 * n), 9)


def main():
    started = datetime.now(timezone.utc)
    shifts, evidence = read_frozen()  # Both timetable freezes must pass before any held-out data is read.
    incoming = read_rows(MODEL / "incoming.csv")
    outgoing = sorted(read_rows(MODEL / "outgoing.csv"), key=lambda r: int(r["departure_sec"]))
    adjustable = [j for j,r in enumerate(outgoing) if int(r["is_adjustable"])]
    params = {r["parameter"]:int(r["value"]) for r in read_rows(MODEL / "model_parameters.csv")}
    allowance = params["transfer_allowance_seconds"]
    check((len(incoming),len(outgoing),len(adjustable),allowance) == (41,37,6,180), "Schedule dimensions")
    check([outgoing[j]["departure_time"][:5].replace(":","") for j in adjustable] == list(SHIFT_TIMES), "Shift order")
    patterns, groups, origins, detail = load_scenarios(incoming)
    names = list(patterns)
    index = {k:i for i,k in enumerate(names)}
    delays = np.stack(list(patterns.values()))
    scheduled = np.array([int(r["arrival_sec"]) for r in incoming])
    ready = delays + scheduled + allowance
    membership = [dict(evaluation_set=g, scenario=name, scenario_type=origins[name])
                  for g, members in groups.items() for name in members]
    scen_rows, summary, individual, catalog = [], [], [], []
    totals = {}
    data = {v:replay(v, outgoing, adjustable, ready) for v in set(shifts.values())}
    published_wait = data[shifts["published"]][2]
    for key, shift in shifts.items():
        dep, assigned, wait = data[shift]
        nominal_choice = assigned[index["nominal"]]
        total, maximum = wait.sum(axis=1), wait.max(axis=1)
        missed = (assigned > nominal_choice).sum(axis=1)
        short = (wait <= SHORT_SEC).sum(axis=1)
        shorter, longer = (wait < published_wait).sum(axis=1), (wait > published_wait).sum(axis=1)
        for j,name in enumerate(names):
            scen_rows.append(dict(timetable=key, scenario=name, scenario_type=origins[name], opportunities=41,
                total_wait_sec=int(total[j]), mean_wait_min=minutes(total[j], 41),
                max_individual_wait_sec=int(maximum[j]), missed_own_nominal=int(missed[j]),
                short_wait_le_10_min=int(short[j]), shorter_vs_published=int(shorter[j]),
                longer_vs_published=int(longer[j]), unchanged_vs_published=int(41-shorter[j]-longer[j])))
        for group, members in groups.items():
            ix = np.array([index[name] for name in members])
            n = len(ix) * 41
            worst = total[ix].max()
            totals[key,group] = int(worst)
            summary.append(dict(timetable=key, evaluation_set=group, scenarios=len(ix), opportunities=n,
                total_wait_sec=int(total[ix].sum()), mean_wait_min=minutes(total[ix].sum(), n),
                worst_scenario_mean_min=minutes(worst, 41),
                worst_scenarios="|".join(name for name,j in zip(members,ix) if total[j] == worst),
                max_individual_wait_min=minutes(maximum[ix].max()), missed_own_nominal=int(missed[ix].sum()),
                short_wait_le_10_min=int(short[ix].sum()), shorter_vs_published=int(shorter[ix].sum()),
                longer_vs_published=int(longer[ix].sum()), unchanged_vs_published=int(n-shorter[ix].sum()-longer[ix].sum())))
        for day in TEST:
            t = index[day]
            for i,inc in enumerate(incoming):
                row = detail[day,i]
                boarded = assigned[t,i]
                individual.append(dict(timetable=key, service_date=day, opportunity_index=i+1,
                    nominal_opportunity_id=inc["opportunity_id"], incoming_trip_id=row["trip_id"], route_id=inc["route_id"],
                    scheduled_arrival_sec=int(scheduled[i]), estimated_arrival_sec=int(row["estimated_sec"]),
                    incoming_delay_sec=int(delays[t,i]), dataset_c_source=row["combined_source"], imputed=int(row["imputed"]),
                    confidence_flag=row["confidence_flag"],
                    estimate_method=row["estimate_method"], ready_sec=int(ready[t,i]),
                    nominal_boarding_trip_id=outgoing[nominal_choice[i]]["trip_id"],
                    boarded_215_trip_id=outgoing[boarded]["trip_id"], boarded_departure_sec=int(dep[boarded]),
                    wait_sec=int(wait[t,i]), missed_own_nominal=int(boarded > nominal_choice[i]),
                    short_wait_le_10_min=int(wait[t,i] <= SHORT_SEC),
                    wait_change_vs_published_sec=int(wait[t,i] - published_wait[t,i])))
        fit = key if key in ("published","scope_a") else key.split("_")[0]
        method = "heuristic" if "heuristic" in key else "published" if key == "published" else "optimized"
        source = ("October 15 GTFS" if fit == "published" else "both nominal freezes" if fit == "scope_a"
                  else f"{fit} replay/summary.json" if method == "heuristic" else f"{fit} freeze/frozen_timetables.csv")
        catalog.append(dict(timetable=key, fit=fit, method=method, phase5_source=source, **dict(zip(SHIFT_COLS,shift)),
            changed_departures=sum(s != 0 for s in shift), total_movement_min=sum(map(abs,shift))))
    check(totals["published","nominal"] == 33240 and totals["scope_a","nominal"] == 30660, "Published/Scope A control")
    benchmarks = []
    for (fit,case), (key,heuristic,target,heuristic_target) in evidence.items():
        group = "nominal" if case == "nominal" else f"{fit}_{case}"
        check(totals[key,group] == target and totals[heuristic,group] == heuristic_target,
              f"Own-set validation failed for {fit} {case}")
        benchmarks.append(dict(fit=fit, experiment=case, evaluation_set=group, scenarios=len(groups[group]),
            optimizer=key, heuristic=heuristic, optimized_worst_mean_min=minutes(target,41),
            heuristic_worst_mean_min=minutes(heuristic_target,41), heuristic_excess_mean_min=minutes(heuristic_target-target,41),
            optimized_worst_total_sec=target, heuristic_worst_total_sec=heuristic_target))
    metrics = {(r["timetable"],r["evaluation_set"]):r for r in summary}
    common = []
    for key in shifts:
        test4, test5 = metrics[key,"complete_test_4"], metrics[key,"full_test_5"]
        common.append(dict(timetable=key, nominal_mean_wait_min=metrics[key,"nominal"]["mean_wait_min"],
            nominal_price_vs_scope_a_min=minutes(totals[key,"nominal"]-totals["scope_a","nominal"],41),
            common_expanded_P95_worst_mean_min=metrics[key,"expanded_P95"]["worst_scenario_mean_min"],
            P95_worst_mean_reduction_vs_scope_a_min=minutes(totals["scope_a","expanded_P95"]-totals[key,"expanded_P95"],41),
            original_10_train_worst_daily_mean_min=metrics[key,"original_training_days"]["worst_scenario_mean_min"],
            expanded_16_train_worst_daily_mean_min=metrics[key,"expanded_training_days"]["worst_scenario_mean_min"],
            test4_mean_min=test4["mean_wait_min"], test4_worst_daily_mean_min=test4["worst_scenario_mean_min"],
            test4_max_individual_min=test4["max_individual_wait_min"], test5_mean_min=test5["mean_wait_min"],
            test5_worst_daily_mean_min=test5["worst_scenario_mean_min"], test5_max_individual_min=test5["max_individual_wait_min"],
            changed_departures=sum(s != 0 for s in shifts[key]), total_movement_min=sum(map(abs,shifts[key]))))
    main_rows = {r["timetable"]:r for r in common}
    check(all(sha256(ROOT / p) == h for p,h in TRACKED.items()), "Evaluation input changed during replay")
    write_rows("scenario_membership", membership)
    write_rows("timetables", catalog)
    write_rows("all_fixed_timetables", common)
    write_rows("main_comparison", [main_rows[k] for k in PRIMARY])
    write_rows("scenario_scores", scen_rows)
    write_rows("set_scores", summary)
    write_rows("heldout_by_day", [r for r in scen_rows if r["scenario_type"] == "heldout"])
    write_rows("heldout_connections", individual)
    write_rows("matched_heuristic_benchmarks", benchmarks)
    manifest = {"input_sha256":TRACKED, "output_sha256":{p.name:sha256(p) for p in sorted((HERE/"tables").glob("*.csv"))},
                "timetable_labels":len(shifts), "distinct_shift_vectors":len(data), "distinct_scenarios":len(names),
                "eligible_departures":len(outgoing), "opportunities_per_scenario":41,
                "earliest_connections_per_distinct_vector":len(names)*41,
                "training_and_heuristic_pairs_reproduced":len(benchmarks), "short_wait_threshold_sec_inclusive":SHORT_SEC}
    manifest["run_utc"] = {"start": started.isoformat(), "end": datetime.now(timezone.utc).isoformat()}
    manifest["software"] = {"python": platform.python_version(), "numpy": np.__version__}
    manifest["evaluator_sha256"] = {p: sha256(HERE / p) for p in ("evaluate.py", "scenario_inputs.py")}
    (HERE / "evaluation_manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    print(f"Verified {len(shifts)} fixed timetable labels on {len(names)} distinct scenarios.")


if __name__ == "__main__":
    main()


