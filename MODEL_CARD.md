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

The SFT run finished all 464 steps on a Tesla T4 in 203.7 minutes (3.40 GPU-hours). The adapter archive was checked with `unzip -t`, extracted to `adapters/a1`, and backed up to Google Drive. The logged training loss fell from 0.687 at step 10 to 0.146 at step 460. On the practice set (mean of seeds 13, 42, 2026) the adapter alone scores 60.58 versus 61.48 for the base model, and M3+A1 scores 81.55 versus 90.11 for M3+A0: the adapter makes abstentions perfect (abstain F1 1.00) but lowers accuracy and raises the unsupported-citation rate (0.40 without memory). See `report/section.pdf`. No result or loss is inferred from a mock backend.

## Observed practice failures

These examples come from the real `M3+A1` seed 13 prediction files and matching traces. The source documents were checked against the local corpus.

| Session | Code | What went wrong |
| --- | --- | --- |
| `DEV-T1-0010`, turn 1 | E1, E5 | Retrieval missed `PPC-332`, which defines hurt. The answer named and cited `PPC-336`, a different provision; the citation monitor flagged it as unsupported by the retrieved sources. |
| `DEV-T2-0029`, turn 1 | E5 | The answer said the court considered `PPC-324` and cited `SHC-142008`. That judgment contains no section 324 reference; it discusses section 382 PPC. |
| `DEV-T2-0031`, turn 1 | E5 | The answer said the execution application was dismissed and cited `SHC-150237`. The cited judgment expressly allows the application. |

These failures show that a syntactically valid citation can still support the wrong legal claim. The monitor flags unseen IDs but does not verify every proposition against the cited text.

![A1 SFT training loss](report/sft_loss.png)
