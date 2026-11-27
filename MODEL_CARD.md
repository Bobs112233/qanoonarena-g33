# G33 model card (A1 QLoRA SFT)

## Adapter

| Item | Value |
| --- | --- |
| Download link | [G33 A1 adapter archive on Google Drive](https://drive.google.com/file/d/1wTSQ339InizUr40YJ_y8d_1tFwbjx8DE/view) (currently private; TA access pending) |
| Base model | `Qwen/Qwen3-4B-Instruct-2507` |
| Method | QLoRA supervised fine-tuning |
| Adapter hash | `41b6626b72b8` (harness directory hash); `34c6ee3ff291614293d30872910005c0e5e697117c732431a370a414fe62dd9d` (SHA-256 of `adapter_model.safetensors`) |

## Training data

| Item | Value |
| --- | --- |
| Source | `python -m harness.build_sft_data --out data_sft.jsonl` on the instructor train split |
| SFT examples | 1,851 |
| Leakage check | `OK: no overlap with evaluation questions.` |
| Other groups' test questions | Excluded |

## Fixed settings

Two epochs; LoRA rank 16, alpha 32, dropout 0.05; learning rate 0.0002; maximum sequence length 2048. These are the unchanged values in `harness/config.yaml`.

## Training and evaluation record

The SFT run finished all 464 steps on a Tesla T4 in 203.7 minutes (3.40 GPU-hours). The adapter archive was checked with `unzip -t`, extracted to `adapters/a1`, and backed up to Google Drive. The logged training loss fell from 0.687 at step 10 to 0.146 at step 460. Full practice-set results and three trace-backed mistake examples will be added after evaluation. No result or loss is inferred from a mock backend.

![A1 SFT training loss](report/sft_loss.png)
