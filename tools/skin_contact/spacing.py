"""How far apart may the points of a cloth's edge lie? A straight held edge pressed across a round arm, by hand, without MuJoCo (card 518).

The arm gives way as measured, 100 N per metre of edge at 6 mm (skin.py). The edge touches the arm over a patch of 2 sqrt(2 R depth), 5 to 7 cm at 6 to 12 mm. Points further apart than that find the patch
or miss it, by chance. That is for points alone; MuJoCo also touches along the sides between them, see edge.py.

    python -m tools.skin_contact.spacing
"""
import numpy as np

K = 100 / 6e-3 / 1e6                                                       # N per mm of edge and mm of depth


def force(depth, R, h, off=0.0):
    x = off + h * np.arange(-40, 41)
    return K * h * np.maximum(depth - x ** 2 / (2 * R), 0).sum()


def exact(depth, R):
    return K * 4 / 3 * depth * np.sqrt(2 * R * depth)


if __name__ == '__main__':
    for R in (45, 55):
        for depth in (6, 8, 10, 12):
            out = []
            for h in (66, 33, 16.5):
                F = [force(depth, R, h, o) / exact(depth, R) for o in np.linspace(-h / 2, h / 2, 41)]
                out.append('points every %4.1f mm: %.2f to %.2f times' % (h, min(F), max(F)))
            print('arm radius %d mm, edge %2d mm deep, patch %2.0f mm, %.1f N |' % (R, depth, 2 * np.sqrt(2 * R * depth), exact(depth, R)), ' | '.join(out))
