"""Card 531: a sleeve that goes through the arm is seen, whatever it does later, and cloth that only touches is not; progress is measured along the arm."""
import numpy as np
import pytest

pytest.importorskip('mujoco')

from assistive_mujoco.envs.agents.sleeve import Sleeve, tube_mesh          # noqa: E402
from tools.dressing_path.ring import along_arm, through                    # noqa: E402
from tools.firm_contacts.crossing import TIP, Watch, distance              # noqa: E402
from tools.sleeve_mesh.mesh import cut_in, weights                         # noqa: E402

RADIUS = np.array([0.043, 0.033, 0.043])                                   # hand, forearm, upper arm


def arm(bend=90.0, upper=0.279, fore=0.29, r=RADIUS):
    """tip (15 mm below the skin), middle of the hand, wrist, elbow, shoulder, middle of the trunk; the forearm along -y from the elbow at 0, the inner angle of the elbow ``bend``."""
    a = np.radians(bend)
    up = np.array([0, -np.cos(a), np.sin(a)])
    S = upper * up
    return np.array([[0, -fore - 2 * r[0] + TIP, 0], [0, -fore - r[0], 0], [0, -fore, 0], [0, 0, 0], S, S + [-0.19, 0, 0]])


def cloth(n=2, radius=0.06):
    """The paper's sleeve, its axis along y, the shoulder end at y=0 and the cuff at y=-0.22."""
    x, T = tube_mesh(Sleeve.N_AROUND, Sleeve.N_ALONG, 0.22, radius, radius)
    T, places = cut_in(T, n)
    return np.vstack([x, weights(places, len(x)) @ x]) if places else x, T


def go(way, line=None, change=None, step=0.001, n=2, radius=0.06):
    """The sleeve moves along the points ``way`` (m), ``step`` at a time."""
    x, T = cloth(n, radius)
    x = change(x) if change else x
    w, line = Watch(T, RADIUS), arm() if line is None else line
    way = np.array(way, float)
    for a, b in zip(way[:-1], way[1:]):
        for s in np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / step))):
            w.look(x + a + s * (b - a), line)
    return w


ON = [0, -0.06, 0]                                                         # on the forearm, 1.6 cm of the cuff over the wrist


def test_off_over_the_hand_is_no_crossing_and_on_neither():
    assert not go([ON, [0, -0.6, 0]]).events
    assert not go([[0, -0.6, 0], ON]).events
    assert not go([ON, [0, -0.6, 0]], change=lambda x: x * [0.044 / 0.06, 1, 0.044 / 0.06]).events      # as tight as the hand


@pytest.mark.parametrize('n', (1, 2, 3))
@pytest.mark.parametrize('step', (0.0005, 0.003, 0.011))
@pytest.mark.parametrize('where', ([1, 0, 0], [0, 0, -1], [0.6, 0, -0.8]))
def test_pulled_sideways_through_the_forearm(n, step, where):
    w = go([ON, np.array(ON) + 0.3 * np.array(where)], n=n, step=step)
    assert w.events and w.events[0]['part'] in ('forearm', 'hand') and w.row()['crossed'] >= 1 and w.deep > 0.9


def test_a_wall_beside_the_arm_goes_through_between_two_steps():
    """A flat patch, parallel to the arm: at no step does the line go through a triangle."""
    g = np.array([[0, y, z] for y in np.linspace(-0.25, -0.05, 9) for z in np.linspace(-0.0333, 0.0412, 5)])
    T = np.array([t for i in range(8) for j in range(4) for a in [5 * i + j] for t in ((a, a + 1, a + 5), (a + 1, a + 6, a + 5))])
    w, line, cut = Watch(T, RADIUS), arm(), 0
    for s in np.arange(0.0603, -0.06, -0.001):
        x = g + [s, 0, 0]
        w.look(x, line)
        cut += sum((distance(x[T], a, b) == 0).any() for a, b in zip(line[:-1], line[1:]))
    assert cut == 0 and len(w.events) == 1


