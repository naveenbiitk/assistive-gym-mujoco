"""Compare a fresh native capture before/after a logging-only correction, without publishing raw data."""
import argparse
import json
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
from schema import *
from reader import CareDataset


def check(old,new,out):
    old=Path(old);new=Path(new);old_m=json.loads((old/'manifest.json').read_text());new_d=CareDataset(new)
    results=[]
    for ep,(start,stop) in enumerate(new_d.ranges):
        old_e=old/old_m['episodes'][ep]['folder']
        initial=pq.read_table(old_e/'frames.parquet').to_pylist();corrected=new_d.frames[start:stop]
        prev=pq.read_table(old_e/'force_pre.parquet').to_pylist();last=new_d.pre[start:stop]
        old_steps=pq.read_table(old_e/'force_substep.parquet').to_pylist();new_steps=new_d.steps[ep]
        def diff(old,new):
            a,b=np.asarray(old),np.asarray(new)
            if a.shape!=b.shape:raise RuntimeError('shape mismatch')
            return float(np.max(np.abs(a-b),initial=0))
        state_err=diff([r['observation.state'] for r in initial],[r['observation.state'] for r in corrected])
        action_err=diff([r['action'] for r in initial],[r['action'] for r in corrected])
        max_pre_delta={k:diff([r[k] for r in prev],[r[k] for r in last]) for k in FORCE_KEYS}
        substep_err=diff([[r[k] for k in FORCE_KEYS] for r in old_steps],[[r[k] for k in FORCE_KEYS] for r in new_steps])
        frames_equal=sum(a[k]==b[k] for a,b in zip(initial,corrected) for k in CAMERAS)
        results.append({'seed':SEEDS[ep],'state_max_abs_error':state_err,'action_max_abs_error':action_err,
            'native_force_substep_max_abs_error_n':substep_err,'pre_force_correction_max_abs_n':max_pre_delta,
            'frames_equal_encoded_png':frames_equal,'total_camera_frames':len(initial)*len(CAMERAS),
            'native_outcome_exact_equal':old_m['episodes'][ep]['native_outcome']==new_d.manifest['episodes'][ep]['native_outcome']})
    report={'signature':'subagent of Dot (OpenAI), cloud','old_manifest_sha256':file_sha(old/'manifest.json'),'corrected_manifest_sha256':file_sha(new/'manifest.json'),
            'results':results,'pass':all(max(r['state_max_abs_error'],r['action_max_abs_error'],r['native_force_substep_max_abs_error_n'])<=1e-6 and r['native_outcome_exact_equal'] for r in results)}
    json_write(out,report);print(json.dumps(report,indent=2))
    if not report['pass']:raise SystemExit(1)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--old',required=True,type=Path);p.add_argument('--new',required=True,type=Path);p.add_argument('--out',required=True,type=Path)
    a=p.parse_args();check(a.old,a.new,a.out)
