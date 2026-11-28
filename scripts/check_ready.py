"""Check whether G33's final Assignment 3 package is ready to submit."""
from __future__ import annotations

import csv
import gzip
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEEDS = (13, 42, 2026)
VERSIONS = ("M0+A0", "M3+A0", "M0+A1", "M3+A1")
missing = []


def require(path: Path, label: str):
    if not path.is_file() or not path.stat().st_size:
        missing.append(label)
        return False
    return True


for path in ("SUBMISSION.md", "contrib/G33.jsonl", "review/G33.csv", "MEMORY.md", "MODEL_CARD.md",
             "ERRORS.csv", "DEVIATIONS.md", "report/section.tex", "report/section.pdf",
             "report/dashboard_dev.png", "report/sft_loss.png"):
    require(ROOT / path, path)

submission_note = ROOT / "SUBMISSION.md"
if submission_note.is_file() and "Pending" in submission_note.read_text():
    missing.append("SUBMISSION.md still has pending repository or adapter links")

card = ROOT / "MODEL_CARD.md"
if card.is_file() and "Pending" in card.read_text():
    missing.append("MODEL_CARD.md still has pending adapter/training details")
if card.is_file() and not re.search(r"https://\S+", card.read_text()):
    missing.append("MODEL_CARD.md has no adapter download link")

tex = ROOT / "report/section.tex"
if tex.is_file() and "\\todo" in tex.read_text().split("\\begin{document}", 1)[-1]:
    missing.append("report/section.tex still has TODO fields")

errors = ROOT / "ERRORS.csv"
if errors.is_file():
    with errors.open(newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) < 60 or any(not row.get("code") or not row.get("note") for row in rows):
        missing.append(f"ERRORS.csv has {len(rows)} labelled mistakes; need at least 60")
    seen_errors = set()
    for row in rows:
        key = (row.get("config"), row.get("seed"), row.get("session_id"), row.get("turn"))
        if key in seen_errors:
            missing.append(f"ERRORS.csv repeats {key}")
        seen_errors.add(key)
        if row.get("code") not in {f"E{i}" for i in range(1, 9)}:
            missing.append(f"ERRORS.csv has invalid primary code at {key}")
        if row.get("secondary_code") and row["secondary_code"] not in {f"E{i}" for i in range(1, 9)}:
            missing.append(f"ERRORS.csv has invalid secondary code at {key}")

for split in ("dev", "test"):
    for version in VERSIONS:
        for seed in SEEDS:
            stem = ROOT / "results" / f"G33_{version}_{split}_s{seed}"
            manifest = stem.with_suffix(".json")
            if require(manifest, str(manifest.relative_to(ROOT))):
                data = json.loads(manifest.read_text())
                if data.get("backend") != "hf" or data.get("warning"):
                    missing.append(f"{manifest.name} is not a real HF result")
                if split == "dev" and data.get("n_sessions") != 100:
                    missing.append(f"{manifest.name} is not the full practice set")
                if split == "test" and data.get("n_sessions", 0) < 1:
                    missing.append(f"{manifest.name} has no secret sessions")
            require(stem.with_suffix(".pred.jsonl"), str(stem.with_suffix(".pred.jsonl").relative_to(ROOT)))
            if split == "dev":
                require(stem.with_suffix(".csv"), str(stem.with_suffix(".csv").relative_to(ROOT)))
    trace = ROOT / "submission" / f"G33_traces_{split}.jsonl.gz"
    if require(trace, str(trace.relative_to(ROOT))):
        with gzip.open(trace, "rt", encoding="utf-8") as f:
            if not any('"name": "turn"' in line for line in f):
                missing.append(f"{trace.name} has no turn spans")

require(ROOT / "report/table_2x2.tex", "report/table_2x2.tex")
require(ROOT / "report/ablation.txt", "report/ablation.txt")
for seed in SEEDS:
    path = ROOT / "results" / f"G33ABL2_M3+A1_dev_s{seed}.json"
    if require(path, str(path.relative_to(ROOT))):
        run = json.loads(path.read_text())
        if run.get("backend") != "hf" or run.get("n_sessions") != 100:
            missing.append(f"{path.name} is not a full real HF ablation run")

if not list((ROOT / "adapters/a1").glob("adapter_model.*")):
    missing.append("trained A1 adapter files")

remote = subprocess.run(["git", "remote", "get-url", "origin"], cwd=ROOT,
                        capture_output=True, text=True)
if remote.returncode or not remote.stdout.strip():
    missing.append("GitHub origin remote and TA access check")

if missing:
    print("NOT READY:")
    for item in missing:
        print(" -", item)
    raise SystemExit(1)
print("LOCAL PACKAGE READY. Confirm the GitHub repository is accessible to the TA before submitting.")
