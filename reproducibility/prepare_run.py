"""Prepare a new experiment directory from the published inputs and technical-edition programs."""

import argparse
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
EDITION = Path("Technical Edition")
SCOPE_A = Path("MBTA_All_In_One_Validated_ScopeA_2026-11-22")
ORIGINAL = Path("Scope B Phase 5")
EXPANDED = Path("Scope B Expanded Primary")
TRAINING = Path("Data Dec 6 2026") / "Scope B Training and Testing"


def prepare_run(destination):
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(f"Choose a new run directory: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent, prefix=".ashmont-run-") as temporary:
        run = Path(temporary) / "run"

        def copy(source, target=None):
            output = run / (target if target is not None else source)
            output.parent.mkdir(parents=True, exist_ok=True)
            if (ROOT / source).is_dir():
                shutil.copytree(ROOT / source, output, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            else:
                shutil.copyfile(ROOT / source, output)

        for name in ("inputs", "src", "results", "tests", "Project.toml"):
            copy(SCOPE_A / "model" / name)
        for name in ("experiment_plan.json", "summarize_and_audit.py", "make_figures.py"):
            copy(SCOPE_A / "experiments" / name)
        for name in ("requirements-python.txt", "figures", "tests", "validation/julia_execution_status.json",
                     "validation/verify_julia_outputs.py", "source_archives/20261014.zip"):
            copy(SCOPE_A / name)
        for name in ("experiments/scope_a_experiments.py", "docs/build_working_memo.py"):
            copy(EDITION / "Scope A" / name, SCOPE_A / name)

        # Both solvers read the same scheduled inputs. Each uses its own training set.
        for name in ("training_arrivals.csv", "approach_a_candidate_boxes.csv",
                     "historical_training_scenarios.csv", "freeze_manifest.json"):
            copy(TRAINING / name)
            copy(EXPANDED / "inputs" / name)

        for package in (ORIGINAL, EXPANDED / "phase5"):
            for name in ("Project.toml", "enumerate_phase5.py", "replay_phase5.py"):
                copy(package / name)
            copy(EDITION / package / "solve_phase5.jl", package / "solve_phase5.jl")
        for name in ("reproduce.ps1", "rerun_legacy_nominal.py", "verify_and_freeze.py"):
            copy(ORIGINAL / name)
        copy(EDITION / ORIGINAL / "experiment_protocol.md", ORIGINAL / "experiment_protocol.md")
        copy(EXPANDED / "phase5/run_julia.ps1")

        run.rename(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="New directory for inputs, scripts and fresh outputs")
    args = parser.parse_args()
    try:
        prepare_run(args.directory.resolve())
    except OSError as exc:
        parser.exit(1, f"{exc}\n")
    print(f"Prepared {args.directory.resolve()}")
