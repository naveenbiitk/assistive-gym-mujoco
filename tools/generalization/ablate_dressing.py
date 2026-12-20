"""Exploratory follow-up, not part of the frozen plan: which part of posture- breaks Dressing? The scripted teacher
on the five Dressing pairs, held-out seeds 172000-172049, with one joint group of posture- at a time.

    python tools/generalization/ablate_dressing.py     # writes results/ablation_dressing.csv
"""
import csv
import os
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from tools.generalization.run_split import FIELDS, HELDOUT_SEEDS, POSTURE, RESULTS, episode  # noqa: E402

GROUPS = {'left elbow only': ['j_left_elbow'], 'left shoulder only': ['j_left_shoulder_x'],
          'head and neck only': ['j_neck', 'j_head_x', 'j_head_z'], 'right arm only': ['j_right_shoulder_x',
                                                                                     'j_right_elbow']}
PAIRS = ['DressingBaxter', 'DressingJaco', 'DressingPR2', 'DressingPanda', 'DressingSawyer']

if __name__ == '__main__':
    jobs = []
    for name, joints in GROUPS.items():
        cond = ('posture- ' + name, 1.0, 1.0, {j: -POSTURE[j] for j in joints})
        jobs += [('ablation', cond, 'teacher', p, s, None, None, None) for p in PAIRS for s in HELDOUT_SEEDS]
    with open(os.path.join(RESULTS, 'ablation_dressing.csv'), 'w', newline='') as f, \
            Pool(3, maxtasksperchild=60) as pool:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        for row in pool.imap(episode, jobs, chunksize=10):
            w.writerow(row)
    print('done', len(jobs))
