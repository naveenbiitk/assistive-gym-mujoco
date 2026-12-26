"""Read-only aggregation and evidence validation for the frozen matched run."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
import math
from pathlib import Path
from statistics import median

METHODS=('native_script','bounded_teacher','fixed_path','no_motion')
PEOPLE=(421004,*range(421006,421015))

def categories(row,cap):
    if row.get('error'):return ['execution error']
    if not row.get('match_start') or not row.get('eligible_start'):return ['invalid start']
    final=row['final']
    causes=[]
    if not row['settled_off']:causes.append('sleeve stayed on or returned during retention')
    if final['active_grab_constraints']:causes.append('grasp not released')
    if final['off_cloth_n']>cap:causes.append('cloth force')
    if final['off_robot_n']>cap:causes.append('robot-person force')
    if final['off_n']>cap and max(final['off_cloth_n'],final['off_robot_n'])<=cap:causes.append('combined-only force')
    return causes

def read_rows(path):
    if path.is_dir():
        return [json.loads(p.read_text()) for p in sorted(path.glob('row-*.json'))]
    op=gzip.open if str(path).endswith('.gz') else open
    with op(path,'rt') as f:return [json.loads(line) for line in f]

def summarize(rows):
    keys=[(r['person'],r['method']) for r in rows]
    assert len(keys)==40 and set(keys)=={(p,m) for p in PEOPLE for m in METHODS}
    groups={}
    for person in PEOPLE:
        rr=[r for r in rows if r['person']==person]
        assert len({r['start_digest'] for r in rr})==1
        assert all(r['match_start'] for r in rr)
        for r in rr:
            if r['error']:continue
            assert len(r['retention_rings'])==10 and len(r['ring_history'])==r['final']['off_steps']
            assert len(r['motor_history'])==r['final']['off_steps']
            assert len(r['force_history_peak_per_tick_n'])==r['final']['off_steps']
            for j,k in enumerate(('off_n','off_cloth_n','off_robot_n')):
                assert abs(max(a[j] for a in r['force_history_peak_per_tick_n'])-r['final'][k])<1e-8
            assert r['settled_off']==(r['endpoint']['rings_left']==0 and not any(r['retention_rings']))
            for cap in (10,15):
                assert r[f'good_retained{cap}']==(not categories(r,cap))
            if r['method']!='native_script':
                commands=r['commands'];assert len(commands)<=60 and commands[-1]['teacher_phase']=='retention'
                assert commands[-1]['action']=={'delta_cm':[0.,0.,0.],'fingers':'open'}
                assert all(math.hypot(*a['action']['delta_cm'])<=6+1e-10 and abs(a['seconds']-1.)<1e-6 for a in commands)
                assert len(commands)-1==r['active_decisions']
                for a in commands[:-1]:
                    assert len(a['interpolated_goals_xyz_m'])==10
                    for i,g in enumerate(a['interpolated_goals_xyz_m'],1):
                        for d,(x,y) in enumerate(zip(a['initial_tip_xyz_m'],a['target_xyz_m'])):
                            assert abs(g[d]-(x+i/10*(y-x)))<1e-10
    for m in METHODS:
        rr=[r for r in rows if r['method']==m]
        valid=[r for r in rr if not r['error']]
        peaks=[r['final']['off_n'] for r in valid]
        groups[m]=dict(total=len(rr),eligible_starts=sum(r['eligible_start'] for r in rr),
                       execution_errors=sum(bool(r['error']) for r in rr),
                       geometric_off=sum(r.get('settled_off',False) for r in rr),
                       native_endpoint10=sum(r['good_native10'] for r in rr),
                       native_endpoint15=sum(r['good_native15'] for r in rr),
                       strict_retained10=sum(r['good_retained10'] for r in rr),
                       strict_retained15=sum(r['good_retained15'] for r in rr),
                       median_combined_N=median(peaks) if peaks else None,
                       max_combined_N=max(peaks) if peaks else None,
                       causes10=dict(Counter(c for r in rr for c in categories(r,10))),
                       causes15=dict(Counter(c for r in rr for c in categories(r,15))),
                       active_order_median=median([r['active_decisions'] for r in valid]) if valid and m!='native_script' else None,
                       wall_s=sum(r['wall_s'] for r in rr))
    n=groups['native_script']['strict_retained10'];b=groups['bounded_teacher']['strict_retained10']
    return dict(methods=groups,comparator_valid=n>=8,bridge_gate_pass=n>=8 and b>=8,
                decision='native comparator invalid / stop' if n<8 else 'bridge passes; stop for user decision' if b>=8 else 'bridge fails; close, no third version',
                people=[dict(person=r['person'],robot=r['robot'],arm=r['arm'],method=r['method'],peak=r.get('final',{}).get('off_n'),cloth=r.get('final',{}).get('off_cloth_n'),robot_force=r.get('final',{}).get('off_robot_n'),
                             endpoint_rings=r.get('endpoint',{}).get('rings_left'),final_rings=r.get('final',{}).get('rings_left'),retained=r.get('settled_off'),
                             orders=r.get('active_decisions'),stop=r.get('stop_reason'),good10=r['good_retained10'],good15=r['good_retained15'],
                             failures10=categories(r,10),failures15=categories(r,15)) for r in rows])

def main():
    p=argparse.ArgumentParser()
    p.add_argument('rows',type=Path);p.add_argument('--out',type=Path)
    a=p.parse_args();r=summarize(read_rows(a.rows))
    if a.out:a.out.write_text(json.dumps(r,indent=2)+'\n')
    print(json.dumps(dict(methods=r['methods'],decision=r['decision']),indent=2))
if __name__=='__main__':main()
