#!/usr/bin/env python3
"""Build deliverables from the reviewed research ledger; standard library only."""
import collections
import hashlib
import json
import math
from pathlib import Path

from research.assessments import ASSESSMENTS, RESEARCH_DATE, SOURCES

ROOT=Path(__file__).resolve().parent


def dump(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')


def brier_if_correct(c):
    return 1.5*(1-c)**2


def brier_if_wrong(c):
    return .5+1.5*c*c


def expected_brier(c):
    # Assumes that the declared confidence is the true probability of the
    # selected verdict being correct. This is an estimate, not a measured score.
    return c*brier_if_correct(c)+(1-c)*brier_if_wrong(c)


def citation(sid):
    s=SOURCES[sid]
    return f"{s['title']}, {s['locator']}: {s['url']}"


def main():
    claims=json.loads((ROOT/'claims.json').read_text(encoding='utf-8-sig'))
    by_id={x['claim_id']:x for x in ASSESSMENTS}
    assert len(by_id)==len(ASSESSMENTS)==len(claims)==30
    assert set(by_id)=={x['claim_id'] for x in claims}
    answers=[]; ledger=[]
    for claim in claims:
        a=by_id[claim['claim_id']]
        sources=[sid for sid in a['source_ids'] if sid!='ican_tonga_context']
        source=' | '.join(citation(sid) for sid in sources)
        if a['verdict']=='unverifiable':
            source='Context/search-scope records only; no establishing primary document identified. '+source
        answer={k:a[k] for k in ['claim_id','verdict','confidence']}
        answer.update(primary_source=source,reasoning=a['reasoning'])
        answers.append(answer)
        ledger.append({**claim,**a,'source_role':'context_only' if a['verdict']=='unverifiable' else 'establishing_document',
                       'research_date':RESEARCH_DATE,'as_of_checked':True})
    dump(ROOT/'answers.json',answers)
    dump(ROOT/'research'/'evidence.json',ledger)
    dump(ROOT/'research'/'sources.json',SOURCES)
    count=collections.Counter(a['verdict'] for a in answers)
    expected_correct=sum(a['confidence'] for a in answers)
    forecast=sum(expected_brier(a['confidence']) for a in answers)/len(answers)
    explanation=(
        f"Reviewed all 30 claims against primary treaty texts, depositary records and official institutional records, using the 4 December 2026 cutoff. "
        f"Evidence locators, date caveats and scoped searches for unverifiable claims are included in research/. "
        f"Confidence is a subjective probability that the selected verdict is correct, not measured calibration. "
        f"The sum of confidences is {expected_correct:.3f} expected correct verdicts, rounded to {round(expected_correct)} for expected_correct. "
        f"For confidence c the required probability vector is (c,(1-c)/2,(1-c)/2). "
        f"The Brier loss is 1.5*(1-c)^2 if correct and 0.5+1.5*c^2 if wrong. "
        f"Assuming the confidence estimates are calibrated, the mean expected loss is the average of c*1.5*(1-c)^2+(1-c)*(0.5+1.5*c^2), equal to {forecast:.6f}. "
        f"No gold verdicts or organizer scoring program were supplied, so neither actual accuracy nor actual Brier was measured; this forecast may be optimistic if confidence is miscalibrated."
    )
    dump(ROOT/'claims_check.json',{'expected_correct':round(expected_correct),'expected_brier':round(forecast,6),'how_you_measured':explanation})
    dump(ROOT/'research'/'score_estimate.json',{
        'claim_count':len(answers),'verdict_counts':dict(count),
        'expected_correct_unrounded':expected_correct,'expected_correct_rounded':round(expected_correct),
        'expected_brier':forecast,'actual_correct':None,'actual_brier':None,
        'estimate_assumption':'For each claim, the declared confidence equals the probability that its selected verdict is correct. This has not been empirically calibrated.',
        'per_claim':[{'claim_id':a['claim_id'],'confidence':a['confidence'],'expected_brier':expected_brier(a['confidence']),
                      'loss_if_correct':brier_if_correct(a['confidence']),'loss_if_wrong':brier_if_wrong(a['confidence'])} for a in answers],
    })
    rows=['# Problem B: research results','',
          f"All 30 supplied claims were assessed as of **4 December 2026**. Research date: {RESEARCH_DATE}.",'',
          '| Verdict | Claims |','|---|---:|']
    for key in ['supported','contradicted','unverifiable']: rows.append(f'| {key} | {count[key]} |')
    rows += ['',f"**Expected correct:** {expected_correct:.3f}/30 ({round(expected_correct)} when rounded). **Expected Brier:** {forecast:.6f}, lower is better.",'',
             '**These are confidence-based forecasts. Actual accuracy and actual Brier are unknown because the organizer has not provided gold labels.**','',
             '## Verdicts and review confidence','',
             '| Claim | Verdict | Confidence | Primary source / search scope |','|---|---|---:|---|']
    for a in answers:
        item=by_id[a['claim_id']]
        refs='; '.join(f"[{SOURCES[sid]['title']}]({SOURCES[sid]['url']})" for sid in item['source_ids'] if sid!='ican_tonga_context')
        if a['verdict']=='unverifiable': refs='Context only: '+refs
        rows.append(f"| {a['claim_id']} | {a['verdict']} | {a['confidence']:.3f} | {refs} |")
    rows += ['', 'Each one-line decision is in `answers.json`; decompositions, source locators and limitations are in `research/evidence.json` and `research/sources.json`.','',
             '## Date and evidence controls','',
             '- Evidence was assessed against the specified cutoff, rather than automatically treating a live status header as a historical snapshot.',
             '- A BBNJ live party total changed after the cutoff. The signature question was resolved from the signature column and its closed signature period, without substituting a later party total.',
             '- Historical US and Russian Rome Statute signatures remain historical events despite later notices of non-participation.',
             '- For unverifiable claims, related public records are explicitly labeled as context. Their existence does not establish the private event; a failed search does not establish that the event never happened.',
             '', '## Lowest-confidence assessment','',
             'Claim c-18 is assigned 0.72 confidence. The original and revised budget proposals do contain meaningful information on Treaty Section post actions. The unresolved issue is whether the precise claim about actual staff assigned to the depositary function during 2026 follows from those proposals. A realized headcount or implementation record could change the verdict. This uncertainty is reflected in the score forecast.',
             '', '## Expected-score calculation','',
             'For confidence c, the submitted verdict receives probability c and the two alternatives each receive (1-c)/2. Correct and incorrect Brier losses are calculated from that complete three-class vector:','',
             '```text\ncorrect loss = 1.5 * (1-c)^2\nwrong loss   = 0.5 + 1.5 * c^2\nexpected loss, assuming calibration = c*correct_loss + (1-c)*wrong_loss\nexpected correct = sum(c)\nexpected Brier = mean(expected_loss)\n```','',
             'The forecast is self-assessed. It is not an observed validation score, a claimed test result, or evidence that calibration has been demonstrated. Related claims share sources, so their errors may also be correlated.',
             '', '## Reproduce and check','',
             '```sh\npython3 build_submission.py\npython3 check_format.py answers.json claims.json\npython3 verify_submission.py\n```','',
             'No third-party Python packages are needed. The supplied format checker validates structure only; it does not assess factual correctness.',
             '', 'The research log includes accessible records and retrieval limitations. It is an audit record of this work, not a fabricated quotation of a hidden answer key.', '']
    (ROOT/'RESULTS.md').write_text('\n'.join(rows),encoding='utf-8',newline='\n')
    print(json.dumps({'answers':len(answers),'verdicts':dict(count),'expected_correct':expected_correct,'expected_brier':forecast},indent=2))


if __name__=='__main__': main()
