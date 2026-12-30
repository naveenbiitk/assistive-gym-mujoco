"""Re-execute the serialized native orders; verify trajectory, forces, and original metrics."""
import argparse
import json
from pathlib import Path
import numpy as np
from schema import *
from record import pin_source,run_episode
from reader import CareDataset


def delta(a,b):
    a,b=np.asarray(a),np.asarray(b)
    if a.shape!=b.shape:raise RuntimeError('replay array shape mismatch')
    return float(np.max(np.abs(a-b),initial=0.))


def replay(baseline,data,out):
    dataset=CareDataset(data,validate_images=True)
    towel,vla=pin_source(baseline)
    results=[]
    for ep,(start,stop) in enumerate(dataset.ranges):
        source=dataset.manifest['episodes'][ep]
        original=dataset.frames[start:stop]
        rec,row,wall=run_episode(towel,vla,source['seed'],ep,start,images=False,replay_actions=[r['action'] for r in original])
        state_error=delta([r['observation.state'] for r in original],[r['observation.state'] for r in rec.frames])
        action_error=delta([r['action'] for r in original],[r['action'] for r in rec.frames])
        time_error=delta([r['timestamp'] for r in original],[r['timestamp'] for r in rec.frames])
        pre_error=delta([[r[k] for k in FORCE_KEYS] for r in dataset.pre[start:stop]],[[r[k] for k in FORCE_KEYS] for r in rec.pre])
        step_error=delta([[r[k] for k in FORCE_KEYS] for r in dataset.steps[ep]],[[r[k] for k in FORCE_KEYS] for r in rec.steps])
        step_time_error=delta([r['timestamp'] for r in dataset.steps[ep]],[r['timestamp'] for r in rec.steps])
        outcome_equal=(source['native_outcome']==row)
        force_valid_equal=([r['valid'] for r in dataset.pre[start:stop]]==[r['valid'] for r in rec.pre])
        result={'seed':source['seed'],'frames':len(rec.frames),'substeps':len(rec.steps),'state_max_abs_error_mixed_units':state_error,
                 'action_max_abs_error_normalized':action_error,'timestamp_max_abs_error_s':time_error,
                 'force_pre_max_abs_error_n':pre_error,'force_substep_max_abs_error_n':step_error,'step_time_max_abs_error_s':step_time_error,
                 'native_outcome_exact_equal':outcome_equal,'force_validity_equal':force_valid_equal,'native_outcome':row,'replay_wall_s':wall}
        result['replay_pass']=bool(max(state_error,action_error,time_error,pre_error,step_error,step_time_error)<=1e-6 and outcome_equal and force_valid_equal)
        results.append(result);print(source['seed'],result['replay_pass'],row['cloth_n'],step_error,flush=True)
    output={'signature':'subagent of Dot (OpenAI), cloud','dataset_manifest_sha256':file_sha(Path(data)/'manifest.json'),
            'source_sha':SOURCE_SHA,'reader_stats':dataset.stats(),'results':results,
            'gate_pass':all(r['replay_pass'] and r['native_outcome']['success_10n'] and r['native_outcome']['success_15n'] for r in results)}
    json_write(out,output)
    if not output['gate_pass']:raise SystemExit(1)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--baseline',type=Path,required=True);p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();replay(a.baseline,a.data,a.out)
