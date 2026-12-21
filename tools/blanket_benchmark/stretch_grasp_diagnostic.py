import json
from pathlib import Path
import numpy as np
from stretch_feedback import FeedbackRelease
from stretch_scene_run import CloserParkedStretch
rows=[]
for seed in (171053,171054):
 env=CloserParkedStretch()
 try:
  env.reset(seed=seed)
  el=env.link_position('right_elbow'); wr=env.link_position('right_wrist')
  p=FeedbackRelease(); p.reset(env)
  section=[]
  for mode in ('parked','mobile'):
   raw=json.loads(Path(f'stretch-mobile-dev/{seed}-{mode}.json').read_bytes())
   i=next(i for i,r in enumerate(raw['trace']) if r['grasp'])
   xyz=np.array(raw['trace'][i]['tip'])
   d=wr[:2]-el[:2]; v=xyz[:2]-el[:2]
   along=np.dot(v,d)/np.dot(d,d)
   perp=np.linalg.norm(v-along*d)
   section.append(dict(mode=mode,step=i,tip_m=xyz.tolist(),along_forearm_fraction=float(along),cross_forearm_m=float(perp)))
  assert section[0]['step']==section[1]['step'] and section[0]['tip_m']==section[1]['tip_m']
  rows.append(dict(seed=seed,reset_elbow_m=el.tolist(),reset_wrist_m=wr.tolist(),selected_reset_vertex=p.vertex,
                   note='Tool tip at first attached sample projected onto reset-time forearm, not exact cloth vertex at attachment.',
                   records=section))
 finally:
  env.close()
print(json.dumps(rows,indent=2,allow_nan=False))
Path('stretch-arm-dev/grasp-diagnostic.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
