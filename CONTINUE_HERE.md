# G33 Assignment 3 working handoff

This folder is the current G33 QanoonArena project. It contains the starter harness, the G33 implementation, a trained A1 adapter, completed Step 1 files, one complete real practice run, and recoverable parts of another run. **It is a working project, not a complete final submission.** The original requirements are in `../QanoonArena_Assignment3_AI-4016.pdf`; the starter instructions and formats are in `README.md` and `harness/FORMAT.md`.

## Assignment context

G33's assigned combination is **M3 timeline memory + A1 QLoRA supervised fine-tuning**. Compare `M0+A0`, `M3+A0`, `M0+A1`, and `M3+A1` on the supplied practice set and the instructor's secret set, using seeds **13, 42, 2026**. The fixed base model is `Qwen/Qwen3-4B-Instruct-2507`. Keep the supplied corpus, model and evaluation settings fixed. `DEVIATIONS.md` documents the one Colab compatibility change in `harness/backends.py` and the recoverable chunk wrapper.

The instructor's PDF lists the final deadline as **30 November 2026, 11:59 PM**. That date has passed as of this handoff (1 December 2026). Check Google Classroom or ask the instructor about late submission. One group leader submits for all members. Each member must understand the work for the viva; the report needs one accurate contribution line per member.

## What is already in the folder

| Area | Files | Current state |
| --- | --- | --- |
| Step 1 | `contrib/G33.jsonl`, `review/G33.csv` | Ten G33 test conversations pass the format validator. The peer review has ten decisions (8 accept, 2 fix). Actual Classroom uploads have not been verified here. |
| Agent | `agent/graph.py`, `agent/memory/m3_temporal.py`, `agent/cite_check.py`, `MEMORY.md` | M3 memory and citation monitor implemented. Five local agent tests pass. The M1/M2 placeholders are irrelevant to G33. |
| Training | `adapters/a1/`, `training_record.json`, `report/sft_loss.png`, `MODEL_CARD.md` | A1 trained on a Tesla T4 for 464 steps. Weights are already extracted locally. Do not retrain just to resume evaluation. Backup: `../G33_A1_training_artifacts.zip`. |
| Real practice result | `results/G33_M0+A0_dev_s13.*` | Complete 100-session baseline run, `hf` backend, score 60.57. This is one of twelve required practice runs. |
| Recoverable second result | `results/chunks/G33_M3+A1_dev_s13/part_000` through `part_004`, matching files in `traces/` | First 50 of 100 sessions saved locally. Chunk 5 was started in Colab but no copy reached this folder; verify the remote runtime before rerunning it. Chunks 5–9 are absent locally. |
| Monitoring | `ERRORS.csv`, `submission/G33_traces_dev.jsonl.gz` | 60 distinct trace-backed error labels. Current dev export validates its present traces (10 chunk runs, 326 turns, 1956 spans); it does **not** cover all required versions and seeds. |
| Report | `report/section.tex` | Draft method and two trace examples, with results and member contributions still marked TODO. There is no final `report/section.pdf` or dashboard screenshot. |
| Repository | `.git/`, `.github/workflows/regression.yml`, `scripts/check_ready.py` | Local Git history exists. There is no GitHub `origin` remote and TA access has not been confirmed. |

The adapter weights' SHA-256 is `34c6ee3ff291614293d30872910005c0e5e697117c732431a370a414fe62dd9d`. A Drive backup link is in `MODEL_CARD.md`, but that link is private and TA access remains to be arranged.

## First things to do

