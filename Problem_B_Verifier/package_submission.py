#!/usr/bin/env python3
"""Create the Problem B archive with original input files and an evidence audit."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parent
archive=ROOT.parent/'Problem_B_Verifier.zip'
files=[p for p in sorted(ROOT.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.suffix not in {'.pyc','.pyo'}]
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for path in files:
        info=zipfile.ZipInfo.from_file(path,arcname='Problem_B_Verifier/'+path.relative_to(ROOT).as_posix())
        info.create_system=3
        info.external_attr=0o100644<<16
        info.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(info,path.read_bytes())
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for name in ['answers.json','claims_check.json','claims.json','research/evidence.json','research/search_log.json']:
        json.loads(z.read('Problem_B_Verifier/'+name))
manifest={'archive':str(archive),'files':len(files),'bytes':archive.stat().st_size,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest()}
(ROOT.parent/'problem_b_archive_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
print(json.dumps(manifest,indent=2))
