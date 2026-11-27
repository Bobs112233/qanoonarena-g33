"""Build the G33 Classroom attachment after every readiness check passes.

The repository URL is kept in SUBMISSION.md inside the archive. The trained
adapter stays at the download link documented in MODEL_CARD.md.
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT.parent / "G33_Assignment3_Submission.zip"
SINGLE = (
    "SUBMISSION.md", "MEMORY.md", "MODEL_CARD.md", "ERRORS.csv",
    "DEVIATIONS.md", "training_record.json", "contrib/G33.jsonl", "review/G33.csv",
    "report/section.tex", "report/section.pdf", "report/table_2x2.tex",
    "report/ablation.txt", "report/dashboard_dev.png", "report/sft_loss.png",
)
DIRS = ("results", "submission")


def main() -> None:
    subprocess.run(["python3", "scripts/check_ready.py"], cwd=ROOT, check=True)
    files = [ROOT / name for name in SINGLE]
    for dirname in DIRS:
        files.extend(p for p in (ROOT / dirname).rglob("*") if p.is_file())
    missing = [str(p.relative_to(ROOT)) for p in files if not p.is_file()]
    if missing:
        raise SystemExit(f"Missing package files: {missing}")
    with ZipFile(DEST, "w", ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(ROOT))
    print(f"Classroom attachment: {DEST} ({DEST.stat().st_size / 1024**2:.1f} MiB)")


if __name__ == "__main__":
    main()
