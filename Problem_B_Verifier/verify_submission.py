#!/usr/bin/env python3
"""Independent schema, citation-role, provenance, and scoring-formula checks."""
import collections
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent


def brier(probabilities,label):
    return sum((p-int(i==label))**2 for i,p in enumerate(probabilities))


def main():
    claims=json.loads((ROOT/'claims.json').read_text(encoding='utf-8-sig'))
    answers=json.loads((ROOT/'answers.json').read_text(encoding='utf-8'))
    forecast=json.loads((ROOT/'claims_check.json').read_text(encoding='utf-8'))
    evidence=json.loads((ROOT/'research'/'evidence.json').read_text(encoding='utf-8'))
    sources=json.loads((ROOT/'research'/'sources.json').read_text(encoding='utf-8'))
    want={c['claim_id'] for c in claims}
    assert len(answers)==len(want)==30
    assert {a['claim_id'] for a in answers}==want
    assert len({a['claim_id'] for a in answers})==len(answers)
    assert {e['claim_id'] for e in evidence}==want
    for a,e in zip(answers,evidence):
        assert set(a)=={'claim_id','verdict','confidence','primary_source','reasoning'}
        assert a['claim_id']==e['claim_id'] and e['as_of']=='2026-12-04'
        assert isinstance(a['confidence'],(int,float)) and not isinstance(a['confidence'],bool)
        assert math.isfinite(a['confidence']) and .34<=a['confidence']<=1
        assert a['reasoning'].strip() and '\n' not in a['reasoning']
        assert len(e['components'])>=2 and e['as_of_checked'] is True
        assert all(sid in sources for sid in e['source_ids'])
        assert all(sources[sid]['url'].startswith('https://') for sid in e['source_ids'])
        if a['verdict']=='unverifiable':
            assert e['source_role']=='context_only' and 'Context/search-scope' in a['primary_source']
            assert e['evidence_limitation']
        else:
            assert e['source_role']=='establishing_document'
            assert 'Context/search-scope' not in a['primary_source']
    # Independently calculate the quadratic score using the actual probability
    # vectors, rather than testing only a rearrangement of the same formula.
    losses=[]
    for a in answers:
        c=a['confidence']; p=[c,(1-c)/2,(1-c)/2]
        assert math.isclose(sum(p),1)
        expected=c*brier(p,0)+(1-c)/2*brier(p,1)+(1-c)/2*brier(p,2)
        losses.append(expected)
    assert math.isclose(forecast['expected_brier'],sum(losses)/30,abs_tol=5.01e-7)
    assert forecast['expected_correct']==round(sum(a['confidence'] for a in answers))
    for c,correct,wrong in [(1,0,2),(.9,.015,1.715),(.7,.135,1.235)]:
        p=[c,(1-c)/2,(1-c)/2]
        assert math.isclose(brier(p,0),correct,abs_tol=1e-12)
        assert math.isclose(brier(p,1),wrong,abs_tol=1e-12)
    checked=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'check_format.py'),str(ROOT/'answers.json'),str(ROOT/'claims.json')],capture_output=True,text=True,encoding='utf-8',check=True)
    report={'claim_count':len(answers),'verdict_counts':dict(collections.Counter(a['verdict'] for a in answers)),
            'organizer_format_checker_passed':True,'scoring_formula_matches_pdf_examples':True,
            'all_claim_ids_covered_once':True,'unverifiable_context_is_labeled':True,
            'actual_accuracy_measured':False,'actual_brier_measured':False,
            'sha256':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in ['claims.json','answers.json','claims_check.json','check_format.py']},
            'checker_stdout':checked.stdout.strip().replace(str(ROOT/'answers.json'),'answers.json')}
    (ROOT/'research'/'verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(checked.stdout.strip()); print('PASS: independent coverage, evidence-role and Brier-vector checks.')


if __name__=='__main__': main()
