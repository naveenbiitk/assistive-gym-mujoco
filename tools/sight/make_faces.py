"""Makes ``faces.npz`` from the ICT Face Model Light (USC Institute for Creative Technologies, MIT license), a
statistical model of real scanned faces: the mean head, 100 ways in which heads differ and a few movements of the
mouth. Only every few vertices are kept, the same ones for every head (card 364).

``python tools/sight/make_faces.py <clone of github.com/USC-ICT/ICT-FaceKit> tools/sight/faces.npz``
"""
import sys

import fast_simplification
import numpy as np
from scipy.spatial import cKDTree

MOVES = ('jawOpen', 'mouthPucker', 'mouthFunnel', 'mouthSmile_L', 'mouthSmile_R', 'mouthFrown_L', 'mouthFrown_R',
         'browDown_L', 'browDown_R', 'eyeBlink_L', 'eyeBlink_R', 'cheekPuff_L', 'cheekPuff_R')
# Multi-PIE landmarks (README of ICT-FaceKit): the inner edge of the lips, the upper and lower lip's middle, the chin
INNER_LIPS = [5702, 5711, 5533, 6216, 6207, 6470, 5517, 5966]
LANDMARKS = dict(upper_lip=5533, lower_lip=5517, upper_lip_front=0, lower_lip_front=5518, chin=966, nose_tip=4857)


def load(path):
    v, f = [], []
    for line in open(path):
        if line.startswith('v '):
            v.append([float(x) for x in line.split()[1:4]])
        elif line.startswith('f '):
            f.append([int(t.split('/')[0]) - 1 for t in line.split()[1:]])
    return np.array(v), f


def main(clone, out, faces=7000):
    folder = clone + '/FaceXModel/'
    mean, polygons = load(folder + 'generic_neutral_mesh.obj')
    keep = np.zeros(len(mean), bool)
    for a, b in ((0, 13294), (21451, 24591)):          # face, head, mouth's inside, eyeballs
        keep[a:b] = True
    keep &= mean[:, 1] > -11.0                         # the gym's person has a neck of its own
    tri = []
    for p in polygons:
        if keep[p].all():
            tri += [[p[0], p[i], p[i + 1]] for i in range(1, len(p) - 1)]
    used = np.unique(tri)
    number = np.full(len(mean), -1)
    number[used] = np.arange(len(used))
    pts, small = fast_simplification.simplify(mean[used].astype(np.float32), number[np.array(tri)].astype(np.int32),
                                              target_count=faces)
    # back to vertices of the model, so that every head can be made from the same ones
    nearest = used[cKDTree(mean[used]).query(pts)[1]]
    marks = np.array(sorted(set(INNER_LIPS) | set(LANDMARKS.values())))
    vertices, small = np.unique(np.r_[nearest, marks], return_index=False), nearest[small]
    small = small[(small[:, 0] != small[:, 1]) & (small[:, 1] != small[:, 2]) & (small[:, 0] != small[:, 2])]
    number = np.full(len(mean), -1)
    number[vertices] = np.arange(len(vertices))
    shapes = lambda names: np.stack([load(folder + n + '.obj')[0][vertices] - mean[vertices] for n in names])
    np.savez_compressed(
        out, mean=(mean[vertices] / 100).astype(np.float32), triangles=number[small].astype(np.int16),
        identity=(shapes(['identity%03d' % i for i in range(100)]) / 100).astype(np.float16),
        moves=(shapes(MOVES) / 100).astype(np.float16), move_names=np.array(MOVES),
        inner_lips=number[INNER_LIPS], landmark_names=np.array(list(LANDMARKS)), landmarks=number[list(LANDMARKS.values())])
    print(len(vertices), 'vertices', len(small), 'triangles')


if __name__ == '__main__':
    main(*sys.argv[1:3])
