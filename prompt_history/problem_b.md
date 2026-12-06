# Problem B - reconstructed command-style work log

The commands below are paraphrased descriptions of the actual AI-assisted work.
They are not a verbatim transcript or evidence of measured accuracy against
gold answers.

## 1. Understand the problem

> First go through Problem B in the PDF. Explain the task, required files,
> verdict categories, and confidence scoring.

Identified the requirements: assess 30 claims using primary documents, respect
each claim's as_of date, and submit verdicts with honest confidence.

## 2. Inspect the supplied files

> Read claims.json and the format checker. Check the fields required in
> answers.json and claims_check.json.

Confirmed that every claim needs one answer containing:

- Claim ID
- Verdict
- Confidence
- Primary source
- One-line reasoning

The checker requires `confidence`; the PDF example's `confiddence` is a typo.

## 3. Break down each claim

> Separate each statement into its entities, actions, dates, numbers, and
> qualifiers. Identify exactly what needs verification.

Distinguished terms such as signed, ratified, acceded, and entered into force.
Also checked whether statements asserted an exact count, a historical event,
or a private action.

## 4. Locate the primary documents

> Find the official document that establishes each fact. Use news reports only
> to help locate the original evidence.

Consulted UN treaty records, treaty texts, depositary notifications, WTO
accession records, and NATO membership records. Recorded document titles,
URLs, and relevant sections.

## 5. Check the specified date

> Verify each claim as of 4 December 2026. Check whether current pages contain
> changes that occurred after that date.

A live BBNJ party total changed after the cutoff. The assessment therefore
distinguished dated actions and signature counts from later updates to the
live page.

## 6. Investigate misleading wording

> Recheck statements that sound correct but may confuse categories, dates,
> or document wording.

Important distinctions included:

- Signatories versus states parties.
- Accession versus ratification.
- A treaty's entry-into-force formula versus its eventual calendar date.
- A historical withdrawal versus the total withdrawal history by the cutoff.

These distinctions affected several verdicts.

## 7. Review claims about private events

> Check whether public documents establish the alleged private assessments,
> discussions, annexes, or withdrawn drafts.

Related documents sometimes established the surrounding context without
proving the particular private event. Those gaps were recorded explicitly.
An unsuccessful search was not treated as proof that an event never happened.

## 8. Examine the staffing claim more carefully

> Recheck c-18 using the UN budget documents. Determine whether they establish
> an actual staffing reduction or only proposed post changes.

The revised budget material contained meaningful proposed post changes.
However, it did not settle the precise claim about actual staff assigned to
the depositary function during 2026.

The assessment remained unverifiable, with reduced confidence of 0.72.

## 9. Assign verdicts and confidence

> Assign the final verdict for every claim. Base confidence on the strength of
> the evidence and any remaining interpretation or access gaps.

The completed assessment contained:

| Verdict | Count |
|---|---:|
| Supported | 12 |
| Contradicted | 12 |
| Unverifiable | 6 |

Confidence varied across claims. It was not presented as empirically calibrated.

## 10. Calculate the expected score

> Calculate expected correct answers and expected Brier using the required
> probability distribution. Clearly distinguish estimates from measured results.

For confidence c, the probabilities are:

```text
Selected verdict: c
Each alternative: (1-c)/2
```

The calculation used:

```text
Correct loss = 1.5 * (1-c)^2
Wrong loss   = 0.5 + 1.5 * c^2

Expected loss = c * correct loss + (1-c) * wrong loss
```

The resulting forecasts were:

| Estimate | Value |
|---|---:|
| Expected correct, before rounding | 29.055 |
| Expected correct, submitted | 29 |
| Expected Brier | 0.056624 |

Actual accuracy and Brier remain unknown because no gold answers were supplied.

## 11. Generate and verify the submission

> Generate answers.json and claims_check.json. Check that all 30 claims appear
> exactly once and that the supplied format checker passes.

Representative validation command:

```sh
python3 check_format.py answers.json claims.json
```

The checker passed. Separate checks verified claim coverage, confidence ranges,
evidence-role labels, and Brier arithmetic. A clean Linux rebuild reproduced
the submitted JSON files exactly.

Source locators, scoped searches, confidence limitations, and forecast
calculations are recorded in [research/](../Problem_B_Verifier/research/) and
[RESULTS.md](../Problem_B_Verifier/RESULTS.md).
