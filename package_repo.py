#!/usr/bin/env python3
"""Package both submissions; exclude Git metadata, external data, and caches."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parent
SKIP_DIRS={'.git','__pycache__','.venv','venv','.idea','.vscode','data'}
SKIP_NAMES={'register_a.csv','register_b.csv','sample_key.csv','features.npz'}


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,default=ROOT.parent/'Keshav.zip'); args=parser.parse_args()
    dest=args.output.resolve(); dest.parent.mkdir(parents=True,exist_ok=True)
    files=[]
    for path in sorted(ROOT.rglob('*')):
        rel=path.relative_to(ROOT)
        if not path.is_file() or any(part in SKIP_DIRS for part in rel.parts): continue
        if path.name in SKIP_NAMES or path.suffix.lower() in {'.pyc','.pyo','.zip','.pem','.key'}: continue
        if path.name=='.env' or path.name.startswith('.env.'): continue
        if path.resolve()==dest: continue
        files.append(path)
    with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for path in files:
            name=path.relative_to(ROOT).as_posix()
            info=zipfile.ZipInfo.from_file(path,arcname=name)
            info.create_system=3; info.external_attr=(0o100755 if name=='Problem_A_Reconciler/run.sh' else 0o100644)<<16
            info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,path.read_bytes())
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        assert (z.getinfo('Problem_A_Reconciler/run.sh').external_attr>>16)&0o111
        assert 'Problem_B_Verifier/answers.json' in z.namelist()
        assert not any(name.startswith('.git/') for name in z.namelist())
    print(json.dumps({'archive':str(dest),'files':len(files),'bytes':dest.stat().st_size,
                      'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()},indent=2))


if __name__=='__main__': main()
