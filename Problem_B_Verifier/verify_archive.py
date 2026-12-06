#!/usr/bin/env python3
"""Verify a clean Linux unpack can rebuild the exact submitted JSON files."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    if sys.platform!='linux': raise SystemExit('Run this clean-unpack check on Linux.')
    p=argparse.ArgumentParser(); p.add_argument('archive',type=Path); p.add_argument('report',type=Path); args=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='solvendo B verify ') as temp:
        target=Path(temp).resolve()
        with zipfile.ZipFile(args.archive) as z:
            assert z.testzip() is None
            for info in z.infolist():
                assert (target/info.filename).resolve().is_relative_to(target)
                z.extract(info,target)
        root=target/'Problem_B_Verifier'
        names=['answers.json','claims_check.json','claims.json','check_format.py']
        before={name:sha(root/name) for name in names}
        env=os.environ.copy(); env.pop('PYTHONPATH',None); env['PYTHONNOUSERSITE']='1'
        subprocess.run([sys.executable,'-S',str(root/'build_submission.py')],cwd='/tmp',env=env,capture_output=True,text=True,check=True)
        checked=subprocess.run([sys.executable,'-S',str(root/'verify_submission.py')],cwd='/tmp',env=env,capture_output=True,text=True,check=True)
        after={name:sha(root/name) for name in names}
        assert before==after, {name:{'before':before[name],'after':after[name]} for name in names if before[name]!=after[name]}
        report={'clean_archive_rebuild_passed':True,'standard_library_only':True,'paths_with_spaces_tested':True,
                'exact_json_reproduction':True,'original_input_files_unchanged':True,
                'archive_sha256':sha(args.archive),'sha256':after,'checks':checked.stdout.strip()}
        args.report.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        print(json.dumps(report,indent=2))

if __name__=='__main__': main()
