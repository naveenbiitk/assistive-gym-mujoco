"""Who sits there: a new person for every number."""
import numpy as np

GROUPS = ('both legs weak', 'one side weaker', 'leans little')


def draw(person):
    """``need``: what the legs can do when the hips leave the seat, as a share of what it takes to get up alone (body.Wish.able): 0.55 to 0.95, so everybody needs help and nobody
    has to be carried. ``uneven``: the weaker leg's strength as a share of the other's."""
    r, group = np.random.default_rng([367, person]), GROUPS[person % 3]
    who = dict(group=group, gender=str(r.choice(['male', 'female'])), height=float(r.uniform(0.92, 1.08)), thickness=float(r.uniform(0.88, 1.15)), seat=float(r.uniform(0.42, 0.50)),
               tuck=float(r.uniform(0.07, 0.15)), forward=float(r.uniform(-0.01, 0.03)), lean=float(r.uniform(0.60, 0.85)), quick=float(r.uniform(0.9, 1.4)), wait=float(r.uniform(0.2, 0.6)),
               can=float(r.uniform(0.55, 0.95)), uneven=1.0, grip=float(r.uniform(0.30, 0.60)), patience=8.0)
    weak, side = float(r.uniform(0.4, 0.75)), int(r.integers(2))
    little = float(r.uniform(0.40, 0.55))
    if group == 'one side weaker':
        who['uneven'], who['side'] = weak, side
    if group == 'leans little':
        who['lean'] = little
    who['strength'] = (1.0, 1.0)
    return who


def fit_strength(who, able):
    """Sets the legs' strength so that together they can do ``who['can']``; ``able``: what they can do at strength 1."""
    k = who['can'] / able
    a = who['uneven']
    pair = [k * 2 / (1 + a), k * 2 * a / (1 + a)]                      # strong, weak
    who['strength'] = tuple(pair if who.get('side', 1) else pair[::-1])
    return who