def test_off_between_forearm_and_hand():
    """Only the cuff, 2 cm of it over the wrist, slips off sideways where the arm is thinnest."""
    w = go([[0, -0.09, 0], [0.2, -0.09, 0]])
    assert w.events and 5 < w.events[0]['cm'] < 13


def test_in_and_back_again_is_seen_though_the_end_is_right():
    w = go([ON, [0.075, -0.06, 0], ON, [0, -0.6, 0]])
    assert w.events and not w.row()['crossed_end'] and w.deep > 0.9
    short = go([ON, [0.04, -0.06, 0], ON])                                 # 1.3 cm into the forearm, not to its middle: pushed out where it came in
    assert not short.events and 0.3 < short.deep < 0.9


def test_touching_folding_and_sinking_in_a_little_is_no_crossing():
    def crumpled(x):
        """Closed up along the arm, like a pushed-up sleeve, and squashed flat on the forearm, sunk in by 2 mm."""
        r = np.hypot(x[:, 0], x[:, 2])
        a = np.arctan2(x[:, 0], x[:, 2])
        r = 0.031 + 0.03 * np.abs(np.sin(40 * x[:, 1])) * (r > 0)
        return np.stack([r * np.sin(a), -0.1 + 0.3 * (x[:, 1] + 0.1) + 0.02 * np.sin(3 * a), r * np.cos(a)], axis=1)
    w = go([[0, 0, 0], [0, -0.03, 0]], change=crumpled)
    assert not w.events and 0 < w.deep < 0.3
    beside = go([[0.2, -0.06, 0], [0.094, -0.06, 0], [0.2, -0.06, 0]])     # the whole sleeve beside the arm, pressed against it
    assert not beside.events


def test_the_hand_of_this_person():
    """A hand 1.5 times as large: the sleeve pulled sideways off its tip is a crossing there, and with the usual hand it isn't on the arm at all."""
    big = np.array([0.0645, 0.05, 0.0645])
    way = [[0, -0.375, 0], [0.2, -0.375, 0]]
    assert go(way, arm(r=big)).events and not go(way, arm()).events


def test_the_arm_moves_and_the_sleeve_stands_still():
    x, T = cloth()
    w = Watch(T, RADIUS)
    for s in np.linspace(0, 0.2, 150):
        w.look(x + ON, arm() + [0, 0, s])
    assert w.events


@pytest.mark.parametrize('bend', (180, 135, 110, 90, 70))
@pytest.mark.parametrize('share', (0.1, 0.2, 0.3, 0.4, 0.5, 0.58, 0.6, 0.7, 0.8, 0.9))
@pytest.mark.parametrize('beside', (0.0, 0.03, 0.05))
@pytest.mark.parametrize('tilt', (0, 20, 40))
def test_a_ring_scores_where_it_is_along_the_arm(bend, share, beside, tilt):
    tip, _, wrist, elbow, shoulder, _ = arm(bend)
    along = (shoulder - elbow) / np.linalg.norm(shoulder - elbow)
    p, q = np.array([1.0, 0, 0]), np.cross(along, [1.0, 0, 0])
    a, seen = np.linspace(0, 2 * np.pi, 13)[:-1] + 0.1, 0
    for way in (p, -p, q, -q):                                             # it hangs beside the arm's middle and leans
        for lean in (tilt, -tilt):
            side = np.cos(np.radians(lean)) * q + np.sin(np.radians(lean)) * along
            ring = elbow + share * (shoulder - elbow) + beside * way + 0.07 * (np.cos(a)[:, None] * p + np.sin(a)[:, None] * side)
            line = np.array([shoulder + RADIUS[2] * along, shoulder, elbow, wrist, tip])
            net, at = through(ring, line)
            if not net or any(k > 1 for k, _ in at):                           # close to a bent elbow such a ring has the forearm in it as well, or its middle beyond the elbow: not a ring on the upper arm
                assert share < 0.4 and (tilt or bend < 90)
                continue
            seen += 1
            assert abs(along_arm(ring, line) - share) < 0.01, (way, lean)
    assert seen or share < 0.3


