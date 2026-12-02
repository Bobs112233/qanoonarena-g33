# G33 deviations

The fixed `harness/config.yaml`, prompt, retriever, scoring, and decoding settings have not been changed.

`harness/backends.py` has one compatibility change for the Colab environment's
Transformers 5.22.1. Its `apply_chat_template(..., return_tensors="pt")` returns a
`BatchEncoding` containing `input_ids`, whereas the supplied backend expected a
tensor and crashed before generating its first answer. The backend now extracts
`input_ids` when needed and passes the same tensor to `model.generate`. The model,
prompt, generation settings, and token accounting are unchanged.

The first full `M0+A0` practice evaluation was interrupted when the free Colab
runtime disconnected at session 66/100, before the supplied evaluator wrote a
result file. Colab then reported that its GPU usage limit had been reached.
`scripts/evaluate_in_chunks.py` is a recovery wrapper: it invokes the unchanged
`harness.evaluate` on consecutive slices of the instructor's question file,
retains each raw output and trace in a checkpoint ZIP, then checks exact
session/turn coverage and recomputes the summary with the supplied
`harness.metrics.aggregate`. There is no skipped question, changed seed, or
changed decoding setting. A mock comparison on the supplied example sessions
matched a monolithic evaluator run exactly for predictions and all scores
other than measured latency, which naturally varies between executions.

After the Colab GPU quota ran out, the remaining practice runs (M0+A0 seeds 42
and 2026, M3+A0 and M0+A1 for all seeds, M3+A1 seeds 42 and 2026, the last five
10-session chunks of M3+A1 seed 13, and the two-event M3 ablation) were run on a
Kaggle notebook with two Tesla T4 GPUs. Each GPU ran one evaluator process at a
time, so the two queues ran side by side; every run still used the unchanged
`harness.evaluate`, the pinned model, the same adapter files (harness hash
`41b6626b72b8`) and the fixed seeds. Running on a different T4 machine can shift
the measured latency figures slightly; tokens, answers and scores are not
affected by where a run took place.

The secret test question file was not part of the material the group had when this
submission was assembled, so no `--split test` runs are included. No test question,
prediction or score has been created or estimated in its place; if the file is
provided, the same twelve runs (four versions x three seeds) can be run with the
unchanged evaluator and added to `results/` and `submission/`.
