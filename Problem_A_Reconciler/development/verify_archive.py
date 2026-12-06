"""Linux-only clean-unpack replay, with no sample key in the replay input directory."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

if sys.platform!='linux': raise SystemExit('Run this check on Linux.')
p=argparse.ArgumentParser(); p.add_argument('archive',type=Path); p.add_argument('data',type=Path); p.add_argument('report',type=Path); args=p.parse_args()
with tempfile.TemporaryDirectory(prefix='solvendo offline package ') as temp:
    target=Path(temp).resolve()
    with zipfile.ZipFile(args.archive) as z:
        assert z.testzip() is None
        for info in z.infolist():
            dest=(target/info.filename).resolve()
            assert dest.is_relative_to(target)
            z.extract(info,target)
            dest.chmod((info.external_attr>>16)&0o777)
    root=target/'Problem_A_Reconciler'; inputs=target/'register inputs'; inputs.mkdir()
    for name in ['register_a.csv','register_b.csv']: shutil.copyfile(args.data/name,inputs/name)
    assert not (inputs/'sample_key.csv').exists()
    saved=json.loads((root/'results.json').read_text())
    env=os.environ.copy(); env['PYTHONPATH']=str(root/'vendor'); env['PYTHONNOUSERSITE']='1'; env['PYTHONHASHSEED']='0'
    tests=subprocess.run([sys.executable,'-S',str(root/'development'/'test_pipeline.py')],env=env,capture_output=True,text=True,check=True)
    out=target/'fresh matches.csv'
    result=subprocess.run([sys.executable,'-S',str(root/'development'/'benchmark.py'),str(inputs),'--root',str(root),'--output',str(out)],env=env,capture_output=True,text=True,check=True)
    stats=json.loads(result.stdout)
    assert stats['network_isolated'] and len(stats['one_core_affinity'])==1
    assert stats['end_to_end_wall_seconds']<90,stats
    assert stats['matches_sha256']==saved['runtime']['matches_sha256']
    assert stats['model_sha256']==saved['holdout']['model_sha256']
    check=subprocess.run([sys.executable,'-S',str(root/'check_format.py'),str(out)],capture_output=True,text=True,check=True)
    report={'clean_archive_replay_passed':True,'identical_output_sha256':stats['matches_sha256'],
            'archive_sha256':hashlib.sha256(args.archive.read_bytes()).hexdigest(),
            'network_isolated':stats['network_isolated'],'sample_key_in_input_directory':False,
            'paths_with_spaces_tested':True,'tests':tests.stderr.strip(),'format_checker':check.stdout.strip(),
            'benchmark':stats}
    args.report.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
