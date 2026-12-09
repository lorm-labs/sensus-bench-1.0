---
license: cc-by-4.0
language:
- en
pretty_name: SENSUS SFT v1.1
task_categories:
- text-generation
tags:
- mathematics
- education
- tutoring
- synthetic
- supervised-fine-tuning
size_categories:
- 1K<n<10K
configs:
- config_name: default
  data_files:
  - split: train
    path: train.jsonl
---

# SENSUS SFT v1.1

Lorm Labs | Dataset v1.1 | Package v1.3 | 26 October 2026

## Summary

SENSUS SFT is a set of 1,015 synthetic tutoring conversations for supervised
fine-tuning. Each conversation gives a mathematics question for grades 4 and 5,
what a learner did or said while working on it, and a target tutor reply. The
replies credit what the learner did correctly, tentatively name a likely
misconception, explain the relevant idea briefly and end with a next-step
question. This is the training data behind the recorded SENSUS Bench v1.0
supervised fine-tuning results. The matching evaluation kit is released
separately as SENSUS Bench v1 Evaluation.

The conversations are synthetic. They contain no individual student records.

## Files

- `train.jsonl`: all 1,015 training conversations (the only split).
- `recipe.json`: training and evaluation settings of the recorded runs.
- `TRAINING.md`: step-by-step reproduction on Fireworks.
- `LICENSE`: CC BY 4.0 notice and full legal code.
- `LICENSE-CODE`: MIT License for `verify.py`.
- `verify.py`: offline fingerprint and row-count check.
- `manifest.json`: release metadata and file fingerprints.
- `SHA256SUMS`: fingerprints of every other package file.

The SHA-256 fingerprint of `train.jsonl` is:

```
901bb013950c832c471fc2f9d3eaf9c912f6084b5655d9a3a4cbd29c472509e4
```

## Data fields

Each JSON Lines row has one field, `messages`, a list of three objects with
`role` and `content` strings, in this order:

| Role | Content |
|---|---|
| `system` | The same tutor instruction on every row. |
| `user` | `Question (grades 4 and 5; <standard>):`, the question and any options, then `What the student did and said:` and the learner's work, then a request to reply. |
| `assistant` | The target tutor reply, usually under 120 words. |

`<standard>` is a Common Core State Standards for Mathematics code.

```python
from datasets import load_dataset
training = load_dataset("json", data_files="train.jsonl", split="train")
assert len(training) == 1015
print(training[0]["messages"])
```

## Coverage

| Standard | Conversations |
|---|---|
| `4.NF.A.1` | 71 |
| `4.NF.A.2` | 82 |
| `4.NF.B.3` | 123 |
| `4.NF.B.4` | 88 |
| `4.NF.C.5` | 77 |
| `4.NF.C.6` | 78 |
| `4.NF.C.7` | 73 |
| `5.NBT.A.1` | 25 |
| `5.NBT.A.2` | 91 |
| `5.NBT.A.3` | 81 |
| `5.NBT.A.4` | 75 |
| `5.NBT.B.7` | 151 |
| **Total** | **1,015** |

The 1,015 conversations use 884 distinct questions. 131 questions appear in two
conversations, each with a different learner situation and target reply.

## Relation to the recorded experiments

The recorded runs trained on dataset v1.0 (SHA-256
`80517e14ef5f0a013516a4d5a024fc9525384fc2b64885fb65b9fc38027957d4`).
Version 1.1 holds the same 1,015 conversations in the same order. It differs
only in the topic label on the first line of 541 user messages, which it gives
as the standard code (for example `4.NF.A.1`), the format the other 474
conversations use. Every system message and target reply is byte-identical to
v1.0, and so is every question and learner description.

## Recorded results

Mean checklist score on the 76 SENSUS Bench v1 evaluation cases (0 to 1;
temperature 0, thinking off). Each training recipe ran twice.

| Base model | Untuned | Trained on SENSUS SFT (run 1, run 2) |
|---|---|---|
| Qwen3.8-27B | 0.290 | 0.811, 0.838 |
| Qwen3-14B | 0.278 | 0.706, 0.720 |
| Qwen3-8B | 0.239 | 0.647, 0.626 |

Expect a new run to land near these values rather than on them: the two
recorded runs of each recipe differ by up to 0.03. Scores come from two model
graders applied to a checklist; they are measurements of response quality on
these cases, not of student learning.

## Intended uses

- Supervised fine-tuning of language models to give short, diagnostic tutor
  replies to a learner's mathematical work.
- Reproducing and extending the SENSUS Bench v1.0 training results.
- Research on tutoring behaviour, misconception diagnosis and response style.

## Out-of-scope uses

- Use as a sole or validated source of mathematics instruction for children
  without independent review.
- Claims about student learning gains. No learning outcomes were measured.
- Treating the target replies as the only acceptable teaching approach.

## Limitations

- Coverage is narrow: grade 4 fractions and grade 5 place value and decimal
  operations, in English.
- Target replies follow one consistent style (credit, tentative diagnosis,
  brief explanation, closing question). Other valid teaching methods exist.
- Synthetic content may contain mathematical errors or unrealistic learner
  behaviour. Inspect the data for your use.
- The SENSUS Bench v1 evaluation cases are public, so they are not a hidden
  test. Use fresh cases for claims about generalization.

## License

Released under the Creative Commons Attribution 4.0 International License
(CC BY 4.0). You may share and adapt the dataset for any purpose, including
commercially, if you give appropriate credit to Lorm Labs, provide a link
to the license and indicate if changes were made. See `LICENSE`.

## Citation

```bibtex
@misc{lorm2026sensussft,
  title        = {{SENSUS SFT}: Synthetic Tutoring Conversations for Supervised Fine-Tuning},
  author       = {{Lorm Labs}},
  year         = {2026},
  version      = {1.1},
  howpublished = {\url{https://lorm.ai/datasets.html}},
  note         = {Dataset released under CC BY 4.0}
}
```

## Contact

Use the contact form at https://lorm.ai/contact.html
