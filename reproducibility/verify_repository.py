"""Verify the retained experiment records and the technical edition in this checkout."""
import csv
import hashlib
import json
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).resolve().parents[1]
EXPANDED = ROOT / "Scope B Expanded Primary"
SCOPE_A_NAME = "MBTA_All_In_One_Validated_ScopeA_2026-11-22"
HISTORICAL_REVISION = "52874677d625c4e599c59919e7ba8a2205772648"
HISTORICAL_ONLY = {
    f"{SCOPE_A_NAME}/README_FIRST.md",
    f"{SCOPE_A_NAME}/docs/Scope_A_Validation_Experiments_2026-11-22.docx",
    f"{SCOPE_A_NAME}/docs/Scope_A_Validation_Experiments_2026-11-22.pdf",
    f"{SCOPE_A_NAME}/docs/VALIDATION_AND_EXPERIMENT_FINDINGS.md",
    f"{SCOPE_A_NAME}/docs/build_working_memo.py",
    f"{SCOPE_A_NAME}/experiments/scope_a_experiments.py",
    "Scope B Phase 5.zip",
    "Scope B Phase 5/README.md",
    "Scope B Phase 5/experiment_protocol.md",
    "Scope B Phase 5/solve_phase5.jl",
    "Scope B Expanded Primary/phase5/solve_phase5.jl",
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main():
    checked = {}
    archived = set()

    def verify(folder, mapping):
        for name, expected in mapping.items():
            path = folder.joinpath(*PureWindowsPath(name).parts)
            relative = path.relative_to(ROOT).as_posix()
            if relative in HISTORICAL_ONLY:
                if path.exists() or path.is_symlink():
                    raise ValueError(f"Historical-only path unexpectedly present: {relative}")
                archived.add(relative)
                continue
            if path not in checked:
                with path.open("rb") as file:
                    checked[path] = hashlib.file_digest(file, "sha256").hexdigest()
            if checked[path] != expected.lower():
                raise ValueError(f"Checksum mismatch for {relative}")

    scope_a = ROOT / SCOPE_A_NAME
    verify(scope_a, {r["path"]: r["sha256"] for r in read(scope_a / "manifest_sha256.json")})
    prior = ROOT / "Scope B Phase 5"
    verify(ROOT, read(ROOT / "Scope B Expanded 16-5/audit/preserved_before.json"))
    model = scope_a / "model"
    with (prior/"logs/scope_a_before.csv").open(encoding="utf-8-sig", newline="") as file:
        verify(model, {r["relative"]:r["sha256"] for r in csv.DictReader(file)})
    for directory in (prior/"results/freeze", EXPANDED/"phase5/results/freeze"):
        manifest = read(directory/"freeze_manifest.json")
        verify(ROOT, manifest["evidence_sha256"])
        verify(directory, manifest["frozen_csv_sha256"])
    verify(EXPANDED/"inputs", read(EXPANDED/"inputs/freeze_manifest.json")["csv_sha256"])
    evaluation = read(EXPANDED/"phase6/evaluation_manifest.json")
    verify(ROOT, evaluation["input_sha256"])
    verify(EXPANDED/"phase6/tables", evaluation["output_sha256"])
    verify(EXPANDED/"phase6", evaluation["evaluator_sha256"])
    extracts = ROOT / "Data Dec 6 2026/study_extracts"
    verify(extracts, read(extracts/"manifest.json")["extract_sha256"])
    edition = ROOT / "Technical Edition"
    with (edition / "SHA256SUMS.txt").open(encoding="utf-8") as listing:
        checksums = {}
        for line in listing:
            checksum, name = line.rstrip("\r\n").split("  ", 1)
            checksums[name] = checksum
    verify(edition, checksums)
    if archived != HISTORICAL_ONLY:
        raise ValueError(f"Missing historical manifest entries: {sorted(HISTORICAL_ONLY - archived)}")
    print(f"Verified {len(checked)} files present in this checkout against their saved SHA-256 records.")
    print(f"{len(archived)} historical-only entries are absent as expected. "
          f"Run the archived verifiers at revision {HISTORICAL_REVISION} to check those files.")


if __name__ == "__main__":
    main()
