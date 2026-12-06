"""Create a self-contained Problem-A archive with executable Unix metadata."""
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
archive=ROOT.parent/'Problem_A_Reconciler.zip'
exclude={'development/features.npz','development/baseline_validation_results.json',
         'development/logistic_validation_results.json','models/logistic_baseline.json',
         'development/validation_errors.csv'}
files=[p for p in sorted(ROOT.rglob('*')) if p.is_file() and '__pycache__' not in p.parts
       and p.suffix not in {'.pyc','.pyo'} and p.relative_to(ROOT).as_posix() not in exclude]
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for path in files:
        rel=path.relative_to(ROOT).as_posix()
        info=zipfile.ZipInfo.from_file(path,arcname='Problem_A_Reconciler/'+rel)
        info.create_system=3
        info.external_attr=((0o100755 if rel=='run.sh' else 0o100644)<<16)
        info.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(info,path.read_bytes())
with zipfile.ZipFile(archive) as z:
    corrupt=z.testzip()
    assert corrupt is None, f'Archive CRC failure: {corrupt}'
    assert (z.getinfo('Problem_A_Reconciler/run.sh').external_attr>>16)&0o111
    assert b'\r\n' not in z.read('Problem_A_Reconciler/run.sh')
    assert not any('sample_key.csv' in n or 'features.npz' in n for n in z.namelist())
out=ROOT.parent/'archive_manifest.json'
manifest={'archive':str(archive),'bytes':archive.stat().st_size,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'files':len(files)}
out.write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(manifest,indent=2))
