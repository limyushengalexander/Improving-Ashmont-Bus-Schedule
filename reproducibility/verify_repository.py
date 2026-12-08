"""Verify the original and expanded experiment snapshots on any operating system."""
import csv
import hashlib
import json
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).resolve().parents[1]
EXPANDED = ROOT / "Scope B Expanded Primary"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main():
    checked = {}

    def verify(folder, mapping):
        for name, expected in mapping.items():
            path = folder.joinpath(*PureWindowsPath(name).parts)
            if path not in checked:
                with path.open("rb") as file:
                    checked[path] = hashlib.file_digest(file, "sha256").hexdigest()
            if checked[path] != expected.lower():
                raise ValueError(f"Checksum mismatch for {path.relative_to(ROOT)}")

    prior = ROOT / "Scope B Phase 5"
    verify(ROOT, read(ROOT / "Scope B Expanded 16-5/audit/preserved_before.json"))
    model = ROOT / "MBTA_All_In_One_Validated_ScopeA_2026-11-22/model"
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
    print(f"Verified {len(checked)} distinct files against the saved SHA-256 records.")


if __name__ == "__main__":
    main()
