"""Bodies as thick as real US adults: arms, trunk, legs, neck and shoulders each from its own table (card 418; copied word for word from tools/thick_bodies/sizes.py of its branch).

One number between 0 and 100 is drawn for a person, and each part takes that percentile of its table: who has a thick waist also has a thick arm. Real people follow
this less strictly (neck and waist: r = 0.75 to 0.78 in the neck's source), so our thinnest and thickest are a little more extreme all over than real ones.

    python -m tools.hoop_off.sizes          # what the gym's own body is, and what is drawn

Sources, adults from 20 years on:
- upper arm and waist: Vital and Health Statistics series 3, number 46 (2015-2018), tables 22 and 23, 19 and 20
- neck: Preis et al. 2010 (Framingham, 3,307 people, mean age 51), mean and standard deviation, taken as normal
- legs: calf of women, National Health Statistics Reports 10 (2003-2006), table 34; used for thigh and calf of both, as we could not read the tables of the thigh
- shoulders: skinfold under the shoulder blade, National Health Statistics Reports 10, tables 28 and 29. A fold is twice the layer under the skin; the gym's shoulder gets
  half of what the fold has more than where the gym's body stands (women: the thinnest 5 %, men: 15 %, by the waist). The very heaviest could not be measured there
Before, the gym made shoulders and neck as many times thicker as the belly: at 1.6 times a man's neck was 60 cm round and his shoulders rose to his chin.
The tables end at 5 and 95 %, and so do we.
"""
import numpy as np

# the next three are card #411's tools/thick_arms/real_sizes.py, whose branch is not under this one
SHARE = (5, 10, 15, 25, 50, 75, 85, 90, 95)
ROUND = {'female': (24.7, 25.9, 26.8, 28.3, 31.6, 35.5, 37.9, 39.9, 42.6), 'male': (27.5, 29.1, 29.9, 31.3, 34.4, 37.4, 39.3, 40.6, 42.8)}      # cm
ARM = {'female': 2 * np.pi * 3.55, 'male': 2 * np.pi * 4.3}             # cm: the gym's own arm

WAIST = {'female': (73.3, 77.1, 80.4, 85.3, 96.4, 109.2, 116.7, 121.6, 129.7), 'male': (77.6, 82.7, 86.2, 91.7, 101.8, 112.1, 118.5, 124.0, 132.6)}      # cm round
NECK = {'female': (34.2, 2.8), 'male': (40.5, 2.9)}                     # cm round: mean, standard deviation
CALF = (31.8, 33.0, 33.8, 35.0, 37.5, 40.9, 43.0, 44.7, 47.1)           # cm round; 37.5 is the gym's own (ASSISTIVE_BODY=real)
Z = {5: -1.645, 10: -1.282, 15: -1.036, 25: -0.674, 50: 0.0, 75: 0.674, 85: 1.036, 90: 1.282, 95: 1.645}
OUR_WAIST = {'female': (100 * 2 * np.pi * 0.11, 1.8), 'male': (100 * 2 * np.pi * 0.1205, 9.8)}                # cm: what grows with the thickness, what does not
OUR_NECK = {'female': 100 * 2 * np.pi * 0.05, 'male': 100 * 2 * np.pi * 0.06}
FOLD = {'female': (8.4, 10.0, 11.3, 13.9, 20.3, 26.8, 30.4, 32.6, 35.1), 'male': (8.9, 10.2, 11.5, 13.9, 18.6, 24.1, 26.9, 29.1, 32.1)}        # mm
OUR_FOLD = {'female': 8.4, 'male': 11.5}
OUR_SHOULDER = {'female': 92.0, 'male': 106.0}                          # mm, radius
SHOULDER_SHARE = 0.17                                                   # as the next line
NECK_SHARE = 0.3                                                        # a neck grows by about this share of what the waist does (from the two tables above)


def percentile(person):
    """The same draw as for the arms of card 411."""
    return float(np.random.default_rng([411, person]).uniform(0, 100))


def body(person, gender):
    """(arms, trunk, legs, neck, shoulders): times the gym's own thickness."""
    q = percentile(person)
    at = lambda table: float(np.interp(q, SHARE, table))                                                 # noqa: E731
    grows, stays = OUR_WAIST[gender]
    mean, sd = NECK[gender]
    return tuple(round(v, 2) for v in (at(ROUND[gender]) / ARM[gender], (at(WAIST[gender]) - stays) / grows, at(CALF) / 37.5, (mean + sd * at([Z[s] for s in SHARE])) / OUR_NECK[gender],
                                           1 + (at(FOLD[gender]) - OUR_FOLD[gender]) / 2 / OUR_SHOULDER[gender]))


def thicker(times):
    """A body so many times thicker, with a neck and shoulders that grow as real ones do."""
    return (times, times, times, round(1 + NECK_SHARE * (times - 1), 3), round(1 + SHOULDER_SHARE * (times - 1), 3))


def waist(trunk, gender):
    grows, stays = OUR_WAIST[gender]
    return grows * trunk + stays


if __name__ == '__main__':
    for g in ('female', 'male'):
        print('%-6s the gym: waist %.0f, neck %.0f, arm %.0f cm round' % (g, waist(1, g), OUR_NECK[g], ARM[g]))
        for i, s in enumerate(SHARE):
            print('   %2d %%: arms %.2f, trunk %.2f, legs %.2f, neck %.2f, shoulders %.2f' % (s, ROUND[g][i] / ARM[g], (WAIST[g][i] - OUR_WAIST[g][1]) / OUR_WAIST[g][0], CALF[i] / 37.5, (NECK[g][0] + NECK[g][1] * Z[s]) / OUR_NECK[g], 1 + (FOLD[g][i] - OUR_FOLD[g]) / 2 / OUR_SHOULDER[g]))
