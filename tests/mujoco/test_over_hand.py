"""Where a sleeve leaves the arm (card 516): known answers."""
from types import SimpleNamespace as S

import numpy as np
import pytest

from tools.dressing_path.ring import through
from tools.over_hand import count

LINE = np.array([[0, 0, 0.0], [0, 0, -0.3], [0.27, 0, -0.3], [0.45, 0, -0.3]])       # shoulder, elbow, wrist, finger tips: bent by 90 degrees


def tube(middle, along, r=0.06, n=12):
    """A ring round the arm."""
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    a = np.array([0, 1.0, 0])
    b = np.cross(along, a)
    return np.array(middle) + r * (np.cos(w)[:, None] * a + np.sin(w)[:, None] * b)


def on_arm(s):
    """The ring whose middle is ``s`` m along the arm from the shoulder; past the finger tips it goes on straight."""
    return tube([0, 0, -s], np.array([0, 0, -1.0])) if s < 0.3 else tube([s - 0.3, 0, -0.3], np.array([1.0, 0, 0]))


def follow(poses, monkeypatch):
    monkeypatch.setattr(count, 'ARM_LINE', lambda u: LINE)
    r = count.Rings()
    r.trace = None
    sim = S(data=S(xpos=np.concatenate(poses[0])))
    u = S(sim=sim, sleeve=S(N_ALONG=9, N_AROUND=12, body_of=np.arange(108)))
    r.begin(u, None)
    for p in poses[1:]:
        sim.data.xpos = np.concatenate(p)
        r.read(sim)
    return r.end()


START = [0.12 + 0.02 * k for k in range(9)]


def test_the_sum_is_that_of_the_ring_rule():
    g = np.random.default_rng(0)
    w = np.linspace(0, 2 * np.pi, 12, endpoint=False)
    for _ in range(200):
        R = np.array([np.c_[0.1 * np.cos(w), 0.1 * np.sin(w), 0 * w] + 0.05 * g.normal(size=(12, 3)) + 0.08 * g.normal(size=3) for _ in range(9)])
        L = 0.4 * g.normal(size=(4, 3))
        net, last = count.crossings(R, L)
        for k in range(9):
            n, at = through(R[k], L)
            assert n == net[k] and abs(max([i + t for i, t in at], default=-1) - last[k]) < 1e-6


def test_over_the_hand(monkeypatch):
    places, bad = follow([[on_arm(s + d) for s in START] for d in np.arange(0, 0.8, 0.004)], monkeypatch)
    assert bad == 0 and max(places) < 1


def test_sideways_through_the_arm(monkeypatch):
    places, bad = follow([[on_arm(s) + [d, 0, 0] for s in START] for d in np.arange(0, 0.6, 0.004)], monkeypatch)
    assert bad == 9 and min(places) > 40                                   # the elbow is 45 cm from the finger tips


def test_the_sleeve_stays_on(monkeypatch):
    places, bad = follow([[on_arm(s + d) for s in START] for d in np.arange(0, 0.2, 0.004)], monkeypatch)
    assert places == ['on'] * 9 and bad == 0


@pytest.mark.parametrize('n', [1, 4])
def test_some_rings_through(monkeypatch, n):
    """The first ``n`` rings go sideways, the others over the hand; a ring that was lost for a moment and came back counts by its last place."""
    poses = [[on_arm(s) + ([d, 0, 0] if k < n else 0) if k < n else on_arm(s + d) for k, s in enumerate(START)] for d in np.arange(0, 0.8, 0.004)]
    poses[5] = [p + [5.0, 0, 0] for p in poses[5]]
    _, bad = follow(poses, monkeypatch)
    assert bad == n


def test_a_low_arm_lies_on_the_armrest(monkeypatch):
    """Hub card #516: a woman's low arm stands on the wheelchair's armrest; held 3 cm over it the upper arm hangs less low."""
    from tools.over_hand.many import lifted, room
    from tools.sleeve_off import run as off
    u = off.scene('Jaco', 'nominal')
    change, now, asked = lifted(u, 'low', 446006, 30)
    assert asked < 0 and now >= 30 and change['shoulder_x'] < 25
    assert lifted(u, 'same', 446006, 30)[0] == dict(shoulder_x=0.0)       # nothing changes where there is room
    assert abs(room(u, off.ARMS['low']) - asked) < 1e-6