def test_the_measure_until_now_gives_61_for_58():
    elbow, shoulder = arm(180)[3:5]
    middle = elbow + 0.58 * (shoulder - elbow) + [0.053, 0, 0]
    assert round(np.linalg.norm(middle - elbow) / np.linalg.norm(shoulder - elbow), 2) == 0.61


def test_not_in_the_ring_or_below_the_elbow_is_nothing():
    a, line = np.linspace(0, 2 * np.pi, 13)[:-1], arm(90)[::-1]
    ring = 0.07 * np.stack([np.cos(a), 0 * a, np.sin(a)], axis=1)
    assert along_arm(ring + [0, -0.15, 0], line) == 0 == along_arm(ring + [0.2, -0.1, 0], line)


def test_a_success_with_a_crossing_is_no_success_and_the_old_simulation_is_not_touched(monkeypatch):
    from types import SimpleNamespace

    from tools.firm_contacts import crossing
    monkeypatch.setenv('ASSISTIVE_CLOTH_SKIN', 'arm, shared')
    assert crossing.wanted()
    model, row = SimpleNamespace(opt=SimpleNamespace(timestep=0.00125)), dict(good=1, good15=1, up=0.7, error='')
    for way, good in (([ON, [0.3, -0.06, 0]], 0), ([ON, [0, -0.6, 0]], 1)):
        monkeypatch.setattr(crossing, 'NOW', dict(watch=go(way), model=model))
        r = crossing.judged(row)
        assert (r['good'], r['good15'], bool(r['crossed'])) == (good, good, not good) and set(crossing.SEEN) <= {*r, 'up_line'}
    monkeypatch.setattr(crossing, 'NOW', {})                               # nobody watched: not good either
    assert crossing.judged(row)['good'] == 0
    for other in ('', 'arm'):
        monkeypatch.setenv('ASSISTIVE_CLOTH_SKIN', other)
        assert not crossing.wanted()


def test_the_line_lies_inside_the_real_arm_and_ends_below_this_persons_finger_tips(monkeypatch):
    import mujoco

    from tools.compare import sleeve
    from tools.firm_contacts.crossing import Arm
    from tools.tuned_script import run as script
    monkeypatch.setenv('ASSISTIVE_WRIST', 'measured')                      # without it forearm and hand touch in one point
    script._ENVS.clear()
    env, _, _ = sleeve.start('Jaco', 'large', 611021)
    m, d = env.unwrapped.sim.model, env.unwrapped.sim.data
    script._ENVS.clear()
    a = Arm(m)
    L = a.line(d, TIP)
    hand = m.geom('human/left_hand').id
    assert abs(np.linalg.norm(L[0] - d.geom_xpos[hand]) - (m.geom_size[hand, 0] - TIP)) < 1e-9
    solid = [g for g in range(m.ngeom) if m.geom_contype[g] & 4 and m.body(int(m.geom_bodyid[g])).name.startswith('human/')]
    w = []
    for p, q in zip(L[:-1], L[1:]):
        for s in np.linspace(0, 1, 15):
            x = p + s * (q - p)
            depth = 0.0
            for g in solid:
                y = d.geom_xmat[g].reshape(3, 3).T @ (x - d.geom_xpos[g])
                if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_CAPSULE:
                    y[2] -= np.clip(y[2], -m.geom_size[g, 1], m.geom_size[g, 1])
                elif m.geom_type[g] != mujoco.mjtGeom.mjGEOM_SPHERE:
                    continue
                depth = max(depth, m.geom_size[g, 0] - np.linalg.norm(y))
            w.append(depth)
    assert min(w) > 0.0149
