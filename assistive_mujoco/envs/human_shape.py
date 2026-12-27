"""Legs, feet and buttocks with the outline of real ones (card #375), on the same skeleton as the reference's tubes.

``BodySize(shape='real')`` asks for it; the default stays the reference's capsules, so that old results can be repeated.
Every part is one convex hull, drawn through rings (half width to the side, half depth to the front and back, how far
the ring's middle lies behind the bone), so that cloth slides over it as over a capsule. All lengths in metres, at
height 1.0 (man 173 cm, woman 158 cm) and thickness 1.0.

What the numbers follow, for the middle US adult:

* round mid-thigh 53.3 / 51.6 cm (man / woman) and calf 39.2 / 37.5 cm: CDC, NHSR 10 (2008), tables 40, 41, 34, 35;
* foot length 27.1 / 24.4 cm, foot breadth 10.2 / 9.3 cm, hip breadth 34.4 / 35.3 cm at 175.5 / 162.6 cm of height: US Army 2012,
  summary tables of the NC State Ergonomics Center; here made smaller with the height;
* round the ankle 22.2 / 20.5 cm, across its two bones 7.3 / 6.4 cm: older US Army data quoted by a website, the weakest numbers here;
* masses: de Leva 1996, table 4.

Estimates, without a measured value behind them: the outline between these places, round the knee (38 / 36 cm; a NASA
table gives only the range 31 to 45 cm), the shape of heel, instep, toes and buttocks, and how ankle and foot grow with the
leg's thickness.
"""
from functools import lru_cache
from typing import Dict, Tuple

import numpy as np

ANGLES = np.linspace(0, 2 * np.pi, 32, endpoint=False)

# ring: (height, half width, half depth, middle behind the bone); the first and the last close the hull
THIGH = {'male': [(0.050, 0.045, 0.050, 0.0), (0.020, 0.072, 0.080, 0.0), (-0.050, 0.082, 0.099, 0.004), (-0.120, 0.0835, 0.0975, 0.004),
                  (-0.212, 0.0815, 0.088, 0.002), (-0.320, 0.069, 0.073, 0.0), (-0.400, 0.0605, 0.0625, 0.0), (-0.430, 0.058, 0.060, 0.0), (-0.470, 0.036, 0.038, 0.0)],
         'female': [(0.050, 0.045, 0.050, 0.0), (0.020, 0.068, 0.078, 0.0), (-0.050, 0.0775, 0.099, 0.004), (-0.110, 0.0785, 0.0975, 0.004),
                    (-0.196, 0.0775, 0.0865, 0.002), (-0.295, 0.066, 0.070, 0.0), (-0.369, 0.0575, 0.059, 0.0), (-0.396, 0.055, 0.057, 0.0), (-0.434, 0.034, 0.036, 0.0)]}
SHIN = {'male': [(0.040, 0.036, 0.038, 0.0), (0.010, 0.056, 0.058, 0.0), (-0.050, 0.0575, 0.061, 0.004), (-0.120, 0.060, 0.0645, 0.010), (-0.190, 0.0565, 0.0605, 0.010),
                 (-0.270, 0.0455, 0.0490, 0.006), (-0.340, 0.0382, 0.0415, 0.003), (-0.395, 0.0325, 0.0355, 0.0), (-0.425, 0.0290, 0.0320, 0.0), (-0.445, 0.017, 0.019, 0.0)],
        'female': [(0.038, 0.034, 0.036, 0.0), (0.010, 0.053, 0.055, 0.0), (-0.045, 0.0550, 0.058, 0.004), (-0.109, 0.0573, 0.0620, 0.010), (-0.173, 0.0540, 0.0580, 0.010),
                   (-0.246, 0.0435, 0.0467, 0.006), (-0.310, 0.0360, 0.0390, 0.003), (-0.360, 0.0300, 0.0330, 0.0), (-0.387, 0.0268, 0.0295, 0.0), (-0.405, 0.016, 0.018, 0.0)]}
# foot: ellipsoids (middle: to the inside, to the back, up; half sizes), wrapped into one hull. The ankle's joint is the origin
FOOT = {'male': [((0, 0.020, -0.042), (0.033, 0.035, 0.033)), ((0, -0.012, -0.014), (0.0364, 0.042, 0.034)), ((0, -0.128, -0.054), (0.0503, 0.045, 0.021)),
                 ((0.008, -0.178, -0.060), (0.038, 0.034, 0.015))],
        'female': [((0, 0.017, -0.0375), (0.030, 0.032, 0.030)), ((0, -0.011, -0.012), (0.0322, 0.037, 0.031)), ((0, -0.113, -0.0485), (0.0453, 0.040, 0.019)),
                   ((0.007, -0.158, -0.0540), (0.034, 0.030, 0.0135))]}
