# G33 deviations

The fixed `harness/config.yaml`, prompt, retriever, scoring, and decoding settings have not been changed.

`harness/backends.py` has one compatibility change for the Colab environment's
Transformers 5.22.1. Its `apply_chat_template(..., return_tensors="pt")` returns a
`BatchEncoding` containing `input_ids`, whereas the supplied backend expected a
tensor and crashed before generating its first answer. The backend now extracts
`input_ids` when needed and passes the same tensor to `model.generate`. The model,
prompt, generation settings, and token accounting are unchanged.
