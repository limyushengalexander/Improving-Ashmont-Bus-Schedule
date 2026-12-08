"""Rerun the preserved Scope A enumeration in a fresh directory (requires NumPy and pandas)."""
import argparse
import csv
import json
import sys
import tempfile
import time
from contextlib import redirect_stdout
from pathlib import Path


PHASE = Path(__file__).resolve().parent
MODEL = PHASE.parent / "MBTA_All_In_One_Validated_ScopeA_2026-11-22/model"
TABLES = (
    "first_departure_shift_distribution.csv", "optimized_connections.csv", "optimized_outgoing.csv",
    "per_opportunity_changes.csv", "recommended_departure_shifts.csv",
)


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, help="A new or empty directory. Default: a new temporary directory.")
    args = parser.parse_args()
    target = args.output_dir.resolve() if args.output_dir else Path(tempfile.mkdtemp(prefix="ashmont-nominal-"))
    if target == MODEL.parent or target.is_relative_to(MODEL.parent):
        parser.error("Choose an output directory outside the preserved Scope A package.")
    if target.exists() and (not target.is_dir() or any(target.iterdir())):
        parser.error(f"Choose a new or empty output directory: {target}")
    target.mkdir(exist_ok=True, parents=True)

    # Prevent Python from creating __pycache__ in the preserved package.
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(MODEL / "src"))
    import reference_enumeration as legacy

    legacy.OUT = target
    start = time.perf_counter()
    with (target / "stdout.log").open("w", encoding="utf-8") as log, redirect_stdout(log):
        result = legacy.run()
    elapsed = time.perf_counter() - start
    archive = MODEL / "results"
    json_match = (json.loads((target / "enumeration_results.json").read_bytes()) == result
                  == json.loads((archive / "enumeration_results.json").read_bytes()))
    table_matches = {name: rows(target / name) == rows(archive / name) for name in TABLES}
    if not json_match or not all(table_matches.values()):
        raise ValueError("Regenerated results differ from the archive. Inspect the output directory.")

    departures = [int(r["actual_departure_sec"]) for r in rows(target / "optimized_outgoing.csv")]
    connections = rows(target / "optimized_connections.csv")
    if len(departures) != 37 or len(connections) != 41:
        raise ValueError("Unexpected nominal departure or opportunity count")
    for r in connections:
        ready = int(r["ready_sec"])
        earliest = min(d for d in departures if d >= ready)
        if earliest != int(r["caught_departure_sec"]) or earliest - ready != int(r["platform_wait_sec"]):
            raise ValueError(f"Earliest catch differs on {r['opportunity_id']}")
    audit = {
        "source": "Archived reference_enumeration.py run unchanged with a redirected OUT path",
        "python_version": sys.version, "enumeration_seconds": elapsed,
        "optimum_total_wait_sec": result["best"]["total_platform_wait_sec"],
        "optimum_mean_wait_min": result["best"]["mean_platform_wait_min"],
        "feasible_count": result["num_feasible_joint_shift_combinations"],
        "optimum_count": result["num_optimal_joint_shift_combinations"],
        "selected_shifts_min": result["best_shift_vector_min"], "eligible_departures_scanned": len(departures),
        "earliest_connections_verified": len(connections),
        "equality_connections": sum(int(r["platform_wait_sec"]) == 0 for r in connections),
        "semantic_json_match_to_archive": json_match, "cell_matches_to_archive": table_matches,
    }
    (target / "audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(f"Verified the archived nominal enumeration. Output: {target}")


if __name__ == "__main__":
    main()
