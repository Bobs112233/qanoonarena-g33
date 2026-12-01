"""Bundle the current G33 working state and a ready-to-upload Colab copy.

These are continuation archives. The final Classroom archive is made separately
by build_final_bundle.py only after check_ready.py passes.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT.parent
SKIP_DIRS = {".venv", "__pycache__", "tmp", "outputs", ".ipynb_checkpoints"}
COURSE_FILES = (
    "QanoonArena_Assignment3_AI-4016.pdf",
    "QanoonArena-Starter.zip",
    "G33.jsonl",
    "G33_review.csv",
)


def project_files(include_git: bool):
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if not include_git and ".git" in rel.parts:
            continue
        yield path


def create(name: str, include_git: bool, include_training_backup: bool) -> Path:
    output = PARENT / name
    with ZipFile(output, "w", ZIP_DEFLATED, compresslevel=6) as bundle:
        for path in project_files(include_git):
            bundle.write(path, Path(ROOT.name) / path.relative_to(ROOT))
        for relative in COURSE_FILES:
            path = PARENT / relative
            if not path.is_file():
                raise FileNotFoundError(path)
            bundle.write(path, relative)
        if include_training_backup:
            path = PARENT / "G33_A1_training_artifacts.zip"
            if not path.is_file():
                raise FileNotFoundError(path)
            bundle.write(path, path.name)
    with ZipFile(output) as bundle:
        bad = bundle.testzip()
        if bad:
            raise RuntimeError(f"Archive member failed integrity check: {bad}")
        count = len(bundle.namelist())
    with output.open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    print(f"{output}: {count} files, {output.stat().st_size:,} bytes, SHA-256 {digest}")
    return output


if __name__ == "__main__":
    create("G33_colab_bundle.zip", include_git=False, include_training_backup=False)
    create("G33_assignment_handoff.zip", include_git=True, include_training_backup=True)
