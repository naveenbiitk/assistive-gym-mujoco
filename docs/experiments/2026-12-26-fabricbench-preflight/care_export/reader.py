"""Validate and sample the LeRobot-ready care demonstration without torch/LeRobot."""
import io
import json
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from PIL import Image
from schema import *


def decode_image(blob):
    if not isinstance(blob,bytes):raise ValueError('image column must contain PNG bytes')
    with Image.open(io.BytesIO(blob)) as im:
        if im.format!='PNG' or im.mode!='RGB' or im.size!=(WIDTH,HEIGHT):raise ValueError('incorrect image encoding/size')
        a=np.asarray(im).copy()
    if a.dtype!=np.uint8 or a.shape!=(HEIGHT,WIDTH,3):raise ValueError('incorrect image axes')
    return a


def nested_tuple(x):
    if isinstance(x,(list,tuple)):return tuple(nested_tuple(i) for i in x)
    return x


class CareDataset:
    """Read and assert integrity. Default policy never receives body-contact truth."""
    def __init__(self,root,*,with_grip_force=False,validate_images=True):
        self.root=Path(root).resolve();self.with_grip_force=bool(with_grip_force)
        m=json.loads((self.root/'manifest.json').read_text());self.manifest=m
        expected={'schema_version':SCHEMA_VERSION,'source_sha':SOURCE_SHA,'fps':FPS,'physics_dt_s':DT,'substeps_per_control':SUBSTEPS,
                  'image_shape_hwc':[HEIGHT,WIDTH,3],'camera_parameters':CAMERAS,'task':TASK,'way':WAY}
        for key,val in expected.items():
            if m.get(key)!=val:raise ValueError('manifest mismatch: '+key)
        for key,val in [('state_fields',STATE_FIELDS),('action_fields',ACTION_FIELDS),('force_pre_keys',FORCE_KEYS),('force_observation_optional',FORCE_OBS_FIELDS)]:
            if nested_tuple(m.get(key))!=nested_tuple(val):raise ValueError('manifest feature names mismatch: '+key)
        if [ep.get('seed') for ep in m['episodes']]!=list(SEEDS):raise ValueError('unexpected, duplicate, or locked episode seeds')
        self.frames=[];self.pre=[];self.steps=[];self.ranges=[];self.hashes=[]
        for ei,entry in enumerate(m['episodes']):
            if entry['episode_index']!=ei or entry['folder']!=f'episode-{ei:03d}' or entry['auto_retreat_ticks']!=40:
                raise ValueError('episode metadata mismatch')
            fs=self._table(entry,'frames',FRAME_SCHEMA).to_pylist();ps=self._table(entry,'force_pre',PRE_SCHEMA).to_pylist();ss=self._table(entry,'force_substep',STEP_SCHEMA).to_pylist()
            self._validate_episode(fs,ps,ss,ei,entry['native_outcome'],validate_images)
            start=len(self.frames);self.ranges.append((start,start+len(fs)));self.frames.extend(fs);self.pre.extend(ps);self.steps.append(ss)
        self.features=canonical_features(self.with_grip_force)

    def _table(self,entry,key,expected_schema):
        meta=entry[key]
        if meta['file']!=key+'.parquet':raise ValueError('unexpected file path')
        p=self.root/entry['folder']/meta['file']
        if not p.is_file() or p.is_symlink() or p.resolve()!=p or p.stat().st_size!=meta['bytes'] or file_sha(p)!=meta['sha256']:
            raise ValueError('missing or modified dataset table '+str(p))
        table=pq.read_table(p)
        if not table.schema.equals(expected_schema,check_metadata=False) or table.num_rows!=meta['rows'] or any(c.null_count for c in table.columns):
            raise ValueError('table row or schema mismatch '+str(p))
        return table

    def _validate_episode(self,fs,ps,ss,ei,native,images):
        n=len(fs)
        if not 1<n<=MAX_TICKS or len(ps)!=n or len(ss)!=(n-1+40)*SUBSTEPS:raise ValueError('missing or excessive frame/force rows')
        if native.get('error') or native.get('person')!=SEEDS[ei] or native.get('target')!='lower legs' or native.get('way')!=WAY:
            raise ValueError('invalid native outcome provenance')
        if abs(native['seconds_task']-(n-1+40)/FPS)>1e-7:raise ValueError('outcome duration mismatch')
        offset=len(self.frames)
        for k,(f,p) in enumerate(zip(fs,ps)):
            if (f['episode_index'],f['frame_index'],f['index'],f['task_index'])!=(ei,k,offset+k,0):raise ValueError('frame sequence mismatch')
            if (p['episode_index'],p['frame_index'])!=(ei,k):raise ValueError('force alignment mismatch')
            if abs(f['timestamp']-k/FPS)>1e-7 or abs(p['timestamp']-f['timestamp'])>1e-7:raise ValueError('controller timestamp mismatch')
            state=np.asarray(f['observation.state'],np.float32)
            if state.shape!=(STATE_SIZE,) or not np.isfinite(state).all():raise ValueError('invalid observation.state')
            for start in (0,STATE_SIZE//2):
                if abs(np.linalg.norm(state[start+11:start+15])-1)>1e-5 or state[start+18]!=1.0:
                    raise ValueError('quaternion or pre-release grip shape mismatch')
            act=valid_action(f['action'])
            if act[6]!=(1 if k==n-1 else -1):raise ValueError('terminal release must be last')
            values=np.asarray([p[name] for name in FORCE_KEYS])
            if not np.isfinite(values).all() or np.any(values<0) or p['valid']!=(k>0) or (k==0 and np.any(values!=0)):
                raise ValueError('invalid sensor validity or force value')
            if k>0:
                prev=ss[k*SUBSTEPS-1]
                if any(abs(prev[x]-p[x])>1e-9 for x in FORCE_KEYS):raise ValueError('pre-action force mismatch from preceding substep')
            if images:
                for name in CAMERAS:decode_image(f[name])
        for k,s in enumerate(ss):
            if s['episode_index']!=ei or s['substep_index']!=k or abs(s['timestamp']-(k+1)*DT)>1e-7:raise ValueError('native force timestamp/order mismatch')
            v=np.asarray([s[name] for name in FORCE_KEYS]);
            if not np.isfinite(v).all() or np.any(v<0):raise ValueError('nonfinite or negative contact reading')
        for column,key in [('cloth_person_n','cloth_n'),('robot_person_n','robot_person_n'),('robot_bed_n','robot_bed_n'),('inter_robot_n','robots_n')]:
            if abs(max(s[column] for s in ss)-native[key])>5.01e-5:raise ValueError('logged native force peak mismatch')

    def __len__(self):return len(self.frames)

    def frame(self,index,*,chw=False):
        """ACT-style supervised sample, with only allowed policy observations + action."""
        if not 0<=index<len(self):raise IndexError(index)
        r,p=self.frames[index],self.pre[index]
        state=np.array(r['observation.state'],np.float32)
        if self.with_grip_force:state=np.r_[state,np.array([p['hand0_grip_n'],p['hand1_grip_n'],float(p['valid'])],np.float32)]
        out={'observation.state':state,'action':np.array(r['action'],np.float32),'task':TASK}
        for name in CAMERAS:
            a=decode_image(r[name]);out[name]=np.ascontiguousarray(a.transpose(2,0,1)).astype(np.float32)/255 if chw else a
        return out

    def chunk(self,index,count):
        """Fixed horizon ACT-style targets. Return padded terminal release plus validity mask."""
        if not 1<=count<=MAX_TICKS or not 0<=index<len(self):raise ValueError('invalid chunk request')
        _,stop=self.ranges[self.frames[index]['episode_index']]
        indices=np.minimum(np.arange(index,index+count),stop-1)
        actions=np.array([self.frames[int(i)]['action'] for i in indices],np.float32)
        return actions,np.arange(index,index+count)>=stop  # True means padding (ignore in loss).

    def episode(self,ei):
        start,stop=self.ranges[ei]
        return (self.frame(i) for i in range(start,stop))

    def stats(self):
        states=np.array([r['observation.state'] for r in self.frames],np.float32)
        actions=np.array([r['action'] for r in self.frames],np.float32)
        return {'state_dim':STATE_SIZE,'action_dim':ACTION_SIZE,'with_grip_force_state_dim':STATE_SIZE+len(FORCE_OBS_FIELDS),
                'frames':len(self),'episode_lengths':[b-a for a,b in self.ranges],
                'camera_frame_count':len(self)*len(CAMERAS),'native_force_substeps':sum(map(len,self.steps)),
                'state_mean':states.mean(0).tolist(),'state_std':states.std(0).tolist(),
                'action_mean':actions.mean(0).tolist(),'action_std':actions.std(0).tolist(),
                'warning':'development data description only; compute normalization from training partition in later study'}
