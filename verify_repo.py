#!/usr/bin/env python3
"""Verify the combined submission without external data or third-party packages."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(*args):
    result=subprocess.run([sys.executable,'-X','utf8',*map(str,args)],cwd=ROOT,
                          capture_output=True,text=True,encoding='utf-8',check=True)
    print(result.stdout.strip())


def main():
    a=ROOT/'Problem_A_Reconciler'; b=ROOT/'Problem_B_Verifier'
    needed=['README.md','SETUP.md','requirements.txt','matches.csv','claims.json',
            'run.sh','check_format.py','src/reconcile.py','models/model.json',
            'models/preprocessing.json','RESULTS.md','results.json']
    for name in needed: assert (a/name).is_file(),f'Missing Problem A file: {name}'
    for name in ['answers.json','claims_check.json','claims.json','check_format.py',
                 'research/evidence.json','research/sources.json','research/search_log.json']:
        assert (b/name).is_file(),f'Missing Problem B file: {name}'
    run(a/'check_format.py',a/'matches.csv')
    run(b/'verify_submission.py')
    results=json.loads((a/'results.json').read_text(encoding='utf-8'))
    claims=json.loads((a/'claims.json').read_text(encoding='utf-8'))
    assert sha(a/'matches.csv')==results['runtime']['matches_sha256']
    assert sha(a/'models'/'model.json')==results['holdout']['model_sha256']==results['runtime']['model_sha256']
    for metric in ['precision','recall','f1']:
        assert claims['expected_'+metric]==results['holdout'][metric]
    assert results['runtime']['network_isolated'] is True
    assert len(results['runtime']['one_core_affinity'])==1
    assert results['runtime']['end_to_end_wall_seconds']<90
    assert b'\r\n' not in (a/'run.sh').read_bytes()
    for abi in ['cp310','cp311','cp312','cp313','cp314']:
        assert any('cpython-'+abi[2:] in p.name for p in (a/'vendor').rglob('*.so')),f'Missing native dependency for {abi}'
    assert list((a/'vendor').rglob('LICENSE')),'Missing third-party license'
    largest=max((p.stat().st_size,p.relative_to(ROOT).as_posix()) for p in ROOT.rglob('*')
                if p.is_file() and '.git' not in p.relative_to(ROOT).parts)
    assert largest[0]<100*1024*1024,f'File exceeds 100 MiB: {largest[1]}'
    summary={'combined_submission_checks_passed':True,
             'problem_a_output_pairs':results['runtime']['output_pairs'],
             'problem_a_frozen_artifacts_match':True,
             'problem_b_answers':30,'organizer_format_checkers_passed':True,
             'offline_native_python_abis':['cp310','cp311','cp312','cp313','cp314'],
             'largest_file_bytes':largest[0],'largest_file':largest[1]}
    (ROOT/'verification'/'combined_checks.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8',newline='\n')
    print('PASS: combined submission, frozen artifacts, dependency files and launcher checks.')


if __name__=='__main__': main()
