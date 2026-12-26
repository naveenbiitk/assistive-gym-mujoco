"""Compare an actual official LeRobot v3 dataset to the verified Arrow capture.
No network access; caller should set HF_HUB_OFFLINE=1 and HF_DATASETS_OFFLINE=1.
"""
import argparse
import json
import os
from pathlib import Path
import time
from importlib import metadata

import numpy as np
from schema import *
from reader import CareDataset


def check(source,paths,out):
    if os.environ.get('HF_HUB_OFFLINE')!='1' or os.environ.get('HF_DATASETS_OFFLINE')!='1':
        raise RuntimeError('set HF_HUB_OFFLINE=1 and HF_DATASETS_OFFLINE=1 for strict local validation')
    import torch
    from lerobot.datasets.lerobot_dataset import LeRobotDataset
    report={'signature':'subagent of Dot (OpenAI), cloud','source_manifest_sha256':file_sha(Path(source)/'manifest.json'),
            'lerobot':metadata.version('lerobot'),'torch':torch.__version__,'local_only':True,'records':[]}
    variants=[(False,'local/assistive-gym-care-pilot-noforce'),(True,'local/assistive-gym-care-pilot-force')]
    for (force,repo_id),path in zip(variants,paths):
        t=time.perf_counter();p=Path(path).resolve()
        if not (p/'meta/info.json').is_file():raise FileNotFoundError('no local v3 metadata: '+str(p))
        info=json.loads((p/'meta/info.json').read_text())
        ref=CareDataset(source,with_grip_force=force)
        actual=LeRobotDataset(repo_id=repo_id,root=p,download_videos=False)
        if len(actual)!=len(ref) or info['total_episodes']!=len(ref.ranges) or info['fps']!=FPS or info['codebase_version']!='v3.0':
            raise RuntimeError('episode/frame/rate/version mismatch')
        expected=canonical_features(force)
        if set(info['features'])!=set(expected)|{'timestamp','frame_index','episode_index','index','task_index'}:
            raise RuntimeError('unexpected observation (or leaked force truth)')
        for k,f in expected.items():
            a=info['features'][k]
            if a['dtype']!=f['dtype'] or tuple(a['shape'])!=f['shape'] or a['names']!=f['names']:
                raise RuntimeError('feature contract mismatch: '+k)
        errors=dict(state=0.,action=0.,timestamp_s=0.,rgb=0.);pixel_equal=0
        terminal=[]
        def diff(a,b):
            if a.shape!=b.shape:raise RuntimeError('shape mismatch: '+repr((a.shape,b.shape)))
            return float(np.max(abs(a-b),initial=0.))
        for i in range(len(ref)):
            raw=ref.frames[i];expected_row=ref.frame(i,chw=True);a=actual[i]
            if set(a)!=set(expected)|{'timestamp','frame_index','episode_index','index','task_index','task'}:
                raise RuntimeError('reader leaked extra state or force truth: '+repr(set(a)))
            if a['task']!=TASK:raise RuntimeError('task text mismatch')
            for k in ['frame_index','episode_index','index','task_index']:
                if int(a[k].item())!=raw[k]:raise RuntimeError('episode index mismatch '+k)
            errors['timestamp_s']=max(errors['timestamp_s'],abs(float(a['timestamp'].item())-raw['timestamp']))
            for k,name in [('observation.state','state'),('action','action')]:
                if a[k].dtype!=torch.float32:raise RuntimeError('wrong numeric dtype')
                errors[name]=max(errors[name],diff(a[k].numpy(),expected_row[k]))
            for k in CAMERAS:
                img=a[k].numpy()
                if a[k].dtype!=torch.float32 or img.shape!=(3,HEIGHT,WIDTH):raise RuntimeError('incorrect ACT image tensor')
                e=diff(img,expected_row[k]);errors['rgb']=max(errors['rgb'],e)
                pixel_equal+=int(e==0.)
            if a['action'][-1].item()==1:terminal.append(i)
        if terminal!=[stop-1 for start,stop in ref.ranges]:raise RuntimeError('incorrect release/episode boundary')
        result={'with_grip_force':force,'official_codebase_version':info['codebase_version'],'episodes':info['total_episodes'],
                'frames':len(actual),'fps':info['fps'],'state_dim':len(expected['observation.state']['names']),
                'action_dim':ACTION_SIZE,'images_chw':[3,HEIGHT,WIDTH],'all_camera_tensors_exact':pixel_equal==len(actual)*len(CAMERAS),
                'camera_tensors_exact':pixel_equal,'camera_tensors':len(actual)*len(CAMERAS),'max_abs_error':errors,'terminal_global_indices':terminal,
                'feature_names':list(info['features']),'own_manifest_sha256':file_sha(p/'meta/info.json'),
                'data_files':[{ 'file':str(f.relative_to(p)), 'sha256':file_sha(f), 'bytes':f.stat().st_size } for f in sorted(p.glob('data/**/*.parquet'))],
                'reader_wall_s':time.perf_counter()-t,'normalization_warning':'meta/stats contains both development episodes; recompute using training-only split for any evaluation'}
        result['pass']=max(errors.values())<=1e-6 and result['all_camera_tensors_exact']
        report['records'].append(result)
        print(json.dumps(result,indent=2),flush=True)
    report['pass']=all(r['pass'] for r in report['records'])
    json_write(out,report)
    if not report['pass']:raise SystemExit(1)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',type=Path,required=True);p.add_argument('--no-force',type=Path,required=True);p.add_argument('--with-force',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();check(a.data,[a.no_force,a.with_force],a.out)
