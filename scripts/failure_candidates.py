"""Make a readable review queue from real practice-set errors.

This file is an analysis aid. It never edits the evaluator's results or ERRORS.csv.
Usage: python scripts/failure_candidates.py --out report/failure_candidates.md
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harness.common import Corpus


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def turn_spans(run_id: str) -> dict[tuple[str, int], list[dict]]:
    """Join the five node spans to their actual turn, using the trace ID."""
    path = ROOT / "traces" / f"{run_id}.jsonl"
    if not path.is_file():
        raise FileNotFoundError(f"Trace missing for {run_id}: {path}")
    by_trace = defaultdict(list)
    for span in load_jsonl(path):
        by_trace[span["trace_id"]].append(span)
    by_turn = {}
    for spans in by_trace.values():
        root = next((s for s in spans if s["name"] == "turn"), None)
        if root is None:
            continue
        attrs = root["attributes"]
        key = attrs["session_id"], int(attrs["turn"])
        by_turn[key] = sorted(spans, key=lambda s: (s["start_ms"], s["name"]))
    return by_turn


def corpus_excerpt(corpus: Corpus, doc_id: str) -> str:
    doc = corpus.docs.get(doc_id)
    if doc is None:
        return f"{doc_id}: not present in the corpus"
    compact = " ".join(doc.text.split())
    return f"{doc_id}: {compact[:650]}{'…' if len(compact) > 650 else ''}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "report/failure_candidates.md")
    parser.add_argument("--max-per-run", type=int, default=25)
    args = parser.parse_args()

    questions = {}
    corpus = Corpus()
    for session in load_jsonl(ROOT / "harness/data/dev.jsonl"):
        for turn, item in enumerate(session["turns"], 1):
            questions[(session["session_id"], turn)] = (session, item)

    lines = ["# G33 practice-set turns to inspect", "", "Use the corpus and traces to verify each candidate before writing ERRORS.csv. A low metric alone does not establish a specific error code.", ""]
    count = 0
    for result_path in sorted((ROOT / "results").glob("G33_*_dev_s*.csv")):
        manifest = json.loads(result_path.with_suffix(".json").read_text())
        if manifest.get("backend") != "hf":
            continue
        spans_by_turn = {}
        for run_id in manifest.get("run_ids", [manifest["run_id"]]):
            for key, spans in turn_spans(run_id).items():
                if key in spans_by_turn:
                    raise ValueError(f"Duplicate trace turn for {key}")
                spans_by_turn[key] = (run_id, spans)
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
            trace_record = spans_by_turn.get(key)
            if trace_record is None:
                raise ValueError(f"No trace turn for {manifest['run_id']} {key}")
            run_id, spans = trace_record
            nodes = {span["name"]: span["attributes"] for span in spans}
            evidence_ids = list(dict.fromkeys(
                list(gold.get("citations") or []) + list(answer.get("citations") or [])
            ))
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
                f"- Trace: `traces/{run_id}.jsonl`, trace ID `{spans[0]['trace_id']}`",
                f"- Memory read: {nodes.get('memory_read', {}).get('text', '')}",
                f"- Memory write: {nodes.get('memory_write', {}).get('items', [])}",
                f"- Citation check: {nodes.get('cite_check', {})}",
                f"- Raw generation: {nodes.get('generate', {}).get('raw_output', '')[:800]}",
                "- Corpus excerpts (open the full record before deciding):",
                *[f"  - {corpus_excerpt(corpus, doc_id)}" for doc_id in evidence_ids],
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
