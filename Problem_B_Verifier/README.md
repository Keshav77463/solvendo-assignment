# Problem B: The Verifier

This folder contains the completed 30-claim assessment using the agreed workflow:
decompose the claim, locate primary records, check the specified date, select a
verdict, assign honest confidence, and calculate a confidence-based expected
Brier score.

- `answers.json`: the required 30 answers, in the organizer's input order.
- `claims_check.json`: expected correct verdicts, expected Brier, and methodology.
- `RESULTS.md`: verdict summary, review confidence, date controls and limitations.
- `claims.json`, `check_format.py`: original organizer inputs, unchanged.
- `research/assessments.py`: reviewed decompositions, source locators and decisions.
- `research/evidence.json`: per-claim audit trail, including unresolved gaps.
- `research/sources.json`: primary-source URLs, exact locators, roles and date notes.
- `research/search_log.json`: scoped searches, documents examined and access gaps.
- `research/score_estimate.json`: reproducible per-claim expected-loss calculation.
- `research/verification.json`: format, coverage and scoring-formula checks.

Rebuild and verify with standard-library Python 3:

```sh
python3 build_submission.py
python3 verify_submission.py
```

The answer schema uses `confidence`, as required by the supplied checker. The
PDF's example contains the spelling `confiddence`, which is not accepted as a
replacement by that checker.

Primary records establish the supported/contradicted decisions. Related records
for unverifiable claims are explicitly context only. Current treaty-status pages
are not represented as archived snapshots of the claim date.

No gold answers were supplied. Expected scores are subjective, confidence-based
forecasts; actual correctness and actual Brier remain unknown. Factual review
requires reading the cited primary evidence; the format checker cannot do that.

This folder is the Problem B component of the combined submission. Problem A
is included in the adjacent `Problem_A_Reconciler/` folder; see the root README.
