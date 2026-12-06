# Measured results

The final model and threshold were selected using training and validation only. The final holdout was opened once after selection. No retraining or threshold adjustment followed that evaluation.

| Metric | Validation | Final holdout |
|---|---:|---:|
| Precision | 99.08% | 98.60% |
| Recall | 93.91% | 92.13% |
| F1 | 96.43% | 95.25% |
| Candidate Recall | 97.10% | 98.03% |

Final holdout: 475 A records, 305 true pairs; 281 true positives, 4 false positives, and 24 false negatives.

A-record bootstrap 95% intervals (2,000 resamples, fixed model):
- Precision: 97.09% to 99.67%.
- Recall: 89.08% to 95.08%.
- F1: 93.49% to 96.87%.

## Runtime and output

- Input: 50,000 A records and 50,000 B records.
- Output: 30,392 unique pairs, without a header.
- Candidate pairs scored: 877,270.
- Complete command wall time: **56.758 seconds**, including Python startup and all reading/writing.
- Python matcher wall time: 56.245 seconds.
- One CPU core, explicitly pinned; 11th Gen Intel(R) Core(TM) i3-1115G4 @ 3.00GHz.
- Ubuntu 24.04 / WSL2, CPython 3.12.3; Linux network namespace with no network routes.
- Peak child memory: 177.0 MiB.
- The organizer's format checker passed. A separate check verified unique pairs and membership of every output ID in its source file.
- Independent evaluation of the actual Linux output matches training, validation, and holdout TP/FP/FN counts from development exactly.

## Selected model

- gradient_boosting: 80 trees, maximum depth 3, minimum leaf size 10, learning rate 0.1.
- Threshold: 0.711125727319931, selected for validation F1.
- Exported scorer maximum probability discrepancy from scikit-learn: 2.22e-16.
- Shared preprocessing and 48 features; numeric JSON model, without scikit-learn or NumPy at inference.
- Best logistic-regression validation F1: 96.05%; selected boosted-tree validation F1: 96.43%.
- The naive core-name similarity >= 0.90 baseline achieved 76.34% validation F1 on the same final candidate set.

## Measurement and limitations

The 2,500 labeled A records were split by grouped SHA-256 assignment into 1,524 training, 501 validation, and 475 final-holdout records. Known shared B matches and equal normalized core names with equal known jurisdiction were grouped; initially inspected key examples were training-only. Eight logistic and three boosted-tree settings were compared using training and validation only, and the threshold was selected for validation F1. The exported 80-tree model and threshold were frozen before the one-time holdout evaluation. On the holdout, the actual matches.csv contains 281 true positives, 4 false positives, and 24 false negatives against 305 true pairs. Precision excludes unsampled A rows; recall includes true pairs missed by candidate retrieval. An independent set-based evaluation of the emitted CSV agrees with the cached-feature evaluation. Reported expectations equal observed holdout scores, not a claim of known hidden-data performance. A 2,000-replicate A-record bootstrap gives the uncertainty intervals recorded in RESULTS.md; distribution shift and unknown entity dependencies are additional limitations.

Candidate retrieval missed 6 of the 305 true holdout pairs. Scoring rejected another 18 retrieved true pairs. These losses are included in reported recall. The system emits multiple matches when appropriate and does not enforce one-to-one assignment.

The final holdout was not used to select a different model, adjust the threshold, add rules, or repair individual matches. The confidence intervals describe A-record sampling variation only; they do not guarantee hidden-set performance, account fully for unidentified duplicate-company dependence, or quantify distribution shift.

Normalization is designed around Latin-script company names present in the supplied registers. Completely unrelated names with sparse corroborating metadata remain difficult. Runtime is measured on the supplied files and hardware; pathological blocks or slower CPUs can take longer.

This folder is the Problem A component of the combined submission. Problem B is included in the adjacent Problem_B_Verifier folder.