1. Open the working folder, read `README.md`, `harness/FORMAT.md`, `MEMORY.md`, `MODEL_CARD.md`, `DEVIATIONS.md`, and the assignment PDF. Review the code you will discuss in the viva.
2. Run the local checks below. They do not require a GPU. `check_ready.py` is expected to say **NOT READY** until the missing work is finished.
3. Resume the real evaluations on a GPU. A prepared upload archive is at `../G33_colab_bundle.zip`; it includes this project and the trained adapter. `notebooks/G33_resume.ipynb` has the setup and chunk commands. The earlier Colab notebook is [here](https://colab.research.google.com/drive/1G5C5XMlHKiaXLn7DJa-HeUovUtLbS6gg), but a Colab runtime may have expired. Inspect its Files pane for `G33_M3+A1_dev_s13_part005.zip` before running index 5 again.

```bash
cd '/home/fazalkhan/Documents/FAST/SEM8-Fin/Agentic AI /AGENTIC A#3/qanoonarena-g33'
python -m harness.validate_sessions contrib/G33.jsonl --contrib
python -m harness.leakage_check data_sft.jsonl
python -m unittest tests/test_g33_agent.py
python scripts/check_ready.py
```

## Resume the practice evaluations

Use the **real `hf` backend** on a GPU. Never substitute mock output or edit predictions by hand. If a chunk finishes in Colab, immediately copy its checkpoint ZIP from `submission/checkpoints/` to the same path locally, test it with `unzip -t`, and extract it at the project root. The ZIP contains its question slice, raw manifest, predictions, scores and trace. Keep the downloaded ZIP as a recovery copy.

For the existing `M3+A1`, seed 13 run, locally saved indexes are `0`–`4`. After checking whether index `5` exists in the old Colab runtime, run each missing index from `5` through `9` separately:

```bash
python scripts/evaluate_in_chunks.py run --group G33 --memory M3 --adapter A1 \
  --adapter-path adapters/a1 --split dev --seed 13 --backend hf \
  --chunk-size 10 --index 5
```

Change only `--index` for the next chunk. Do not rerun an index whose output is already present unless you have inspected and removed that specific incomplete output. After all ten chunks are local, merge them:

```bash
python scripts/evaluate_in_chunks.py merge --group G33 --memory M3 --adapter A1 \
  --adapter-path adapters/a1 --split dev --seed 13 --backend hf --chunk-size 10
```

Then complete the remaining practice combinations. Run the missing baseline seeds **42 and 2026 before their corresponding variants**, because their baseline token counts are used for efficiency scoring. For a stable GPU session, `python -m harness.evaluate --group G33 --memory M0 --adapter A0 --split dev --seed 42 --backend hf` is the direct official evaluator command. Use `scripts/evaluate_in_chunks.py` for recoverable runs if the runtime is short; see the script's `run` and `merge` options. Run M3+A0, M0+A1 and M3+A1 for every seed, passing `--adapter-path adapters/a1` for A1. Do not overwrite the completed M0+A0 seed 13 result.

After all 12 full practice runs exist:

```bash
python -m harness.summarize --group G33 --split dev
python -m harness.summarize --group G33 --split dev --latex > report/table_2x2.tex
bash scripts/run_ablation.sh adapters/a1
python -m harness.trace_export --group G33 --split dev
python scripts/build_dashboard.py --split dev
```

The ablation compares M3's default six recent user events with two events over all three seeds. Open `report/dashboard_dev.html` and save a screenshot as `report/dashboard_dev.png`. Record the ablation numbers in `report/ablation.txt` and use the actual run files to complete the report tables. `scripts/build_dashboard.py` refuses to render if practice runs are missing.

## Secret test and final package

The instructor's `secret_test_questions.jsonl` is **not in this folder**. Obtain that exact file through the course channel. Do not create substitute secret questions or train on them. Once available, run:

```bash
bash scripts/run_secret.sh /path/to/secret_test_questions.jsonl adapters/a1
```

That script runs all four versions and three seeds and exports the secret traces. If a Colab session cannot complete all runs, use the chunk wrapper with `--split test --questions /path/to/secret_test_questions.jsonl`, then merge and export traces. Do not submit partial or mock results as complete.

Complete `report/section.tex` from the actual 12 practice runs and ablation results, insert real member names and truthful contributions, compile it to `report/section.pdf`, and check the PDF visually. Update `MODEL_CARD.md` and `SUBMISSION.md` with a private repository link and accessible adapter link. Keep the course corpus and test data private; grant the TA repository and adapter access. Then run:

```bash
python scripts/check_ready.py
python scripts/build_final_bundle.py
```

Only call the package ready after the checker passes **and** TA access to the actual GitHub repository and adapter has been confirmed. `scripts/build_final_bundle.py` writes `../G33_Assignment3_submission.zip` only after the local gate passes. The working archive `../G33_assignment_handoff.zip` is for continuation; it is **not** the final Classroom submission.

## File map

- Original brief: `../QanoonArena_Assignment3_AI-4016.pdf`; original starter archive: `../QanoonArena-Starter.zip`.
- Test formats and fixed settings: `harness/FORMAT.md`, `harness/config.yaml`; practice and training questions: `harness/data/`; law documents: `harness/corpus/`.
- G33 implementation: `agent/`, `notebooks/G33_colab.ipynb`, `notebooks/G33_resume.ipynb`, `scripts/`.
- Model: `adapters/a1/`, `training_record.json`, `../G33_A1_training_artifacts.zip`, `MODEL_CARD.md`.
- Existing results and evidence: `results/`, `traces/`, `submission/`, `ERRORS.csv`.
- Report and packaging: `report/`, `MEMORY.md`, `DEVIATIONS.md`, `SUBMISSION.md`, `scripts/check_ready.py`.

The continuation archive can be rebuilt after local changes with `python scripts/build_handoff_archives.py`. It intentionally excludes the virtual environment and temporary render files, while keeping the project, Git history, adapter, results, traces and original course documents.
