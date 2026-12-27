"""Why a sharply bent elbow is another task on moist skin (hub card #524): cloth between upper arm and forearm lies in a wedge. python -m tools.bent_elbows.wedge

The two surfaces close by the elbow's inner angle a. Pressed from both sides, cloth slips out of the wedge only if its friction is smaller than tan(a / 2). Below a = 2 atan(friction) friction holds it: what an arm that trembles, or a cuff
that was pulled tight, has pressed into the elbow's inside does not come out by itself when the pull ends. Plain statics of a stiff wedge; the simulated skin and cloth give way a little.
"""
import numpy as np

SKIN = {'dry': 0.39, 'moist': 0.65}


def held_below(friction):
    """The inner angle (degrees) below which the wedge holds the cloth by itself."""
    return float(np.degrees(2 * np.arctan(friction)))


if __name__ == '__main__':
    for name, f in SKIN.items():
        print('%-6s friction %.2f: the wedge holds cloth by itself below %.0f degrees of inner angle, that is an elbow bent by more than %.0f' % (name, f, held_below(f), 180 - held_below(f)))
