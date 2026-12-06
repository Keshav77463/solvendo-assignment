"""Focused checks for parsing, candidate multiplicity, and inference invariants."""
import json
from pathlib import Path
import random
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.reconcile import normalize,dates,Retriever,candidate_features,probability,FEATURES

def row(rid,name='Example Industries Limited',**kwargs):
    return normalize(dict(record_id=rid,name=name,jurisdiction='GB',city='London',
                          address_line='12 Example Street, London',incorporated='2001-03-14',registry_ref='',**kwargs))

class PipelineTests(unittest.TestCase):
    def test_legal_and_abbreviation_views(self):
        a=row('x','Example Intl. Industries G.M.B.H.')
        b=row('y','EXAMPLE INTERNATIONAL INDS Aktiengesellschaft')
        self.assertEqual(a.core,b.core)
        self.assertNotEqual(a.suffix,b.suffix)
        self.assertEqual(row('x','Example Kabushiki Kaisha').core,'example')

    def test_ambiguous_and_partial_dates(self):
        self.assertEqual(dates('04/03/2001'),(2001,frozenset({(4,3),(3,4)})))
        self.assertEqual(dates('14 Mar 2001'),dates('2001-03-14'))
        self.assertEqual(dates('2001'),(2001,frozenset()))
        self.assertEqual(dates('31/02/1990'),(1990,frozenset()))
        self.assertEqual(dates(''),(0,frozenset()))

    def test_multiple_matches_and_id_invariance(self):
        model=json.loads((ROOT/'models'/'model.json').read_text())
        a=row('unseen-a'); bs=[row('unseen-b2'),row('unseen-b1'),row('other','Different Minerals Limited')]
        r=Retriever(bs,model['candidate_limit']); ids,xs=candidate_features(a,r)
        accepted={bs[i].rid for i,x in zip(ids,xs) if probability(x,model)>=model['threshold']}
        self.assertEqual(accepted,{'unseen-b1','unseen-b2'})
        self.assertEqual(len(ids),len(set(ids)))
        for x in xs: self.assertEqual(len(x),len(FEATURES))
        a2=row('completely-new-id'); ids2,xs2=candidate_features(a2,r)
        self.assertEqual((ids,xs),(ids2,xs2))
        reverse=Retriever(list(reversed(bs)),model['candidate_limit']); ids3,xs3=candidate_features(a,reverse)
        got={reverse.records[i].rid:probability(x,model) for i,x in zip(ids3,xs3)}
        expected={bs[i].rid:probability(x,model) for i,x in zip(ids,xs)}
        self.assertEqual(got,expected)

    def test_missing_fields_are_not_equal_evidence(self):
        a=normalize({'record_id':'a','name':'Example Limited'}); b=normalize({'record_id':'b','name':'Example Ltd'})
        ids,xs=candidate_features(a,Retriever([b],12)); x=dict(zip(FEATURES,xs[0]))
        for key in ['country_equal','city_equal','address_exact','year_equal','date_compatible','reference_equal']:
            self.assertFalse(x[key],key)

if __name__=='__main__': unittest.main()
