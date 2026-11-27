# G33 model card (A1 QLoRA SFT)

## Adapter

| Item | Value |
| --- | --- |
| Download link | Pending training and upload |
| Base model | `Qwen/Qwen3-4B-Instruct-2507` |
| Method | QLoRA supervised fine-tuning |
| Adapter hash | Pending trained adapter |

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

Training has not run yet. GPU model, wall-clock time, GPU-hours, loss curve, adapter link and hash, practice-set results, and three observed failure cases must be filled from the actual run. No result or loss is inferred from a mock backend.

![A1 SFT training loss](report/sft_loss.png)
