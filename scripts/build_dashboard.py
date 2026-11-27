"""Render a four-version dashboard from the official evaluator's real HF manifests.

Usage: python scripts/build_dashboard.py --split dev
The script refuses incomplete or mock results so a screenshot cannot imply a full run.
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harness.common import ROOT, load_config


CONFIGS = ("M0+A0", "M3+A0", "M0+A1", "M3+A1")
COLORS = ("#3158a5", "#159478", "#ad7030", "#824aab")
METRICS = (
    ("score", "Composite score", "points", 100),
    ("tokens_per_turn", "Tokens per answer", "tokens", None),
    ("latency_p50_ms", "Median response time", "ms", None),
    ("ungrounded_rate", "Answers with unsupported citations", "%", 100),
)


def read_results(split: str) -> dict[str, dict]:
    seeds = load_config()["seeds"]
    out = {}
    for config in CONFIGS:
        runs = []
        for seed in seeds:
            path = ROOT / "results" / f"G33_{config}_{split}_s{seed}.json"
            if not path.exists():
                raise SystemExit(f"Missing real result: {path}")
            run = json.loads(path.read_text())
            if run.get("backend") != "hf" or run.get("warning"):
                raise SystemExit(f"Not a real HF run: {path}")
            if not run.get("summary", {}).get("n_turns"):
                raise SystemExit(f"No scored turns in: {path}")
            runs.append(run["summary"])
        out[config] = {key: mean(float(r[key]) for r in runs) for key, _, _, _ in METRICS}
    return out


def render(split: str, values: dict[str, dict]) -> str:
    sections = []
    for key, title, unit, fixed_max in METRICS:
        raw = [values[c][key] for c in CONFIGS]
        scaled = [x * 100 if key == "ungrounded_rate" else x for x in raw]
        max_value = fixed_max or max(scaled) or 1
        bars = []
        for config, color, value in zip(CONFIGS, COLORS, scaled):
            width = min(100, 100 * value / max_value)
            label = f"{value:.1f}" if unit != "points" else f"{value:.2f}"
            bars.append(f'<div class="row"><strong>{html.escape(config)}</strong>'
                        f'<div class="track"><span style="width:{width:.1f}%;background:{color}"></span></div>'
                        f'<b>{label} {unit}</b></div>')
        sections.append(f'<section><h2>{html.escape(title)}</h2>{"".join(bars)}</section>')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>G33 QanoonArena dashboard</title><style>
*{{box-sizing:border-box}}body{{font:16px Arial,sans-serif;background:#f3f6fa;color:#1c2940;margin:0}}
main{{max-width:1240px;margin:auto;padding:36px}}header{{display:flex;justify-content:space-between;align-items:end;margin-bottom:28px}}
h1{{font-size:30px;margin:0}}p{{color:#58667d;margin:8px 0 0}}.tag{{background:#dce7f5;padding:9px 14px;border-radius:8px;font-weight:bold}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:20px}}section{{background:white;border:1px solid #dbe3ed;
border-radius:14px;padding:22px;box-shadow:0 2px 8px #2030500d}}h2{{font-size:18px;margin:0 0 22px}}
.row{{display:grid;grid-template-columns:85px 1fr 110px;gap:12px;align-items:center;margin:16px 0;font-size:14px}}
.row b{{text-align:right}}.track{{height:19px;background:#e7ecf3;border-radius:10px;overflow:hidden}}
.track span{{height:100%;display:block;border-radius:10px}}footer{{margin-top:22px;color:#66758d;font-size:13px}}
</style></head><body><main><header><div><h1>QanoonArena — Group G33</h1>
<p>M3 timeline memory × A1 supervised fine-tuning · mean of seeds 13, 42, 2026</p></div>
<div class="tag">{html.escape(split.upper())} · real HF runs</div></header>
<div class="grid">{"".join(sections)}</div>
<footer>Source: unchanged harness/evaluate.py result manifests. Lower is better for tokens, response time and unsupported citations.</footer>
</main></body></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", default="dev", choices=("dev", "test"))
    args = parser.parse_args()
    values = read_results(args.split)
    path = ROOT / "report" / f"dashboard_{args.split}.html"
    path.parent.mkdir(exist_ok=True)
    path.write_text(render(args.split, values), encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
