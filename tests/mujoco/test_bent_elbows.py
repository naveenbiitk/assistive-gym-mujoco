"""Sleeve off, elbows bent further (hub card #524): how far the hand may go past the elbow before the cuff is a tight band round its inside."""
from types import SimpleNamespace

import numpy as np

from tools.sleeve_off.run import crook, slack

SLEEVE = SimpleNamespace(sleeve=SimpleNamespace(N_AROUND=12, CUFF_RADIUS=0.075, BASE_RADIUS=0.11))
UP = np.array([0.0, 0.0, 1.0])


def forearm(inner):
    a = np.radians(inner)
    return np.array([np.sin(a), 0.0, np.cos(a)])


def test_the_inside_of_the_elbow_touches_both_parts_of_the_arm():
    for inner in (60, 90, 120):
        c, along = crook(np.zeros(3), UP, forearm(inner)), forearm(inner)
        assert np.isclose(np.linalg.norm(c - (c @ UP) * UP), 0.045) and np.isclose(np.linalg.norm(c - (c @ along) * along), 0.045)


def test_the_hand_stops_where_the_cuff_would_be_tight():
    held = np.array([0.0, 0.05, 0.05])                                     # 5 cm to the side, 5 cm above the elbow
    far = [slack(SLEEVE, held, np.zeros(3), UP, forearm(x), 0.24, 'cuff', 0.03) for x in (60, 90, 120)]
    assert far[0] < far[1] < far[2] < 0.24                                 # the further the elbow is bent, the nearer it stops
    band = 12 * 0.075 * np.sin(np.pi / 12)
    for x, inner in zip(far, (60, 90, 120)):
        d = np.linalg.norm(held * [1, 1, 0] - x * UP - crook(np.zeros(3), UP, forearm(inner)))
        assert band - 0.03 - 0.005 < d <= band - 0.03 + 1e-9


def test_a_wide_edge_and_a_short_way_change_nothing():
    held = np.array([0.0, 0.05, 0.05])
    assert np.isclose(slack(SLEEVE, held, np.zeros(3), UP, forearm(60), 0.10, 'top', 0.03), 0.10)
    assert slack(SLEEVE, held + [0, 1, 0], np.zeros(3), UP, forearm(60), 0.10, 'cuff', 0.03) == 0.0


def test_only_a_bent_elbow_gets_the_new_numbers():
    """``undress`` stops at the first move: which numbers it goes with."""
    import pytest

    from tools.bent_elbows.table import NEW, OLD
    from tools.compare.others import split
    from tools.sleeve_off import run as off

    new, old = (off.way_of(split('sleeve off', m)[2]) for m in (NEW, OLD))
    assert {k for k in new if new[k] != old.get(k)} == {'up_there', 'then', 'first'}
    degrees, heel, tail, times = new['first']
    assert degrees == 100 and heel['quit'] == 8.0 and tail == {'quit': 8.0} and times == 3
    seen = []

    class Seen(Exception):
        pass

    def stop(name):
        def f(u, t, go, over, above, *a, **k):
            seen.append((name, k.get('loop')))
            raise Seen
        return f
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(off, 'push_down', stop('shoulder end down'))
        mp.setattr(off, 'round_the_elbow', stop('round the elbow'))
        for inner in (75, 90):
            line = (0.3 * UP, np.zeros(3), 0.25 * forearm(inner), 0.4 * forearm(inner))
            mp.setattr(off, 'told_line', lambda u, line=line: line)
            for way in (new, old):
                with pytest.raises(Seen):
                    off.undress(SimpleNamespace(), SimpleNamespace(), None, **{k: v for k, v in way.items() if k not in ('wrong', 'slow')})
    assert seen == [('round the elbow', 0.03), ('shoulder end down', None), ('shoulder end down', None), ('shoulder end down', None)]
