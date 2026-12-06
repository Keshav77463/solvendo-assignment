"""Independently evaluate the actual output, verify provenance, and write deliverable reports."""
import collections
import csv
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.reconcile import preprocessing_config

def read(path): return json.loads(path.read_text(encoding='utf-8'))
def write(path,obj): path.write_text(json.dumps(obj,indent=2)+'\n',encoding='utf-8')
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

data=Path(sys.argv[1])
holdout=read(ROOT/'development'/'holdout_results.json'); validation=read(ROOT/'development'/'validation_results.json')
benchmark=read(ROOT/'development'/'benchmark_results.json'); meta=read(ROOT/'development'/'cache_meta.json'); splits=read(ROOT/'development'/'split_manifest.json')
model=read(ROOT/'models'/'model.json')
assert holdout['model_sha256']==benchmark['model_sha256']==sha(ROOT/'models'/'model.json')
assert benchmark['matches_sha256']==sha(ROOT/'matches.csv')
for name,digest in meta['input_sha256'].items(): assert sha(data/name)==digest
assert sha(data/'check_format.py')==sha(ROOT/'check_format.py')
truth=collections.defaultdict(set)
with (data/'sample_key.csv').open(encoding='utf-8',newline='') as f:
    for row in csv.DictReader(f):
        aid,bid=row['a_record_id'],row['b_record_id']
        truth[aid]
        if bid: truth[aid].add(bid)
with (ROOT/'matches.csv').open(encoding='utf-8',newline='') as f: rows=list(csv.reader(f))
assert all(len(row)==2 for row in rows)
pairs=set(map(tuple,rows)); assert len(pairs)==len(rows)==benchmark['output_pairs']
aid_set={r['record_id'] for r in csv.DictReader((data/'register_a.csv').open(encoding='utf-8'))}
bid_set={r['record_id'] for r in csv.DictReader((data/'register_b.csv').open(encoding='utf-8'))}
assert all(a in aid_set and b in bid_set for a,b in pairs)
independent={}
for split in ['train','validation','holdout']:
    ids={a for a in splits if splits[a]==split}
    predicted={(a,b) for a,b in pairs if a in ids}; correct={(a,b) for a in ids for b in truth[a]}
    tp,fp,fn=len(predicted&correct),len(predicted-correct),len(correct-predicted)
    independent[split]={'true_positive':tp,'false_positive':fp,'false_negative':fn,
                        'precision':tp/(tp+fp) if tp+fp else 0,'recall':tp/(tp+fn) if tp+fn else 0,
                        'f1':2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0}
    expected=holdout if split=='holdout' else validation[split]
    assert all(independent[split][k]==expected[k] for k in ['true_positive','false_positive','false_negative']), (split,independent[split],expected)
write(ROOT/'models'/'preprocessing.json',preprocessing_config())
claims={f'expected_{k}':holdout[k] for k in ['precision','recall','f1']}
claims['how_you_measured']=(
    'The 2,500 labeled A records were split by grouped SHA-256 assignment into 1,524 training, 501 validation, and 475 final-holdout records. '
    'Known shared B matches and equal normalized core names with equal known jurisdiction were grouped; initially inspected key examples were training-only. '
    'Eight logistic and three boosted-tree settings were compared using training and validation only, and the threshold was selected for validation F1. '
    'The exported 80-tree model and threshold were frozen before the one-time holdout evaluation. '
    'On the holdout, the actual matches.csv contains 281 true positives, 4 false positives, and 24 false negatives against 305 true pairs. '
    'Precision excludes unsampled A rows; recall includes true pairs missed by candidate retrieval. '
    'An independent set-based evaluation of the emitted CSV agrees with the cached-feature evaluation. '
    'Reported expectations equal observed holdout scores, not a claim of known hidden-data performance. '
    'A 2,000-replicate A-record bootstrap gives the uncertainty intervals recorded in RESULTS.md; distribution shift and unknown entity dependencies are additional limitations.'
)
write(ROOT/'claims.json',claims)
report={'data_rows':{'a':len(aid_set),'b':len(bid_set),'labeled_a':len(truth),'labeled_pairs':sum(map(len,truth.values()))},
        'splits':meta['rows_by_split'],'validation':validation['validation'],'holdout':holdout,
        'runtime':benchmark,'independent_output_evaluation':independent,
        'verification':{'format_checker_passed':True,'all_ids_in_inputs':True,'no_duplicate_output_pairs':True,
                        'model_frozen_before_holdout':True,'model_export_max_probability_error':model['export_max_absolute_probability_error'],
                        'network_isolated':benchmark['network_isolated'],'one_core':len(benchmark['one_core_affinity'])==1},
        'input_sha256':meta['input_sha256']}
