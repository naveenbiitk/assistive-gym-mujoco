"""Published force and depth on living people, turned into the depth under a cloth's edge and under flat cloth (hub card #513).

    python -m tools.skin_contact.measured OUT.csv

What was measured (sources in RESULTS.md): how far a stiff probe of about 1 to 2 cm^2 goes in. What is wanted: how far a cloth's edge (100 N per m, which is 10 N along 10 cm) and flat cloth (1 kPa) go in.
The bridge is linear elasticity: a soft layer that is bonded to bone, thickness ``h``, Young's modulus ``E``, nearly incompressible. It gives the depth under a round patch (the probe) and under a strip
(edge: 2 mm wide; flat cloth: 25 to 100 mm wide). For every place E is chosen so that the layer gives the probe's measured depth; the strip's depth then follows.

Assumed, not measured: the layer's thickness where no source gives it (a range, see PLACES); that force grows with depth to the power 1.3 to 1.7 between the few N of our tasks and the force at first pain
(1.3 to 1.7 is what the force-depth rows of Remus et al. 2024 for the belly give); the same material in the layer everywhere.
"""
import csv
import itertools
import sys

import numpy as np
from scipy.special import j1

EDGE, FLAT = 100.0, 1.0                                                    # N per m; kPa
A14 = 14 / np.sqrt(np.pi)                                                  # mm: a round face as large as the 14 x 14 mm one
# place: kind, (force N, depth mm) at first pain (medians, DGUV FP430 tables 12 and 13, pages 27 and 29; checked against the report), spread of the depth between people (standard deviation / mean, table 13), thickness of the soft layer (mm, low to high)
PLACES = {
    'forearm, muscle': ('soft', 35.1, 15.2, 6.0 / 14.0, (16, 25)),
    'upper arm, side': ('soft', 30.5, 14.3, 4.8 / 15.5, (16, 38)),
    'upper arm, deltoid': ('soft', 31.0, 29.2, 16.0 / 33.1, (25, 45)),
    'elbow, inner fold': ('soft', 20.4, 12.9, 6.8 / 14.5, (16, 25)),
    'thigh': ('soft', 52.5, 38.9, 13.3 / 35.5, (40, 56)),
    'calf': ('soft', 50.5, 33.7, 9.2 / 32.0, (30, 45)),
    'belly': ('soft', 18.5, 46.1, 23.8 / 47.8, (40, 80)),
    'chest, muscle': ('soft', 28.7, 21.8, 14.0 / 28.0, (25, 40)),
    'forearm over the radius': ('bony', 34.5, 7.7, 3.7 / 8.0, (8, 12)),
    'shin': ('bony', 44.8, 7.3, 4.5 / 7.6, (8, 12)),
    'kneecap': ('bony', 62.4, 6.3, 2.9 / 6.7, (7, 11)),
    'breastbone': ('bony', 21.4, 7.0, 8.0 / 9.2, (8, 12)),
}
# place: Young's modulus (kPa, low, middle, high) measured with a 9 mm probe at up to 5 N, thickness (mm)
MODULI = {
    'forearm over the radius muscles, relaxed (Zheng 1999)': ('soft', (9.0, 14.0, 19.0), (16, 20)),
    'forearm over the radius muscles, tense (Zheng 1999)': ('soft', (57.1, 58.8, 60.5), (16, 20)),
    'lower limb, 8 adults (Zheng and Mak 1999)': ('soft', (10.4, 30.0, 89.2), (10, 54)),
}


def give(kh, nu):
    """How much a bonded layer gives way to a wavy pressure, against an endless depth of the same material."""
    kh, a = np.minimum(kh, 60.0), 3 - 4 * nu
    return (a * np.sinh(2 * kh) - 2 * kh) / (a * np.cosh(2 * kh) + 2 * kh ** 2 + (a * a + 1) / 2)


def strip(w, h, E, nu=0.48):
    """Depth (mm) in the middle of a strip of width w (mm) under 1 N per mm of its length."""
    k = np.linspace(1e-6, 400 / w, 40001)
    return 2 * (1 - nu ** 2) / (E * 1e-3) * np.trapezoid(np.sinc(k * w / 2 / np.pi) * give(k * h, nu) / k, k) / np.pi


def disc(a, h, E, nu=0.48):
    """Mean depth (mm) under a round patch of radius a (mm) under 1 N."""
    k = np.linspace(1e-6, 300 / a, 40001)
    return 2 * (1 - nu ** 2) / (E * 1e-3) * np.trapezoid((2 * j1(k * a) / (k * a)) ** 2 * give(k * h, nu), k) / (2 * np.pi)


def under(E, h):
    return dict(edge=strip(2, h, E) * EDGE * 1e-3, flat25=strip(25, h, E) * 25e-3 * FLAT, flat50=strip(50, h, E) * 50e-3 * FLAT, flat100=strip(100, h, E) * 100e-3 * FLAT)


def rows():
    out = []
    for place, (kind, F, D, sd, thick) in PLACES.items():
        S = []
        for n, person, h in itertools.product((1.3, 1.5, 1.7), (1 - sd, 1.0, 1 + sd), (*thick, sum(thick) / 2)):
            f = 1.4                                                        # N on the probe's 14 mm: the edge's 100 N per m
            deep = max(0.1, person) * D * (f / F) ** (1 / n)
            E = disc(A14, h, 1.0) * f / deep
            S.append(dict(under(E, h), E=E, probe10=max(0.1, person) * D * (10 / F) ** (1 / n), middle=n == 1.5 and person == 1 and h == sum(thick) / 2))
        out.append((place, kind, 'FP430 at first pain, brought down to 1.4 N', S))
    for place, (kind, Es, thick) in MODULI.items():
        out.append((place, kind, 'modulus', [dict(under(E, h), E=E, probe10=float('nan'), middle=E == Es[1] and h == sum(thick) / 2) for E in Es for h in (*thick, sum(thick) / 2)]))
    return out


def main():
    print('check: 9 mm probe, 16.2 mm layer, 22.6 kPa: %.3f N/mm, measured 0.353 (Zheng 1999)' % (1 / disc(4.5, 16.2, 22.6)))
    with open(sys.argv[1], 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['place', 'kind', 'from', 'quantity', 'low', 'middle', 'high'])
        for place, kind, how, S in rows():
            t = ''
            for q in ('E', 'probe10', 'edge', 'flat25', 'flat50', 'flat100'):
                x, mid = [s[q] for s in S], [s[q] for s in S if s['middle']][0]
                w.writerow([place, kind, how, q, *('%.3g' % v for v in (min(x), mid, max(x)))])
                t += ' | %s %.2g %.2g %.2g' % (q, min(x), mid, max(x))
            print('%-52s %s%s' % (place, kind, t))


if __name__ == '__main__':
    main()
