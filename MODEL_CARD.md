# G33 model card (A1 QLoRA SFT)

## Adapter

| Item | Value |
| --- | --- |
| Download link | Pending training and upload |
| Base model | `Qwen/Qwen3-4B-Instruct-2507` |
| Method | QLoRA supervised fine-tuning |
| Adapter hash | Pending artifact transfer and verification |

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

The SFT run finished all 464 steps on a Tesla T4 in 203.7 minutes (3.40 GPU-hours). The Colab run saved `adapters/a1` and generated `sft_loss.png`. The adapter download link and hash, local copy of the loss curve, full practice-set results, and three observed failure cases will be added after artifact transfer and real evaluation. No result or loss is inferred from a mock backend.

![A1 SFT training loss](report/sft_loss.png)
