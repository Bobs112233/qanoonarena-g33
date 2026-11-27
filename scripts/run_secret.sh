#!/usr/bin/env bash
# Run all four G33 versions on the instructor's secret questions with the fixed seeds.
# Usage: bash scripts/run_secret.sh secret_test_questions.jsonl adapters/a1
set -euo pipefail

QUESTIONS=${1:?path to instructor secret_test_questions.jsonl}
ADAPTER_PATH=${2:?path to trained A1 adapter}
GROUP=G33

if [[ ! -f "$QUESTIONS" ]]; then
  printf 'Question file not found: %s\n' "$QUESTIONS" >&2
  exit 1
fi
if [[ ! -d "$ADAPTER_PATH" ]]; then
  printf 'Adapter folder not found: %s\n' "$ADAPTER_PATH" >&2
  exit 1
fi

run() {
  local memory=$1 adapter=$2
  shift 2
  python -m harness.evaluate --group "$GROUP" --memory "$memory" --adapter "$adapter" \
    --split test --questions "$QUESTIONS" --all-seeds --backend hf "$@"
}

run M0 A0
run M3 A0
run M0 A1 --adapter-path "$ADAPTER_PATH"
run M3 A1 --adapter-path "$ADAPTER_PATH"
# The instructor does not release gold answers for this split, so there are no
# scored CSV rows to summarize locally. The manifests and predictions are still
# required for submission.
python -m harness.trace_export --group "$GROUP" --split test
