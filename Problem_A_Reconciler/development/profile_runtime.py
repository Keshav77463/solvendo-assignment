import cProfile
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.reconcile import load_records,Retriever,candidate_features
a=load_records(Path(sys.argv[1])/'register_a.csv'); b=load_records(Path(sys.argv[1])/'register_b.csv'); r=Retriever(b,24)
def work():
    for row in a[:1000]: candidate_features(row,r)
cProfile.run('work()',sort='cumtime')
