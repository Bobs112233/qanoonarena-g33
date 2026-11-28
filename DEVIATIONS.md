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
