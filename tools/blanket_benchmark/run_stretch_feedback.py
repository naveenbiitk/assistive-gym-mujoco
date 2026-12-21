import hashlib, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SEEDS=(171044,171045,171046,171047)
folder=Path("stretch-feedback-dev")
def go(seed):
    raw=folder/f"{seed}.tmp"
    with (folder/f"{seed}.log").open('x') as log:
        try:
            p=subprocess.run([sys.executable,'-B','-u','stretch_feedback.py','--seed',str(seed),
                              '--out',str(raw)],stdout=log,stderr=subprocess.STDOUT,timeout=180)
        except subprocess.TimeoutExpired:
            return dict(seed=seed,execution='timed out')
    if p.returncode or not raw.exists():
        return dict(seed=seed,execution='invalid or failed',exit=p.returncode)
    with raw.open() as f: d=json.load(f)
    assert d['result']['seed']==seed
    path=folder/f"{seed}.json";os.replace(raw,path)
    return dict(execution='complete',trace_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),**d['result'])
with ThreadPoolExecutor(max_workers=2) as pool:
    fs=[pool.submit(go,s) for s in SEEDS]
    from concurrent.futures import as_completed
    results=[]
    for f in as_completed(fs):
        r=f.result(); results.append(r); print(json.dumps(r,allow_nan=False),flush=True)
results.sort(key=lambda r:r['seed'])
passed=sum(bool(x.get('coverage_gate')) for x in results)
out=dict(passed=passed,scenes=len(SEEDS),advance=passed>=3 and all(x['execution']=='complete' and x['max_sampled_contact_n']<=1 for x in results),results=results)
with (folder/'summary.json').open('x') as f: json.dump(out,f,allow_nan=False,indent=2)
print('SUMMARY',json.dumps(out,allow_nan=False),flush=True)
