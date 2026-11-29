"""Build the G33 Classroom attachment after the local readiness gate passes.

The GitHub repository and adapter remain links in SUBMISSION.md and MODEL_CARD.md.
This archive carries the report, results, trace exports, and supporting records.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT.parent / "G33_Assignment3_submission.zip"
FILES = (
    "SUBMISSION.md",
    "contrib/G33.jsonl",
    "review/G33.csv",
    "MEMORY.md",
    "MODEL_CARD.md",
    "ERRORS.csv",
    "DEVIATIONS.md",
    "report/section.tex",
    "report/section.pdf",
    "report/table_2x2.tex",
    "report/ablation.txt",
    "report/sft_loss.png",
    "report/dashboard_dev.png",
)


def main() -> None:
    check = subprocess.run(
        [sys.executable, "scripts/check_ready.py"],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    if check.returncode:
        raise SystemExit(check.stdout + check.stderr)

    paths = [ROOT / name for name in FILES]
    paths += sorted((ROOT / "results").glob("G33*"))
    paths += sorted((ROOT / "submission").glob("G33_traces_*.jsonl.gz"))
    paths += sorted((ROOT / "results").glob("accepted_smoke.json"))
    paths = [path for path in paths if path.is_file()]
    if len(paths) != len(set(paths)):
        raise SystemExit("Duplicate path in final bundle list")

    with ZipFile(OUTPUT, "w", compression=ZIP_DEFLATED) as archive:
        for path in paths:
            archive.write(path, path.relative_to(ROOT))
    print(f"Built {OUTPUT} with {len(paths)} files")
    print("Confirm the private GitHub and adapter links are accessible to the TA before uploading.")


if __name__ == "__main__":
    main()
