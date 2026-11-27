"""Make a readable review queue from real practice-set errors.

This file is an analysis aid. It never edits the evaluator's results or ERRORS.csv.
Usage: python scripts/failure_candidates.py --out report/failure_candidates.md
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "report/failure_candidates.md")
    parser.add_argument("--max-per-run", type=int, default=25)
    args = parser.parse_args()

    questions = {}
    for session in load_jsonl(ROOT / "harness/data/dev.jsonl"):
        for turn, item in enumerate(session["turns"], 1):
            questions[(session["session_id"], turn)] = (session, item)

    lines = ["# G33 practice-set turns to inspect", "", "Use the corpus and traces to verify each candidate before writing ERRORS.csv. A low metric alone does not establish a specific error code.", ""]
    count = 0
    for result_path in sorted((ROOT / "results").glob("G33_*_dev_s*.csv")):
        manifest = json.loads(result_path.with_suffix(".json").read_text())
        if manifest.get("backend") != "hf":
            continue
        pred_path = result_path.with_suffix(".pred.jsonl")
        predictions = {(p["session_id"], p["turn"]): p for p in load_jsonl(pred_path)}
        with result_path.open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        shown = 0
        for row in rows:
            weak = (row["correct"] == "0" or row["parse_ok"] == "0"
                    or int(row["ungrounded_cites"]) > 0
                    or row["cite_precision"] not in ("", "1", "1.0")
                    or row["cite_recall"] not in ("", "1", "1.0"))
            if not weak:
                continue
            if shown >= args.max_per_run:
                break
            key = (row["session_id"], int(row["turn"]))
            session, item = questions[key]
            pred = predictions[key]
            gold = item.get("gold") or {}
            answer = pred["answer"]
            lines.extend([
                f"## {row['config']} seed {row['seed']} — {key[0]} turn {key[1]} ({session['type']})",
                "",
                f"- User: {item['user']}",
                f"- Expected: {gold.get('answer', '')}",
                f"- Gold citations: {gold.get('citations', [])}; expected abstain: {gold.get('abstain', False)}",
                f"- Predicted: {answer.get('answer', '')}",
                f"- Predicted citations: {answer.get('citations', [])}; abstained: {answer.get('abstain', False)}",
                f"- Retrieved IDs: {pred.get('retrieved', [])}",
                f"- Metrics: correct={row['correct']}, cite_precision={row['cite_precision']}, cite_recall={row['cite_recall']}, ungrounded={row['ungrounded_cites']}, parse_ok={row['parse_ok']}",
                f"- Gold evidence: {gold.get('evidence', [])}",
                "- Code and specific reason after corpus/trace review:",
                "",
            ])
            count += 1
            shown += 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines), encoding="utf-8")
    print(f"{count} candidate rows -> {args.out}")


if __name__ == "__main__":
    main()
