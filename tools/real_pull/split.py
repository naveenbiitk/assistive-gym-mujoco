"""Which of the 12 people the cloth may be fitted to, and which four are kept back (hub card #477). Written before any run of the whole gown.

Person 4 is on the fitting side by rule: the recordings' own programme names that person's two files for its fit, and card #334 replayed them. The other eleven were drawn once.

    python -m tools.real_pull.split
"""
import random

PEOPLE = (0, 1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12)
KEPT = tuple(sorted(random.Random(477).sample([p for p in PEOPLE if p != 4], 4)))
FIT = tuple(p for p in PEOPLE if p not in KEPT)

if __name__ == '__main__':
    print('fit', FIT, 'kept back', KEPT)
