"""Run the unchanged harness evaluator in recoverable conversation chunks.

Each chunk is an ordinary ``harness.evaluate`` run on a slice of the supplied
question file.  Its raw manifest, predictions, scores, and trace are retained.
``merge`` checks exact session/turn coverage and recomputes the official score
from those raw rows.  This is useful when a free GPU runtime ends mid-run.
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from harness.common import ROOT, load_config, read_jsonl
from harness.evaluate import RESULT_COLUMNS, SPLIT_FILES, baseline_tokens
from harness.metrics import aggregate


def sessions_for(split: str, questions: str | None) -> list[dict]:
    if questions:
        return read_jsonl(questions)
    if split not in SPLIT_FILES:
        raise SystemExit(f"--questions is required for split {split!r}")
    cfg = load_config()
    return read_jsonl(ROOT / cfg["paths"]["data_dir"] / SPLIT_FILES[split])


def paths(group: str, memory: str, adapter: str, split: str, seed: int) -> tuple[str, Path]:
    stem = f"{group}_{memory.upper()}+{adapter.upper()}_{split}_s{seed}"
    return stem, ROOT / "results" / "chunks" / stem


def part_path(folder: Path, index: int, ext: str) -> Path:
    return folder / f"part_{index:03d}.{ext}"


def run(a: argparse.Namespace) -> None:
    sessions = sessions_for(a.split, a.questions)
    if a.chunk_size < 1 or a.index < 0:
        raise SystemExit("chunk size must be positive and index nonnegative")
    start = a.index * a.chunk_size
    chunk = sessions[start:start + a.chunk_size]
    if not chunk:
        raise SystemExit(f"chunk {a.index} is outside {len(sessions)} sessions")
    stem, folder = paths(a.group, a.memory, a.adapter, a.split, a.seed)
    folder.mkdir(parents=True, exist_ok=True)
    manifest_path = part_path(folder, a.index, "json")
    pred_path = part_path(folder, a.index, "pred.jsonl")
    csv_path = part_path(folder, a.index, "csv")
    if manifest_path.exists() or pred_path.exists() or csv_path.exists():
        raise SystemExit(f"chunk {a.index} already has output in {folder}; inspect it first")

    question_file = part_path(folder, a.index, "questions.jsonl")
    with question_file.open("w", encoding="utf-8") as out:
        for session in chunk:
            out.write(json.dumps(session, ensure_ascii=False) + "\n")

    root_result = ROOT / "results" / stem
    for ext in ("json", "pred.jsonl", "csv"):
        if root_result.with_suffix(f".{ext}").exists():
            raise SystemExit(f"move or inspect existing {root_result}.{ext} before running a chunk")

    before = set((ROOT / "traces").glob(f"{stem}_*.jsonl"))
    # The supplied harness uses second-resolution run IDs.  Keep consecutive
    # short mock chunks from reusing a trace filename.
    while (ROOT / "traces" / f"{stem}_{time.strftime('%Y%m%d-%H%M%S')}.jsonl").exists():
        time.sleep(1)
    cmd = [sys.executable, "-m", "harness.evaluate", "--group", a.group,
           "--memory", a.memory.upper(), "--adapter", a.adapter.upper(),
           "--split", a.split, "--questions", str(question_file),
           "--seed", str(a.seed), "--backend", a.backend]
    if a.adapter_path:
        cmd += ["--adapter-path", a.adapter_path]
    try:
        subprocess.run(cmd, cwd=ROOT, check=True)
    except BaseException:
        partial_dir = ROOT / "tmp" / "partial_traces"
        partial_dir.mkdir(parents=True, exist_ok=True)
        for trace in set((ROOT / "traces").glob(f"{stem}_*.jsonl")) - before:
            shutil.move(str(trace), partial_dir / trace.name)
        raise

    for ext in ("json", "pred.jsonl", "csv"):
        source = root_result.with_suffix(f".{ext}")
        if source.exists():
            shutil.move(str(source), part_path(folder, a.index, ext))
    manifest = json.loads(manifest_path.read_text())
    if manifest["n_sessions"] != len(chunk):
        raise SystemExit("harness session count did not match the chunk")
    trace = ROOT / "traces" / f"{manifest['run_id']}.jsonl"
    if not trace.is_file():
        raise SystemExit(f"missing harness trace: {trace}")
    checkpoint = ROOT / "submission" / "checkpoints" / f"{stem}_part{a.index:03d}.zip"
    checkpoint.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(checkpoint, "w", ZIP_DEFLATED) as archive:
        for file in (question_file, manifest_path, pred_path, csv_path, trace):
            if file.exists():
                archive.write(file, file.relative_to(ROOT))
    print(f"Saved {len(chunk)} sessions and trace in {checkpoint}")


def merge(a: argparse.Namespace) -> None:
    sessions = sessions_for(a.split, a.questions)
    stem, folder = paths(a.group, a.memory, a.adapter, a.split, a.seed)
    expected = {(s["session_id"], i) for s in sessions for i, _ in enumerate(s["turns"], 1)}
    expected_scored = {(s["session_id"], i) for s in sessions
                       for i, t in enumerate(s["turns"], 1) if t.get("gold")}
    n_chunks = (len(sessions) + a.chunk_size - 1) // a.chunk_size
    manifests, preds, rows = [], [], []
    for index in range(n_chunks):
        mp = part_path(folder, index, "json")
        pp = part_path(folder, index, "pred.jsonl")
        if not mp.is_file() or not pp.is_file():
            raise SystemExit(f"missing chunk {index}: {mp} or {pp}")
        manifest = json.loads(mp.read_text())
        expected_count = len(sessions[index * a.chunk_size:(index + 1) * a.chunk_size])
        if manifest["n_sessions"] != expected_count or manifest["backend"] != a.backend:
            raise SystemExit(f"chunk {index} has wrong session count or backend")
        manifests.append(manifest)
        preds.extend(read_jsonl(pp))
        cp = part_path(folder, index, "csv")
        if cp.exists():
            with cp.open(newline="", encoding="utf-8") as handle:
                rows.extend(csv.DictReader(handle))

    pred_keys = [(p["session_id"], p["turn"]) for p in preds]
    if len(pred_keys) != len(expected) or set(pred_keys) != expected:
        raise SystemExit("predictions have missing, duplicate, or extra session/turn keys")
    row_keys = [(r["session_id"], int(r["turn"])) for r in rows]
    if len(row_keys) != len(expected_scored) or set(row_keys) != expected_scored:
        raise SystemExit("scores have missing, duplicate, or extra session/turn keys")
    for field in ("group_id", "config", "memory", "adapter", "seed", "split", "backend",
                  "prompt_hash", "corpus_hash", "config_hash", "adapter_hash"):
        if len({str(m.get(field)) for m in manifests}) != 1:
            raise SystemExit(f"inconsistent chunk manifests: {field}")
    if a.backend != "mock" and any(m.get("warning") for m in manifests):
        raise SystemExit("mock or otherwise warned chunks cannot be merged as a real result")

    out = ROOT / "results" / stem
    if any(out.with_suffix(f".{ext}").exists() for ext in ("json", "pred.jsonl", "csv")):
        raise SystemExit(f"final result already exists for {stem}")
    with out.with_suffix(".pred.jsonl").open("w", encoding="utf-8") as handle:
        for p in preds:
            handle.write(json.dumps(p, ensure_ascii=False) + "\n")
    summary = {}
    if rows:
        with out.with_suffix(".csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=RESULT_COLUMNS)
            writer.writeheader()
            writer.writerows({key: row.get(key, "") for key in RESULT_COLUMNS} for row in rows)
        base = None if manifests[0]["config"] == "M0+A0" else baseline_tokens(
            ROOT / "results", a.baseline_group or a.group, a.split, a.seed)
        summary = aggregate(rows, load_config()["scoring"]["weights"], base)
    merged = dict(manifests[0], n_sessions=len(sessions),
                  wall_clock_s=round(sum(float(m["wall_clock_s"]) for m in manifests), 1),
                  summary=summary, run_ids=[m["run_id"] for m in manifests],
                  chunk_size=a.chunk_size, chunk_count=n_chunks)
    out.with_suffix(".json").write_text(json.dumps(merged, indent=2))
    print(f"Merged {n_chunks} unchanged harness runs into {out}.*")
    print(json.dumps(summary, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("run", "merge"))
    parser.add_argument("--group", default="G33")
    parser.add_argument("--memory", required=True)
    parser.add_argument("--adapter", required=True)
    parser.add_argument("--adapter-path")
    parser.add_argument("--baseline-group", help="group whose M0+A0 tokens are the comparator for an ablation")
    parser.add_argument("--split", default="dev")
    parser.add_argument("--questions")
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--backend", default="hf")
    parser.add_argument("--chunk-size", type=int, default=20)
    parser.add_argument("--index", type=int, default=0)
    args = parser.parse_args()
    (run if args.mode == "run" else merge)(args)


if __name__ == "__main__":
    main()
