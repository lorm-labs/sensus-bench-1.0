<p align="center">
  <img src="assets/banner.png" alt="SENSUS Bench 1.0: can a model read a learner's reasoning?" width="820">
</p>

<p align="center">
  <a href="https://lorm.ai/research/teaching-models-to-read-learner-reasoning"><img src="https://img.shields.io/badge/paper-lorm.ai-366D98" alt="Paper"></a>
  <a href="https://huggingface.co/datasets/Lorm-Labs/sensus-bench-v1"><img src="https://img.shields.io/badge/dataset-Hugging%20Face-366D98" alt="Hugging Face dataset"></a>
  <a href="https://huggingface.co/spaces/Lorm-Labs/sensus-bench-v1"><img src="https://img.shields.io/badge/play-Duel-366D98" alt="Play Duel"></a>
  <a href="evaluation/eval.jsonl"><img src="https://img.shields.io/badge/evaluation%20cases-76-366D98" alt="76 evaluation cases"></a>
  <a href="training/train.jsonl"><img src="https://img.shields.io/badge/training%20conversations-1%2C015-366D98" alt="1,015 training conversations"></a>
  <br>
  <a href="https://github.com/lorm-labs/sensus-bench-1.0/releases"><img src="https://img.shields.io/badge/release-1.0-366D98" alt="Release 1.0"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/data-CC%20BY%204.0-366D98" alt="Data license: CC BY 4.0"></a>
  <a href="LICENSE-CODE"><img src="https://img.shields.io/badge/code-MIT-366D98" alt="Code license: MIT"></a>
</p>

SENSUS Bench 1.0 tests how well a model responds to a learner's written work on 4th and 5th grade
fractions and decimals.

The model sees a math question along with the learner's work and explanation, then writes a reply. A good
reply credits what the learner got right, suggests where the mistake probably is, explains the idea
briefly and ends with a question the learner can answer. Each of the 76 cases comes with a checklist
for the reply, and two model graders score the reply against it. The release also holds
1,015 synthetic training conversations for fine-tuning.

<p align="center">
  <img src="assets/example.png" alt="One evaluation case with the replies of untuned Qwen3.8-27B and the version trained by Lorm, and the checklist marks for each" width="820">
</p>

<p align="center"><sub>In this example, untuned Qwen3.8-27B gives away the answer and meets 2 of the 7 checks on the checklist. The version trained by Lorm helps the learner find the mistake and meets all 7.</sub></p>

