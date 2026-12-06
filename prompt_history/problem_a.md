# Problem A - reconstructed command-style work log

The commands below are paraphrased descriptions of the actual AI-assisted work.
The results come from the development runs. Some improvements were initiated
by the assistant; this is not a verbatim transcript.

## 1. Understand the problem

> First go through Problem A in the PDF. Explain the requirements, constraints,
> output format, and scoring method.

Identified the requirements: match companies across two registers, run offline
on one CPU core within 90 seconds, and optimize precision and recall through F1.

## 2. Inspect the supplied data

> Check register_a.csv, register_b.csv, and sample_key.csv. Look for missing
> fields, name variations, unmatched records, and multiple matches.

Found 50,000 records in each register. The sample key covers 2,500 A records
with 1,649 correct pairs. Some records have no match, while others have multiple
matches.

## 3. Set up reliable evaluation

> Separate training, validation, and final holdout records. Keep related records
> together so that information does not leak between the splits.

The final split contained:

- Training: 1,524 A records
- Validation: 501 A records
- Holdout: 475 A records

The holdout stayed separate from model and threshold selection.

## 4. Build an initial matcher

> Start with normalization, candidate retrieval, fuzzy name features, metadata,
> and logistic regression. Measure the initial results.

The early model achieved:

| Validation metric | Result |
|---|---:|
| Precision | 99.05% |
| Recall | 91.01% |
| F1 | 94.86% |

These figures belong to an earlier development iteration, rather than a rerun
of the final implementation.

## 5. Investigate the missed matches

> Precision looks good, but recall needs improvement. Check the training errors
> and find which correct pairs are being missed.

Candidate retrieval recall was only 93.62%. Diagnostics identified legal-form
variations, abbreviations, and pairs with different names but useful matching
metadata.

## 6. Improve candidate retrieval

> Improve the handling of legal suffixes and abbreviations. Add metadata
> retrieval routes, and make sure missing fields do not automatically reject
> a possible match.

Expanded normalization and added retrieval routes using addresses, compatible
dates, and year/city combinations.

## 7. Tune the matching model

> Try different logistic-regression settings and tune the decision threshold
> for validation F1. Compare the results with the first version.

The improved logistic model achieved:

| Validation metric | Result |
|---|---:|
| Precision | 97.04% |
| Recall | 95.07% |
| F1 | 96.05% |

## 8. Compare another model

> Compare logistic regression with a small boosted-tree model using the same
> split and features. Select the model using validation F1.

The selected boosted-tree model achieved:

| Validation metric | Result |
|---|---:|
| Precision | 99.08% |
| Recall | 93.91% |
| F1 | 96.43% |

This improved F1, with a trade-off between precision and recall.

## 9. Check and improve runtime

> Profile the implementation. Reduce candidate-scoring overhead and check that
> the complete command meets the single-core offline limit.

An early implementation took approximately 107.9 seconds. Native batched
shortlisting and a compact exported scorer brought the final run to
56.8 seconds.

## 10. Freeze the model and evaluate the holdout

> Save the selected model, preprocessing configuration, and threshold. Evaluate
> the final holdout once, without adjusting the model afterward.

Final holdout results:

| Metric | Result |
|---|---:|
| Precision | 98.60% |
| Recall | 92.13% |
| F1 | 95.25% |

## 11. Generate and verify the submission

> Generate matches.csv, run the supplied format checker, and test the packaged
> implementation on Linux with networking disabled.

Produced 30,392 matching pairs. The format checker passed, and the packaged
copy reproduced identical output in 59.1 seconds.

The final model comparisons, holdout metrics, runtime details, and checks are
recorded in [RESULTS.md](../Problem_A_Reconciler/RESULTS.md) and
[development/](../Problem_A_Reconciler/development/).