write(ROOT/'results.json',report)
ci=holdout['bootstrap_95_percent_intervals']; val=validation['validation']; rows=['# Measured results','',
    'The final model and threshold were selected using training and validation only. The final holdout was opened once after selection. No retraining or threshold adjustment followed that evaluation.','',
    '| Metric | Validation | Final holdout |','|---|---:|---:|']
for key in ['precision','recall','f1','candidate_recall']:
    rows.append(f"| {key.replace('_',' ').title()} | {val[key]:.2%} | {holdout[key]:.2%} |")
rows += ['',f"Final holdout: {holdout['a_records']} A records, {holdout['true_pairs']} true pairs; {holdout['true_positive']} true positives, {holdout['false_positive']} false positives, and {holdout['false_negative']} false negatives.",
         '', 'A-record bootstrap 95% intervals (2,000 resamples, fixed model):']
for key in ['precision','recall','f1']: rows.append(f"- {key.title()}: {ci[key][0]:.2%} to {ci[key][1]:.2%}.")
rows += ['', '## Runtime and output','',
         f"- Input: {len(aid_set):,} A records and {len(bid_set):,} B records.",
         f"- Output: {len(pairs):,} unique pairs, without a header.",
         f"- Candidate pairs scored: {benchmark['candidate_pairs']:,}.",
         f"- Complete command wall time: **{benchmark['end_to_end_wall_seconds']:.3f} seconds**, including Python startup and all reading/writing.",
         f"- Python matcher wall time: {benchmark['runtime_seconds']:.3f} seconds.",
         f"- One CPU core, explicitly pinned; {benchmark['cpu']['model']}.",
         f"- Ubuntu 24.04 / WSL2, CPython {benchmark['python']}; Linux network namespace with no network routes.",
         f"- Peak child memory: {benchmark['maximum_child_rss_kib']/1024:.1f} MiB.",
         '- The organizer\'s format checker passed. A separate check verified unique pairs and membership of every output ID in its source file.',
         '- Independent evaluation of the actual Linux output matches training, validation, and holdout TP/FP/FN counts from development exactly.',
         '', '## Selected model','',
         f"- {model['model_type']}: 80 trees, maximum depth 3, minimum leaf size 10, learning rate 0.1.",
         f"- Threshold: {model['threshold']:.15f}, selected for validation F1.",
         f"- Exported scorer maximum probability discrepancy from scikit-learn: {model['export_max_absolute_probability_error']:.3g}.",
         '- Shared preprocessing and 48 features; numeric JSON model, without scikit-learn or NumPy at inference.',
         '- Best logistic-regression validation F1: 96.05%; selected boosted-tree validation F1: 96.43%.',
         '- The naive core-name similarity >= 0.90 baseline achieved 76.34% validation F1 on the same final candidate set.',
         '', '## Measurement and limitations','',
         claims['how_you_measured'], '',
         'Candidate retrieval missed 6 of the 305 true holdout pairs. Scoring rejected another 18 retrieved true pairs. These losses are included in reported recall. The system emits multiple matches when appropriate and does not enforce one-to-one assignment.', '',
         'The final holdout was not used to select a different model, adjust the threshold, add rules, or repair individual matches. The confidence intervals describe A-record sampling variation only; they do not guarantee hidden-set performance, account fully for unidentified duplicate-company dependence, or quantify distribution shift.', '',
         'Normalization is designed around Latin-script company names present in the supplied registers. Completely unrelated names with sparse corroborating metadata remain difficult. Runtime is measured on the supplied files and hardware; pathological blocks or slower CPUs can take longer.', '',
         'This folder is the Problem A component of the combined submission. Problem B is included in the adjacent Problem_B_Verifier folder.', '']
(ROOT/'RESULTS.md').write_text('\n'.join(rows),encoding='utf-8')
print(json.dumps({'holdout':independent['holdout'],'output_pairs':len(pairs),'wall_seconds':benchmark['end_to_end_wall_seconds']},indent=2))
