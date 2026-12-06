"""Measure complete shell-command execution on one Linux CPU, preferably in a network namespace."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import subprocess
import time

p=argparse.ArgumentParser(); p.add_argument('data',type=Path); p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]); p.add_argument('--output',type=Path); args=p.parse_args()
root=args.root.resolve(); data=args.data.resolve(); output=(args.output or root/'matches.csv').resolve()
allowed=os.sched_getaffinity(0); cpu=min(allowed); os.sched_setaffinity(0,{cpu})
env=os.environ.copy(); env.pop('PYTHONPATH',None)
command=[str(root/'run.sh'),str(data/'register_a.csv'),str(data/'register_b.csv'),str(output)]
started=time.perf_counter(); process=subprocess.run(command,env=env,capture_output=True,text=True,check=True,cwd='/tmp'); wall=time.perf_counter()-started
stats=json.loads(process.stderr.strip().splitlines()[-1]); cpu_info={}
for line in Path('/proc/cpuinfo').read_text().splitlines():
    if line.startswith('model name'):
        cpu_info['model']=line.split(':',1)[1].strip(); break
routes=Path('/proc/net/route').read_text().splitlines()
stats.update({'end_to_end_wall_seconds':round(wall,3),'one_core_affinity':sorted(os.sched_getaffinity(0)),
              'cpu':cpu_info,'os':platform.platform(),'python':platform.python_version(),
              'network_routes':max(0,len(routes)-1),'network_isolated':len(routes)<=1,
              'maximum_child_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
              'matches_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),
              'model_sha256':hashlib.sha256((root/'models'/'model.json').read_bytes()).hexdigest(),
              'command':command})
(root/'development'/'benchmark_results.json').write_text(json.dumps(stats,indent=2)+'\n')
print(json.dumps(stats,indent=2))
