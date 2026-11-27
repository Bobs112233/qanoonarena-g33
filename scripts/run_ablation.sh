#!/usr/bin/env bash
# Compare M3's default six-event history with a two-event history on dev.
# Run after scripts/run_all.sh; ablation outputs use a separate group ID.
set -euo pipefail

ADAPTER_PATH=${1:?path to trained A1 adapter}
for seed in 13 42 2026; do
  test -f "results/G33_M3+A1_dev_s${seed}.json" || {
    printf 'Run the full G33 practice set first (missing seed %s).\n' "$seed" >&2
    exit 1
  }
done

QA_M3_EVENT_LIMIT=2 python -m harness.evaluate --group G33ABL2 --memory M3 \
  --adapter A1 --adapter-path "$ADAPTER_PATH" --split dev --all-seeds --backend hf

python - <<'PY'
import csv
import json
from pathlib import Path
from statistics import mean
from harness.common import load_config
from harness.metrics import aggregate

seeds = (13, 42, 2026)
weights = load_config()["scoring"]["weights"]
for label, group in (("six events (default)", "G33"), ("two events", "G33ABL2")):
    scores = []
    for seed in seeds:
        stem = Path(f"results/{group}_M3+A1_dev_s{seed}")
        run = json.loads(stem.with_suffix(".json").read_text())
        if run["backend"] != "hf":
            raise SystemExit("Ablation requires real HF runs")
        with stem.with_suffix(".csv").open(newline="") as f:
            rows = list(csv.DictReader(f))
        baseline = json.loads(Path(f"results/G33_M0+A0_dev_s{seed}.json").read_text())
        scores.append(aggregate(rows, weights, baseline["summary"]["tokens_per_turn"]))
    print(label, {k: round(mean(r[k] for r in scores), 3)
                  for k in ("score", "memory_recall", "tokens_per_turn")})
PY
