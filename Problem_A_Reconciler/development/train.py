#!/usr/bin/env python3
"""Reproduce grouped development and a separately gated final holdout evaluation."""
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key] = '1'
import argparse
import collections
import csv
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import precision_recall_curve

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.reconcile import FEATURES,VERSION,Retriever,candidate_features,load_records,probability,preprocessing_config


def save(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2)+'\n',encoding='utf-8')


def load_key(path):
    truth = collections.defaultdict(set)
    order = []
    with open(path,encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            aid,bid = row['a_record_id'],row['b_record_id']
            if aid not in truth: order.append(aid)
            if bid: truth[aid].add(bid)
            else: truth[aid]
    return dict(truth),order


def split_groups(truth,order,records):
    parent = {a:a for a in truth}
    def find(a):
        while parent[a]!=a:
            parent[a]=parent[parent[a]]; a=parent[a]
        return a
    def union(a,b):
        a,b=find(a),find(b)
        if a!=b: parent[max(a,b)]=min(a,b)
    seen_b,seen_name = {},{}
    for aid,bids in truth.items():
        for bid in bids:
            if bid in seen_b: union(aid,seen_b[bid])
            seen_b[bid]=aid
        a=records[aid]
        if a.compact and a.country:
            key=(a.compact,a.country)
            if key in seen_name: union(aid,seen_name[key])
            seen_name[key]=aid
    groups=collections.defaultdict(list)
    for aid in truth: groups[find(aid)].append(aid)
    # Initial file inspection displayed the first 35 key lines. Their groups are
    # explicitly training-only, so no inspected examples enter the final holdout.
    inspected=set(order[:35])
    result={}
    for ids in groups.values():
        token='|'.join(sorted(ids))
        u=int(hashlib.sha256(('solvendo-v1|'+token).encode()).hexdigest()[:12],16)/16**12
        split='train' if inspected.intersection(ids) or u<.6 else ('validation' if u<.8 else 'holdout')
        result.update({aid:split for aid in ids})
    return result


def metrics(y,p,denominator,threshold):
    pred=p>=threshold
    tp=int(np.sum(pred & (y==1))); fp=int(np.sum(pred & (y==0)))
    fn=int(denominator-tp)
    return {'true_positive':tp,'false_positive':fp,'false_negative':fn,
            'precision':tp/(tp+fp) if tp+fp else 0,'recall':tp/denominator if denominator else 0,
            'f1':2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0,
            'candidate_recall':int(np.sum(y))/denominator if denominator else 0,
            'candidate_pairs':len(y),'true_pairs':denominator,'predicted_pairs':int(np.sum(pred))}


def best_threshold(y,p,total):
    order=np.argsort(-p,kind='stable'); scores=p[order]; ys=y[order]
    tp=np.cumsum(ys); k=np.arange(1,len(ys)+1)
    valid=np.r_[scores[:-1]!=scores[1:],True]
    f=2*tp/(k+total)
    f[~valid]=-1
    index=int(np.argmax(f))
    # Midpoint preserves this decision set without anchoring to a training row.
    t=float((scores[index]+scores[index+1])/2) if index+1<len(scores) else float(scores[index])
    return t,float(f[index])


def build_cache(data,limit):
    a=load_records(data/'register_a.csv'); b=load_records(data/'register_b.csv')
    truth,order=load_key(data/'sample_key.csv')
    lookup={r.rid:r for r in a}; splits=split_groups(truth,order,lookup)
    save(ROOT/'development'/'split_manifest.json',splits)
    retriever=Retriever(b,limit)
    xs=[]; ys=[]; aids=[]; bids=[]; split=[]
    for j,aid in enumerate(sorted(truth)):
        ids,features=candidate_features(lookup[aid],retriever)
        for i,x in zip(ids,features):
            xs.append(x); ys.append(int(b[i].rid in truth[aid])); aids.append(aid); bids.append(b[i].rid); split.append(splits[aid])
        if j%500==0: print('features',j,'/',len(truth),flush=True)
    cache=ROOT/'development'/'features.npz'
    np.savez_compressed(cache,x=np.asarray(xs,dtype=np.float64),y=np.asarray(ys,dtype=np.int8),aid=np.asarray(aids),bid=np.asarray(bids),split=np.asarray(split))
    meta={'limit':limit,'rows_by_split':dict(collections.Counter(splits.values())),
          'true_pairs_by_split':{s:sum(len(truth[aid]) for aid in truth if splits[aid]==s) for s in ['train','validation','holdout']},
          'input_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in data.glob('*.csv')}}
    save(ROOT/'development'/'cache_meta.json',meta)
    print('cache ready',meta['rows_by_split'],flush=True)


def fit():
    d=np.load(ROOT/'development'/'features.npz'); meta=json.loads((ROOT/'development'/'cache_meta.json').read_text())
    x,y=d['x'],d['y']; train=d['split']=='train'; val=d['split']=='validation'
    reports=[]; best=None
    configs=[('logistic_regression',{'C':c}) for c in [.03,.1,.3,1,3,10,30,100]]
    configs += [('gradient_boosting',{'n_estimators':n,'max_depth':depth,'min_samples_leaf':leaf,'learning_rate':.1,'random_state':20261206}) for n,depth,leaf in [(60,2,10),(80,3,10),(120,3,15)]]
    for kind,params in configs:
        model=LogisticRegression(**params,max_iter=2000,solver='lbfgs',tol=1e-7) if kind=='logistic_regression' else GradientBoostingClassifier(**params)
        model.fit(x[train],y[train])
        p=model.predict_proba(x[val])[:,1]
        threshold,f=best_threshold(y[val],p,meta['true_pairs_by_split']['validation'])
        report={'model_type':kind,'parameters':params,'threshold':threshold,**metrics(y[val],p,meta['true_pairs_by_split']['validation'],threshold)}
        reports.append(report); print('validation',json.dumps(report),flush=True)
        if best is None or f>best[0]+1e-12:
            best=(f,model,threshold,kind,params,report)
    _,model,threshold,kind,params,selected=best
    artifact={'preprocessing_version':VERSION,'features':FEATURES,'candidate_limit':meta['limit'],'model_type':kind,
              'threshold':threshold,'training':{'parameters':params,'seed':'solvendo-v1','fit_split':'train','threshold_split':'validation','holdout_used':False}}
    if kind=='logistic_regression':
        artifact.update({'coefficients':model.coef_[0].tolist(),'intercept':float(model.intercept_[0])})
    else:
        prior=float(np.mean(y[train]))
        artifact.update({'intercept':float(np.log(prior/(1-prior))),'learning_rate':float(model.learning_rate),'trees':[]})
        for estimator in model.estimators_[:,0]:
            t=estimator.tree_
            artifact['trees'].append({'left':t.children_left.tolist(),'right':t.children_right.tolist(),
                                     'feature':t.feature.tolist(),'threshold':t.threshold.tolist(),'value':t.value[:,0,0].tolist()})
    # Scikit-learn casts tree inputs to float32. Store rounded thresholds halfway
    # between adjacent representable float32 values to reproduce comparisons.
    if kind=='gradient_boosting':
        for tree in artifact['trees']:
            for i,feature in enumerate(tree['feature']):
                if feature<0: continue
                v=np.float32(tree['threshold'][i])
                below=v if float(v)<=tree['threshold'][i] else np.nextafter(v,np.float32(-np.inf))
                above=np.nextafter(below,np.float32(np.inf))
                tree['threshold'][i]=(float(below)+float(above))/2
    native=model.predict_proba(x)[:,1]
    exported=np.array([probability(row,artifact) for row in x])
    error=float(np.max(np.abs(native-exported)))
    if error>1e-10: raise ValueError(f'Exported model differs from sklearn: {error}')
    artifact['export_max_absolute_probability_error']=error
    artifact.pop('_compiled_trees',None)
    save(ROOT/'models'/'model.json',artifact)
    save(ROOT/'models'/'preprocessing.json',preprocessing_config())
    p=model.predict_proba(x[train])[:,1]
    baseline=metrics(y[val],x[val,1],meta['true_pairs_by_split']['validation'],.9)
    result={'model_selection':reports,'selected_model_type':kind,'selected_parameters':params,'threshold':threshold,
            'train':metrics(y[train],p,meta['true_pairs_by_split']['train'],threshold),
            'validation':selected,'baseline_core_similarity_0_90':baseline,
            'rows_by_split':meta['rows_by_split'],'holdout_evaluated':False}
    save(ROOT/'development'/'validation_results.json',result)
    # Development errors deliberately omit final-holdout rows.
    pv=model.predict_proba(x[val])[:,1]
    iv=np.flatnonzero(val)
    with open(ROOT/'development'/'validation_errors.csv','w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['a_record_id','b_record_id','true_match','probability'])
        for idx,prob in zip(iv,pv):
            if (prob>=threshold)!=bool(y[idx]): w.writerow([d['aid'][idx],d['bid'][idx],int(y[idx]),float(prob)])


def holdout():
    path=ROOT/'development'/'holdout_results.json'
    if path.exists():
        raise SystemExit('Holdout was already evaluated; do not tune against it.')
    d=np.load(ROOT/'development'/'features.npz'); meta=json.loads((ROOT/'development'/'cache_meta.json').read_text())
    modelpath=ROOT/'models'/'model.json'; model=json.loads(modelpath.read_text())
    m=d['split']=='holdout'; x=d['x'][m]; y=d['y'][m]
    p=np.array([probability(row,model) for row in x])
    result=metrics(y,p,meta['true_pairs_by_split']['holdout'],model['threshold'])
    result.update({'a_records':meta['rows_by_split']['holdout'],'model_sha256':hashlib.sha256(modelpath.read_bytes()).hexdigest(),
                   'model_and_threshold_frozen_before_evaluation':True})
    save(path,result); print(json.dumps(result,indent=2))
    # Bootstrap whole A records, not individual candidate pairs.
    aids=d['aid'][m]; unique=np.unique(aids)
    truth,_=load_key(Path(ARGS.data)/'sample_key.csv')
    stats=[]
    for aid in unique:
        z=aids==aid; tp=int(np.sum((p[z]>=model['threshold'])&(y[z]==1))); fp=int(np.sum((p[z]>=model['threshold'])&(y[z]==0)))
        stats.append((tp,fp,len(truth[aid])-tp))
    stats=np.asarray(stats); rng=np.random.default_rng(20261206); samples=[]
    for _ in range(2000):
        tp,fp,fn=stats[rng.integers(0,len(stats),len(stats))].sum(axis=0)
        samples.append((tp/max(1,tp+fp),tp/max(1,tp+fn),2*tp/max(1,2*tp+fp+fn)))
    result['bootstrap_95_percent_intervals']={k:np.quantile(np.asarray(samples)[:,i],[.025,.975]).tolist() for i,k in enumerate(['precision','recall','f1'])}
    save(path,result)


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('action',choices=['cache','fit','holdout']); parser.add_argument('--data',required=True); parser.add_argument('--limit',type=int,default=12); parser.add_argument('--output-dir',type=Path)
    ARGS=parser.parse_args()
    if ARGS.output_dir: ROOT=ARGS.output_dir.resolve()
    if ARGS.action!='holdout' and (ROOT/'development'/'holdout_results.json').exists():
        raise SystemExit('This run has already opened its holdout. Use --output-dir for a fresh reproduction; do not tune against the final holdout.')
    if ARGS.action=='cache': build_cache(Path(ARGS.data),ARGS.limit)
    elif ARGS.action=='fit': fit()
    else: holdout()