Qwen3.8-27B trained by Lorm scores 0.838 in the second of two training
runs and 0.811 in the first. Untuned Qwen3.8-27B scores 0.290, and the highest-scoring
general-purpose model tested scores 0.525. The
[paper](https://lorm.ai/research/teaching-models-to-read-learner-reasoning) has the method, the
results and the limits. In the banner, "Generic tutor data" (0.445) is Qwen3.8-27B fine-tuned on a control set of 1,012 generic tutor replies.

## Dataset

Access the dataset either here on GitHub or on Hugging Face.

- **GitHub:** [`training/train.jsonl`](training/train.jsonl) has the 1,015 training conversations and
  [`evaluation/eval.jsonl`](evaluation/eval.jsonl) has the 76 evaluation cases.
- **Hugging Face:** [Lorm-Labs/sensus-bench-v1](https://huggingface.co/datasets/Lorm-Labs/sensus-bench-v1)
  loads with the `datasets` library.

To load from Hugging Face:

```python
from datasets import load_dataset

cases = load_dataset("Lorm-Labs/sensus-bench-v1", "evaluation", split="test")      # 76 cases
training = load_dataset("Lorm-Labs/sensus-bench-v1", "training", split="train")    # 1,015 conversations
```

No evaluation question appears in the training data. Do not train on the evaluation cases.

## Get Started

This repository holds the benchmark: the 76 evaluation cases, the scripts that generate and grade
replies, the recorded replies and grades of the eight published models, and the training
conversations with their recipe.

### Quickstart

Clone this repository and run these commands from `evaluation/`. They need Python 3 and nothing
else. This example calls no model and needs no API keys:

```bash
git clone https://github.com/lorm-labs/sensus-bench-1.0.git
cd sensus-bench-1.0/evaluation
python3 verify.py
python3 grade.py --check-recorded
```

Expect `Verified: 76 evaluation cases; all release files match manifest and checksums` from
`verify.py`. `grade.py --check-recorded` recomputes the published scores from the recorded grades
and prints one line for each model, starting with
`qwen3.8-27b-sensus-sft: 76 cases, mean 0.838, passes 24`.

## What's in the Repository

- `evaluation/` holds the 76 cases (`eval.jsonl`), `sample.py`, `grade.py`, and the recorded replies
  and grades of the eight published models (`recorded/`). Its [README](evaluation/README.md) defines
  the fields of `eval.jsonl`.
- `training/` holds the 1,015 training conversations (`train.jsonl`), the recorded training settings
  (`recipe.json`) and the steps to train ([TRAINING.md](training/TRAINING.md)).

Each folder is a complete package with its own license files, manifest and `verify.py`.

## The Scripts

Run the evaluation scripts from `evaluation/` and the training check from `training/`.

| Command | What It Does |
|---|---|
| `python3 verify.py` | Check every file in the folder against its published fingerprints, offline |
| `python3 grade.py --check-recorded` | Recompute the published scores from the recorded grades, offline |
| `python3 sample.py --model <your-model> --out replies.jsonl` | Generate one reply for each of the 76 cases from an OpenAI-compatible endpoint |
| `python3 grade.py --replies replies.jsonl --out grades.jsonl` | Grade the replies with the two graders |

## Keys

`verify.py` and `grade.py --check-recorded` call no model and need no key.

| Step | Model | Key It Needs by Default |
|---|---|---|
| `sample.py` | the model you are scoring (`--model`) | `FIREWORKS_API_KEY`, for the default Fireworks endpoint. `--url` picks another endpoint and `--key-env` another key variable |
| `grade.py --replies` | the two graders, `claude-opus-5-5` and `gpt-6.1-sol` (the second at medium reasoning effort) | `ANTHROPIC_API_KEY` and `OPENAI_API_KEY` |

Both scripts send a key only to the endpoint they name and refuse a redirect.

## Score Your Model

```bash
cd evaluation
python3 sample.py --model <your-model> --out replies.jsonl
python3 grade.py --replies replies.jsonl --out grades.jsonl
```

`sample.py` uses temperature 0, at most 900 output tokens and thinking off, the settings of the
recorded Qwen rows. The paper gives the settings of the other rows.

Grading 76 replies takes 152 grader calls when every call succeeds. A checklist line counts only if
both graders mark it met, and a serious error marked by either grader scores the reply 0. If you
grade with other models, report which ones. A score from other graders is not comparable with the
scores below.

## Train Your Model

Each row of `training/train.jsonl` has one field, `messages`: the tutor instruction, the question with
the learner's work and explanation, and the target reply. The recorded runs used LoRA rank 32, 8
epochs and a learning rate of 0.0003. [TRAINING.md](training/TRAINING.md) gives the steps and
[`recipe.json`](training/recipe.json) the settings.

The recorded runs trained on version 1.0 of the training data. Version 1.1, released here, holds the
same 1,015 conversations and changes only the topic label of 541 user messages. See the
[training README](training/README.md).

## Results

Mean checklist score on the 76 cases, from 0 to 1. A reply passes when it meets every line of its
checklist and no grader marks a serious error.

| Model | Mean Score | Passes |
|---|---|---|
| Qwen3.8-27B Trained by Lorm | 0.838 | 24 |
| Qwen3-14B Trained by Lorm | 0.720 | 14 |
| Qwen3-8B Trained by Lorm | 0.626 | 7 |
| GPT-6 Sol | 0.525 | 0 |
| Opus 5.5 | 0.461 | 0 |
| Nemotron 3 Ultra (NVIDIA) | 0.356 | 0 |
| Kimi K3 | 0.331 | 0 |
| Qwen3.8-27B Untuned | 0.290 | 0 |

The rows marked Trained by Lorm are fine-tuned on the training conversations. For the Opus 5.5 row, Fable 5.1
replaced Opus 5.5 as the first grader, so no model graded its own replies. Each training recipe ran
twice and the two runs differed by up to 0.03. Expect a rerun to differ by about as much.

## Dataset Disclaimer

All learners, questions and replies in this dataset are synthetic. The dataset contains no individual
student records.

## Cite

Use [CITATION.cff](CITATION.cff), or cite the paper:

```bibtex
@techreport{wang2026sensus,
  title       = {Teaching Models to Read and Respond to a Learner's Reasoning: SENSUS Bench and an Open SFT Dataset for Grade 4 and 5 Fraction and Decimal Errors},
  author      = {Wang, Karen},
  institution = {Georgetown University},
  year        = {2026},
  month       = nov,
  url         = {https://lorm.ai/research/teaching-models-to-read-learner-reasoning}
}
```

The citations for the training data and the evaluation kit are in the two folders' READMEs.

## License

The data in both folders is under [CC BY 4.0](LICENSE). The scripts are under the
[MIT License](LICENSE-CODE). See [NOTICE](NOTICE) for what each covers. Recorded replies of
third-party models are included as evaluation outputs, and their use may also be subject to the
terms of those models' providers.

## Contact

Use the contact form at https://lorm.ai/contact.html
