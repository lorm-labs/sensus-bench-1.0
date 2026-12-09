# Reproduce SENSUS SFT v1.1

Dataset v1.1 | Package v1.3 | 26 October 2026

## 1. Verify the download

Download every package file into one folder and run `python3 verify.py` there.
Expected output: `Verified: 1015 conversations` and the full SHA-256.
This check is offline and starts no training job.

## 2. Inspect the conversations

Open `train.jsonl` or load it with a JSON Lines reader. Each line is a complete
conversation with system instruction, learner evidence and target reply.
Keep the file unchanged for reproduction. Do not combine its lines into
one JSON array. Inspect `recipe.json` before choosing a training configuration.

## 3. Configure supervised fine-tuning on Fireworks

Sign in to your own Fireworks account and select its supervised fine-tuning
workflow. Upload `train.jsonl`, choose the base model and, where supported,
use these recorded settings:

| Setting | Value |
|---|---|
| Method | Supervised fine-tuning |
| Adapter | LoRA |
| Rank | 32 |
| Epochs | 8 |
| Learning rate | 0.0003 |
| Training examples | 1,015 |
| Other settings | Service defaults for the base model |

Recorded model identifiers:

- 8B: `accounts/fireworks/models/qwen3-8b`
- 14B: `accounts/fireworks/models/qwen3-14b`
- 27B: `accounts/fireworks/models/qwen3p8-27b`

These are historical identifiers. If the original model or setting is no
longer available, record the replacement and label the experiment as an
adaptation. Review current service pricing and effective settings before
starting a job. Training incurs charges in your own account.

Expected input acceptance: 1,015 chat examples. Expected output: a completed
training job and usable adapter/model artifact in your account. A submitted
job or billed request alone is not a completed run. Record the dataset hash,
model version, full effective configuration and logs.

## 4. Evaluate with SENSUS Bench v1

Download the SENSUS Bench v1 Evaluation kit and follow its README:

1. Deploy your trained model and generate one reply per evaluation case with
   `sample.py` (temperature 0, maximum 900 output tokens, thinking off). The
   prompts use the same system and user format as training.
2. Grade the replies with `grade.py`, which applies the two-grader checklist
   method of the recorded results.
3. Compare your mean score with the recorded runs in the dataset card.

The kit also contains the recorded replies and grades of the published models,
so you can check your grader setup against ours before grading your own model.

## 5. Report the experiment

Include the training-file hash, base model, effective training and generation
settings, evaluation definition, grader models, completion status and all
repeated runs. Distinguish exact-data reproduction from experiments with
updated infrastructure or a different evaluation set.

Explore the SENSUS Duel, Evaluation Cases, Results and Method pages before training.
Future releases will expand the concepts and subject coverage.
