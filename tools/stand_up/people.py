"""Who sits there: a new person for every number."""
import numpy as np

GROUPS = ('both legs weak', 'one side weaker', 'lets others work', 'a knee gives way')


def draw(person):
    """``can``: what the legs can do when the hips leave the seat, as a share of what it takes to get up alone (body.Wish.able): 0.55 to 0.95, so everybody needs help and nobody
    has to be carried. ``uneven``: the weaker leg's strength as a share of the other's. ``lazy``: how much less a person does when they are helped a lot. ``gives_way``: how far
    up the person is when one knee goes soft, for ``soft`` seconds. ``grip``: friction of the belt on the clothes. ``lean``: how far they lean forward if they can, rad."""
    r, group = np.random.default_rng([367, person]), GROUPS[person % 4]
    u = lambda a, b: float(r.uniform(a, b))                                                              # noqa: E731
    who = dict(person=person, group=group, gender=str(r.choice(['male', 'female'])), height=u(0.92, 1.08), thickness=u(0.88, 1.15), seat=u(0.42, 0.50), tuck=u(0.07, 0.15), forward=u(-0.01, 0.03),
               lean=u(0.45, 0.85), quick=u(0.9, 1.4), wait=u(0.2, 0.6), can=u(0.55, 0.95), grip=u(0.30, 0.60), side=int(r.integers(2)), noise=0.04, patience=8.0,
               uneven=1.0, lazy=0.0, gives_way=0.0, soft=0.0, strength=(1.0, 1.0))
    who['seen'] = dict(feet=u(-0.02, 0.02), rise=u(-0.03, 0.03), weight=u(0.95, 1.05))      # what the robot gets wrong: where the feet are, how much higher the belt will be, the weight
    weak, lazy, way, soft = u(0.4, 0.75), u(0.15, 0.40), u(0.25, 0.75), u(0.4, 0.8)
    if group == 'one side weaker':
        who['uneven'] = weak
    if group == 'lets others work':
        who['lazy'] = lazy
    if group == 'a knee gives way':
        who.update(gives_way=way, soft=soft)
    return who


def fit_strength(who, able):
    """Sets the legs' strength so that together they can do ``who['can']``; ``able``: what they can do at strength 1."""
    k = who['can'] / able
    a = who['uneven']
    pair = [k * 2 / (1 + a), k * 2 * a / (1 + a)]                      # strong, weak
    who['strength'] = tuple(pair if who.get('side', 1) else pair[::-1])      # side 0: the right leg is the weaker one
    return who
