# Solvendo Internship 2026 - Two Problems

Submission by Keshav Sachdeva. Both problem folders contain their required
answer files, expected-score files, implementation or research records, and
the original format checkers.

## Repository layout

```text
.
├── Problem_A_Reconciler/
│   ├── matches.csv
│   ├── claims.json
│   ├── run.sh
│   ├── SETUP.md
│   ├── src/
│   ├── models/
│   ├── development/
│   ├── vendor/
│   └── wheels/
├── Problem_B_Verifier/
│   ├── answers.json
│   ├── claims_check.json
│   ├── claims.json
│   └── research/
├── verification/
├── prompt_history/
│   ├── README.md
│   ├── problem_a.md
│   └── problem_b.md
├── verify_repo.py
├── package_repo.py
└── SUBMISSION_CHECKLIST.md
```

## Problem A - The Reconciler

The implementation separates grouped model development from submission
inference. Runtime normalizes two registers, retrieves candidate pairs through
several routes, extracts shared features, applies the saved model and threshold,
and writes a headerless CSV. Multiple matches are allowed.

From `Problem_A_Reconciler/`, run:

```sh
./run.sh /path/to/register_a.csv /path/to/register_b.csv /path/to/matches.csv
```

The bundled native RapidFuzz dependency supports standard CPython 3.10-3.14 on
Linux x86-64 with glibc 2.27 or newer. Runtime requires no internet, pip install,
sample key, NumPy, scikit-learn, retraining, or threshold tuning. The launcher
pins execution to one allowed CPU core. See
[SETUP.md](Problem_A_Reconciler/SETUP.md) for complete prerequisites and commands.

| Measured final holdout result | Value |
|---|---:|
| A records held out from training and tuning | 475 |
| Precision | 98.60% |
| Recall | 92.13% |
| F1 | 95.25% |
| Complete single-core offline run | 56.758 seconds |
| Packaged clean-unpack replay | 59.064 seconds |
| Output pairs for the supplied registers | 30,392 |

Timings were measured with Ubuntu 24.04 / WSL2, CPython 3.12.3 and an Intel
Core i3-1115G4, with networking disabled. Hidden-set accuracy and runtime on
other hardware are unknown. See [the detailed results](Problem_A_Reconciler/RESULTS.md).

## Problem B - The Verifier

All 30 claims were decomposed and assessed against primary records as of
**4 December 2026**. Each answer includes a verdict, confidence, source citation
and one-line decision. The evidence ledger records source roles, date caveats
and unresolved gaps.

| Assessment | Count |
|---|---:|
| Supported | 12 |
| Contradicted | 12 |
| Unverifiable | 6 |

The confidence-based forecast is **29 expected correct answers** (29.055 before
rounding) and **0.056624 expected Brier**. These are subjective forecasts;
actual correctness and actual Brier were not measured because no gold answers
were supplied. Claim c-18 has the lowest confidence, 0.72, with its staffing
evidence limitation documented. See [the detailed results](Problem_B_Verifier/RESULTS.md).

## AI-assistance record

The [prompt_history/](prompt_history/) folder contains reconstructed,
command-style work logs for both problems. These summarize the actual
AI-assisted decisions, experiments and checks. They are clearly labeled as
paraphrases rather than verbatim original messages or a complete terminal log.

## Verify the submitted files

From the repository root, using standard-library Python:

```sh
python3 verify_repo.py
```

This runs both organizer format checkers, verifies saved output/model hashes,
checks Problem B's coverage and expected-score arithmetic, confirms offline
runtime files are present, and checks the Linux launcher line endings. It
does not recalculate hidden scores or repeat the full matching benchmark.

Problem A's original registers and sample key are external inputs and are not
bundled. Their input hashes and development results remain in its audit files.
Reproduction instructions explain how to supply the original data separately.

## Share the submission

The brief accepts one repository link or one archive containing both problem
folders. This repository is the combined submission. To regenerate the ZIP:

```sh
python3 package_repo.py --output ../Keshav.zip
```

The GitHub repository is [Keshav77463/solvendo-assignment](https://github.com/Keshav77463/solvendo-assignment). Clone and verify it with:

```sh
git clone https://github.com/Keshav77463/solvendo-assignment.git
cd solvendo-assignment
python3 verify_repo.py
```

Binary runtime dependencies and saved artifacts are committed directly;
Git LFS is not required. The original third-party license is included under
Problem A. No additional license is imposed on the author's work.
