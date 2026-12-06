# Problem A: The Reconciler

Offline company reconciliation using the agreed two-phase workflow:

1. Development: grouped training/validation/holdout split, feature extraction,
   model comparison, validation-F1 threshold selection, and one final holdout.
2. Submission: normalize new register files, retrieve candidate pairs, extract
   the same features, apply the saved model and threshold, and write matches.

See `SETUP.md` for the exact run command and offline prerequisites, and
`RESULTS.md` for measured accuracy, runtime, and limitations.

## Files

- `matches.csv`: predictions for the supplied registers, without a header.
- `claims.json`: expected precision, recall, and F1, based on the held-out sample.
- `run.sh`: single-command offline Linux entry point.
- `src/reconcile.py`: shared preprocessing, retrieval, features, and inference.
- `models/model.json`: fixed model, threshold, feature list, and model settings.
- `development/`: reproducible training, diagnostics, evaluation, and checks.
- `vendor/`, `wheels/`: pinned offline RapidFuzz runtime and original wheels.
- `check_format.py`: the organizer's original format checker, copied unchanged.

## Matching method

Normalization retains both full names and a core-name view, standardizes common
abbreviations and legal forms, handles city aliases, and preserves ambiguous
date readings. Missing metadata is represented separately from disagreement.
Addresses accidentally placed in the city column are handled conservatively.

Candidate retrieval combines exact compact names, distinctive tokens, fuzzy
first tokens, a fallback full-name trigram route, exact addresses, compatible
full dates, and bounded year/city blocks. Native RapidFuzz calls shortlist name
candidates. Exact-name and selected metadata candidates are retained outside
the ordinary top-12 name limit. Numeric registry-reference agreement supplies
an optional route and feature; it is never required, and differing references
do not exclude a pair. Numeric reference correspondence was observed in the
training examples rather than assumed from the brief.

The scorer uses 48 name, metadata, missingness, and interaction features.
Logistic regression was compared with compact boosted-tree models on the
same validation split. The winning model is exported as numeric JSON and
evaluated with standard-library Python, so scikit-learn is not required at
runtime. Exported and development-model probabilities are checked for agreement.

Every candidate above the validation-selected threshold is emitted. Multiple
correct matches are allowed. Record IDs identify output rows and deterministic
tie-breaking only; they are not predictive features. No sample labels or known
pair lookup are used during inference.

## Evaluation scope

The public key covers 2,500 A records and 1,649 true pairs. Blank B values mean
that the sampled A record has no correct match. Only predictions anchored to
the evaluated A records count toward sample precision; unsampled A predictions
are not automatically false positives. All true pairs, including those missed
by candidate retrieval, count toward recall.

Hidden-data performance is unknown. The sample confidence intervals quantify
sampling variability and do not account for a different hidden-data
distribution. The 90-second constraint was tested on the supplied data and
reported hardware; it is not a worst-case runtime guarantee for arbitrary input.

This folder is the Problem A component of the combined submission. Problem B
is included in the adjacent `Problem_B_Verifier/` folder; see the root README.
