"""Unpack the bundled, version-pinned Linux wheels without needing pip."""
from pathlib import Path
import zipfile
ROOT=Path(__file__).resolve().parents[1]
for wheel in sorted((ROOT/'wheels').glob('*.whl')):
    with zipfile.ZipFile(wheel) as z:
        z.extractall(ROOT/'vendor')
    print(wheel.name)
