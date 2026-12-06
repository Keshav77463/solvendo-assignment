"""Training-only error diagnostics; never prints held-out examples."""
import collections
import csv
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.reconcile import load_records,probability,Retriever,candidate_features
from development.train import load_key

data=Path(sys.argv[1]); a={r['record_id']:r for r in csv.DictReader((data/'register_a.csv').open(encoding='utf-8'))}; b={r['record_id']:r for r in csv.DictReader((data/'register_b.csv').open(encoding='utf-8'))}
truth,_=load_key(data/'sample_key.csv'); splits=json.loads((ROOT/'development'/'split_manifest.json').read_text()); d=np.load(ROOT/'development'/'features.npz')
retrieved=collections.defaultdict(set)
for aid,bid in zip(d['aid'],d['bid']): retrieved[str(aid)].add(str(bid))
missing=[]
for aid in truth:
    if splits[aid]!='train': continue
    for bid in truth[aid]-retrieved[aid]: missing.append((aid,bid))
print('TRAINING RETRIEVAL MISSES',len(missing))
for aid,bid in missing[:60]: print(json.dumps([a[aid],b[bid]],ensure_ascii=False))
model=json.loads((ROOT/'models'/'model.json').read_text()); train=d['split']=='train'
p=np.array([probability(x,model) for x in d['x'][train]]); y=d['y'][train]; aids=d['aid'][train]; bids=d['bid'][train]
print('TRAINING FALSE NEGATIVES')
ids=np.flatnonzero((y==1)&(p<model['threshold']))
for i in ids[:40]: print(float(p[i]),json.dumps([a[str(aids[i])],b[str(bids[i])]],ensure_ascii=False))
print('TRAINING FALSE POSITIVES')
ids=np.flatnonzero((y==0)&(p>=model['threshold']))
for i in ids[:25]: print(float(p[i]),json.dumps([a[str(aids[i])],b[str(bids[i])]],ensure_ascii=False))