# pelvis: radius and straight length of the lying capsule; buttock: middle (to the side, to the back, up) from the hip joints' height, half sizes
PELVIS = {'male': (0.113, 0.118), 'female': (0.108, 0.128)}
BUTTOCK = {'male': ((0.070, 0.058, -0.022), (0.083, 0.082, 0.100)), 'female': ((0.070, 0.058, -0.022), (0.084, 0.086, 0.100))}
HIP = {'male': 0.089, 'female': 0.092}                                 # half the distance of the hip joints, as in the reference
GAP = {'male': 0.008, 'female': 0.0125}                                # half the gap between the thighs: cloth has to pass there
MASS: Dict[str, Dict[str, float]] = {
    # neck: 1 % as in the reference, taken from the upper trunk; chest and shoulders share the upper trunk 2 : 1 : 1
    'male': dict(chest=0.0748, pecs=0.0374, neck=0.01, head=0.0694, waist=0.1633, hips=0.1117, upperarm=0.0271, forearm=0.0162, hand=0.0061, thigh=0.1416, shin=0.0433, foot=0.0137),
    'female': dict(chest=0.07225, pecs=0.036125, neck=0.01, head=0.0668, waist=0.1465, hips=0.1247, upperarm=0.0255, forearm=0.0138, hand=0.0056, thigh=0.1478, shin=0.0481, foot=0.0129)}


# chest at the height of the nipples by the waist: (round the waist, depth, breadth), cm, the same percentiles of each (5, 10, 25, 50, 75, 90, 95, 97, 99) of US police officers, 756 men and
# 218 women, measured with a beam caliper (NIOSH data set RD-1081-2024-0, "LEO anthropometry detailed measurements"; card #453). Its waists reach as far as those of US adults
CHEST = {'male': ((77.3, 22.3, 30.5), (83.3, 23.7, 32.0), (87.4, 24.5, 32.8), (93.7, 26.0, 34.9), (101.1, 27.9, 36.8), (110.0, 29.9, 39.3), (120.6, 32.2, 42.2), (126.1, 33.6, 43.9), (132.2, 34.5, 45.0), (137.4, 35.5, 47.0)),
         'female': ((65.2, 19.7, 25.6), (72.1, 21.3, 27.3), (75.0, 22.4, 28.5), (82.0, 24.4, 30.0), (90.2, 26.5, 32.1), (99.9, 29.0, 34.1), (106.4, 31.9, 36.1), (112.2, 33.4, 36.7), (121.9, 34.3, 39.6), (128.8, 35.5, 40.2))}
# from the shoulder joint down to the armpit, m, at height 1.0: acromion to armpit 11.2 / 9.6 cm (US Army 2012, means of acromial and axilla height, TR-15/007), less the joint's
# depth under the acromion, 10.4 % of the upper arm (de Leva 1996). Above it arm and trunk are one piece of flesh and cannot press on each other
ARMPIT = {'male': 0.083, 'female': 0.069}


def chest(gender: str, waist: float):
    """(radius, straight length) in m of the lying capsule as deep and as broad as the chest of a person with this waist (cm round)."""
    at, deep, broad = np.array(CHEST[gender]).T
    d, b = np.interp(waist, at, deep), np.interp(waist, at, broad)
    return float(d) / 200, float(b - d) / 100


# girth of the wrist, m: means of 4,082 men and 1,986 women, US Army 2012 (Gordon et al., NATICK/TR-15/007, measurement 92)
WRIST = {'male': 0.1759, 'female': 0.1548}


def into_the_hand(gender: str, forearm: float, hand: float, scale: float = 1.0) -> float:
    """How far (m) the forearm's round end (radius ``forearm``) must reach past the wrist joint, where the hand's ball (radius ``hand``) begins, for the thinnest place
    between the two to have the measured girth times ``scale``: there both are as thick as the wrist."""
    r = min(WRIST[gender] * scale / (2 * np.pi), forearm, hand)
    return float(hand - np.sqrt(hand ** 2 - r ** 2) + forearm - np.sqrt(forearm ** 2 - r ** 2))


def less(scale: float, share: float) -> float:
    """A part that grows only by ``share`` of what the scale says (bones: ankle, foot, hand)."""
    return 1.0 + (scale - 1.0) * share


def ring(z, half_width, half_depth, x=0.0, y=0.0):
    return np.c_[x + half_width * np.cos(ANGLES), y + half_depth * np.sin(ANGLES), np.full(len(ANGLES), z)]


def _tuple(points) -> Tuple[Tuple[float, float, float], ...]:
    return tuple(tuple(float(round(v, 6)) for v in p) for p in points)


@lru_cache(maxsize=64)
def thigh(gender: str, side: float, legs: float, height: float):
    """``side`` -1 right, 1 left. Fat grows to the outside: the gap between the thighs stays."""
    out = []
    for z, w, d, back in THIGH[gender]:
        w, d = w * legs, d * legs
        out.append(ring(z * height, w, d, side * max(0.0, w + GAP[gender] - HIP[gender] * height), back * legs))
    return _tuple(np.concatenate(out))


@lru_cache(maxsize=64)
def shin(gender: str, legs: float, height: float):
    rows, out = SHIN[gender], []
    for z, w, d, back in rows:
        k = np.interp(-z / -rows[-3][0], [0.3, 1.0], [legs, less(legs, 0.4)])
        out.append(ring(z * height, w * k, d * k, 0.0, back * legs))
    return _tuple(np.concatenate(out))


@lru_cache(maxsize=64)
def foot(gender: str, side: float, legs: float, height: float):
    out, wide = [], less(legs, 0.25)
    for (x, y, z), (a, b, c) in FOOT[gender]:
        for t in np.linspace(-np.pi / 2, np.pi / 2, 9):
            out.append(ring(z + c * np.sin(t), a * wide * np.cos(t) + 1e-5, b * np.cos(t) + 1e-5, -side * x, y))
    return _tuple(np.concatenate(out) * height)
