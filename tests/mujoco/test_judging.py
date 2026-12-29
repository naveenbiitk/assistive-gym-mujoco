"""Card 531, second round: a run is judged by the state in which it ended and by its numbers as they are, not rounded; a line exactly through the middle, an edge or a corner of a ring's surface is in the ring, once."""
import json
from types import SimpleNamespace

import numpy as np
import pytest

pytest.importorskip('mujoco')

from tools.dressing_path import ring as rings                              # noqa: E402
from tools.dressing_path.ring import along_arm, through                    # noqa: E402

UP = np.array([[0, 0, 0.2], [0, 0, -0.1], [0, 0, -0.4]])                   # two pieces of a line down through z = 0


def a_ring(n=12, r=0.07, turn=0.0):
    a = np.linspace(0, 2 * np.pi, n + 1)[:-1] + turn
    return np.stack([r * np.cos(a), r * np.sin(a), 0 * a], axis=1)


def one_by_one(loop, line):
    """As ``through`` was until this card, triangle by triangle."""
    centre, net, at = loop.mean(axis=0), 0, []
    for k, (a, b) in enumerate(zip(line[:-1], line[1:])):
        for p, q in zip(loop, np.roll(loop, -1, axis=0)):
            M = np.array([a - b, p - centre, q - centre]).T
            det = np.linalg.det(M)
            if abs(det) < 1e-15:
                continue
            t, u, v = np.linalg.solve(M, a - centre)
            if 0 <= t < 1 and u >= 0 and v > 0 and u + v <= 1:
                net += int(np.sign(det))
                at.append((k, float(t)))
    return net, at


@pytest.mark.parametrize('n', (3, 8, 12, 24))
@pytest.mark.parametrize('turn', (0.0, 0.1, 1.234))
def test_the_middle_an_edge_and_a_corner_count_once(n, turn):
    loop = a_ring(n, turn=turn)
    c = loop.mean(axis=0)
    places = {'middle': c, **{'edge %d' % k: c + 0.6 * (p - c) for k, p in enumerate(loop)}, **{'corner %d' % k: p for k, p in enumerate(loop)}, **{'ring %d' % k: (p + q) / 2 for k, (p, q) in enumerate(zip(loop, np.roll(loop, 1, axis=0)))}}
    for name, x in places.items():
        for line in (UP + x, UP[::-1] + x, np.array([x + [0.1, 0.03, 0.2], x - [0.1, 0.03, 0.2]]), UP + x - [0, 0, 0.2], UP + x + [0, 0, 0.1]):      # the last two: one of the line's own points is exactly there
            net, at = through(loop, line)
            assert abs(net) == 1 == len(at) or x is not c and np.array_equal(line[0], x), (name, net, at)      # the line may begin there: then it is on either side
        for w in np.linspace(0, 6, 7):                                     # the same turned in space: now rounding decides on which side a number falls
            R = np.linalg.qr(np.random.default_rng(int(w)).normal(size=(3, 3)))[0]
            assert abs(through(loop @ R.T + w, (UP + x) @ R.T + w)[0]) == 1, name


def test_beside_the_ring_and_touching_it_is_nothing():
    loop = a_ring()
    assert through(loop, UP + [0.0701, 0, 0]) == (0, [])
    for x in ([0, 0, 0], [0.03, 0, 0], [0.02, 0.01, 0]):                   # there and back again
        assert through(loop, np.array([[0, 0, 0.2], [0, 0, 0], [0.1, 0, 0.2]]) + x)[0] == 0
        assert through(loop, np.array([[0, 0, 0.2], [0, 0, -0.1], [0.01, 0, 0.2]]) + x)[0] == 0


def test_every_other_line_counts_as_before():
    r, hits = np.random.default_rng(531), 0
    for _ in range(400):
        loop = a_ring(r=0.1) + r.normal(scale=0.03, size=(12, 3))
        line = np.cumsum(np.vstack([r.normal(scale=0.05, size=3) - [0, 0, 0.2], r.normal(scale=0.1, size=(3, 3)) + [0, 0, 0.13]]), axis=0)
        (n, at), (m, more) = one_by_one(loop, line), through(loop, line)
        assert n == m and [k for k, _ in at] == [k for k, _ in more] and np.allclose([t for _, t in at], [t for _, t in more])
        hits += bool(at)
    assert hits > 100


@pytest.mark.parametrize('share', (0.4, 0.58, 0.65))
@pytest.mark.parametrize('bend', (180, 120, 90))
def test_a_ring_with_the_arm_exactly_in_its_middle_scores_where_it_is(share, bend):
    a = np.radians(bend)
    shoulder = 0.28 * np.array([0, -np.cos(a), np.sin(a)])
    along, side = shoulder / 0.28, np.array([1.0, 0, 0])
    line = np.array([1.2 * shoulder, shoulder, [0, 0, 0], [0, -0.29, 0], [0, -0.38, 0]])
    loop = share * shoulder + a_ring() @ np.array([side, np.cross(along, side), along])
    assert abs(along_arm(loop, line) - share) < 0.01


def test_a_sleeve_that_hangs_exactly_round_the_arm_is_still_on():
    from tools.sleeve_off.run import _on
    s = np.concatenate([a_ring() + [0, 0, z] for z in np.linspace(-0.11, 0.11, 9)])
    u = SimpleNamespace(sleeve=SimpleNamespace(positions=lambda: s, N_AROUND=12, N_ALONG=9))
    assert _on(u, [[0, 0, 0.5], [0, 0, 0.2], [0, 0, -0.4]]) == 9
    assert _on(u, [[0, 0, 0.5], [0, 0, 0.0], [0, 0, -0.4]]) == 9          # the elbow exactly in one ring's middle
    assert _on(u, [[0.08, 0, 0.5], [0.08, 0, 0.2], [0.08, 0, -0.4]]) == 0


def test_cloth_exactly_on_the_middle_line_is_a_crossing():
    from tools.firm_contacts.crossing import Watch
    T, line = np.array([[0, 1, 2], [0, 2, 3]]), np.array([[0, 0, z] for z in (-0.4, -0.35, -0.3, 0, 0.3, 0.35)])
    flat = np.array([[0, 0, 0], [0.03, 0, 0], [0, 0.03, 0], [-0.03, 0, 0.0]])
    for name, x in dict(corner=[0, 0, 0.1], edge=[0, -0.01, 0.1], face=[-0.005, -0.005, 0.1], joint=[-0.005, -0.005, 0]).items():
        w = Watch(T, [0.04, 0.03, 0.04])
        w.look(flat + x, line)
        assert w.row()['crossed'] == 1, name


def test_the_last_state_of_a_run_is_looked_at_too(monkeypatch):
    """After a physics step the places in the data are those from before it."""
    import mujoco

    from assistive_mujoco.core.sim import Simulator
    from tools.compare import sleeve as on
    from tools.firm_contacts import crossing
    from tools.sleeve_off import run as off
    from assistive_mujoco.envs.agents.sleeve import Sleeve
    for where, name in ((Simulator, 'physics_step'), (Simulator, 'step'), (Sleeve, 'place'), (on, 'start'), (off, 'ready')):
        monkeypatch.setattr(where, name, getattr(where, name))             # all as it was afterwards
    monkeypatch.setattr(Simulator, 'crossings', None, raising=False)
    crossing.install()
    m = mujoco.MjModel.from_xml_string('<mujoco><worldbody><body name="a" pos="0 0 1"><freejoint/><geom size=".1"/></body></worldbody></mujoco>')
    sim, seen = Simulator(m, 0.01, (0, 0, -9.81), 10), []
    watch = SimpleNamespace(look=lambda x, line: seen.append(float(line[0, 2])))
    monkeypatch.setattr(crossing, 'NOW', dict(sim=sim, watch=watch, cloth=slice(0, 0), arm=SimpleNamespace(line=lambda d, tip: d.xpos[1:2].copy())))
    sim.step()
    sim.step()
    assert seen[-1] == sim.data.qpos[2] and len(set(seen)) == 21           # 20 steps and where they began
    w, x, line = crossing.Watch(np.array([[0, 1, 2]]), [0.04, 0.03, 0.04]), np.eye(3), np.arange(18.0).reshape(6, 3)
    for _ in range(3):                                                     # the same moment looked at again is one step
        w.look(x, line)
    assert w.step == 1


# ---------------------------------------------------------------- the numbers as they are
class Env:
    def __init__(self, force, link=0.0):
        self.unwrapped, self.gender, self.n, self.force, self.link = self, 'male', 0, force, link
        self.sim = SimpleNamespace(forward=lambda: setattr(self, 'fresh', True), model=None, data=None)
        self.robot_force_newtons, self.fresh = link, False

    def step(self, action):
        self.n, self.fresh = self.n + 1, False
        return None, 0, False, self.n % 3 == 0, dict(largest_forces_newtons=(self.force, self.force - self.link, self.link), total_force_on_human_newtons=0.0)


@pytest.mark.parametrize('up, force, good, good15', ((0.5996, 5.0, 0, 0), (0.6, 10.0, 1, 1), (0.7, 10.004, 0, 1), (0.7, 15.004, 0, 0), (0.59951, 10.004, 0, 0)))
def test_sleeve_on_is_judged_by_the_numbers_as_they_are(monkeypatch, up, force, good, good15):
    from tools.compare import sleeve
    from tools.tuned_script import run as script
    env = Env(force)

    def read(u):
        assert u.fresh                                                      # the state in which the run ended
        return up
    monkeypatch.setattr(sleeve, 'start', lambda *a: (env, 'hand', 1.0))
    monkeypatch.setattr(sleeve, 'method', lambda *a: SimpleNamespace(action=lambda: np.zeros(3)))
    monkeypatch.setattr(rings, 'as_told', lambda u: __import__('contextlib').nullcontext())
    monkeypatch.setattr(rings, 'ring_up', lambda u: (read(u), 0))
    monkeypatch.setattr(rings, 'up_the_arm', read)
    monkeypatch.setattr(script, 'arm_radius', lambda u: 0.04)
    for skin in ('', 'arm, shared'):
        monkeypatch.setenv('ASSISTIVE_CLOTH_SKIN', skin)
        r = sleeve.episode(('PR2', 'nominal', 'x', 611000))
        assert (r['error'], r['good'], r['good15']) == ('', good, good15)
        assert (float(str(r['up'])), float(str(r['peak_n']))) == (up, force)      # the verdict can be made again from what the file says


OFF = dict(error='', up_moved=0.7, rings_left=0, off_n=5.0, off_robot_n=0.0, start_why='', rings_on=9, moved_n=3.0, prep_n=4.0, start_mm='40.0 20.0 20.0')


@pytest.mark.parametrize('change, good, good15, start', ((dict(), 1, 1, ''), (dict(off_n=10.004), 0, 1, ''), (dict(off_n=15.004), 0, 0, ''), (dict(rings_left=1), 0, 0, ''),
                                                         (dict(up_moved=0.3996), 0, 0, 'was not on'), (dict(start_why='pressed over 10 N', prep_n=10.004), 0, 0, 'was not on')))
def test_sleeve_off_without_a_valid_start_is_never_good_and_the_start_stays_in_the_row(monkeypatch, change, good, good15, start):
    from tools.compare import others, sizes
    from tools.sleeve_off import run as off
    from tools.thick_bodies import off as thick
    from tools.tuned_script import run as script
    monkeypatch.setenv('ASSISTIVE_CLOTH_SKIN', 'arm, shared')
    u = SimpleNamespace(gender='male', sleeve=SimpleNamespace())
    monkeypatch.setattr(off, 'scene', lambda *a: u)
    monkeypatch.setattr(thick, 'scene_new', lambda *a: u)
    monkeypatch.setattr(script, 'arm_radius', lambda u: 0.04)
    monkeypatch.setattr(off, 'episode', lambda job, watch=None: dict(OFF, **change))
    monkeypatch.setattr(sizes, 'scene', lambda *a: 'nominal')
    for who in ('', 'today'):                                              # the usual body and the real sizes go different ways
        monkeypatch.setattr(sizes, 'puts_on', lambda: who and 'new')
        r = others.episode(('sleeve off', 'PR2', 'same', 'script', 612000))
        assert (r['error'], r['good'], r['good15'], r['start']) == ('', good, good15, start), who
        raw = json.loads(r['raw'])
        assert all(raw[k] == v for k, v in dict(OFF, **change).items() if v != ''), who


def test_a_row_that_crossed_or_had_no_valid_start_is_not_good(monkeypatch):
    from tools.firm_contacts import crossing
    monkeypatch.setattr(crossing, 'NOW', {})
    assert crossing.judged(dict(good=1, good15=1, error='', start='was not on'))['good15'] == 0
    watch = SimpleNamespace(row=lambda dt: dict(crossed=0))
    monkeypatch.setattr(crossing, 'NOW', dict(watch=watch, model=SimpleNamespace(opt=SimpleNamespace(timestep=0.001))))
    for change, good in ((dict(), 1), (dict(start='was not on'), 0), (dict(error='stopped'), 0)):
        r = crossing.judged(dict(dict(good=1, good15=1, error='', start=''), **change))
        assert (r['good'], r['good15']) == (good, good)


@pytest.mark.parametrize('prep_n, room_mm, up, why', ((10.00004, 40.0, 0.7, 'pressed over 10 N'), (5.0, 29.99996, 0.7, 'no room to the chair'), (5.0, 40.0, 0.3996, 'middle ring too low'), (10.0, 30.0, 0.4, '')))
def test_the_start_is_judged_by_the_numbers_as_they_are(monkeypatch, prep_n, room_mm, up, why):
    from tools.firm_contacts import crossing
    from tools.sleeve_off import room, stand
    from tools.sleeve_off import run as off
    monkeypatch.setattr(crossing, 'wanted', lambda: True)
    u = Env(prep_n)
    u.sleeve = type('Sleeve', (), dict(held_by_garment=lambda self, place: None, CUFF_RADIUS=0.075, place=lambda self, gripper: None))()      # methods of a class, as Press takes 'place' from there
    u.sim = SimpleNamespace(substep_hooks=[])
    line = tuple(np.array(x, float) for x in ([0, 0, 0.3], [0, 0, 0], [0, -0.3, 0], [0, -0.4, 0]))
    monkeypatch.setattr(stand, 'Clear', lambda *a: SimpleNamespace(delta=0.0, back=lambda: None))
    monkeypatch.setattr(off, 'put_on', lambda u, person, watch: (None, [], prep_n, 3))
    monkeypatch.setattr(off, 'Walk', lambda *a, **k: SimpleNamespace(done=True, action=lambda: np.zeros(3)))
    monkeypatch.setattr(off, 'move_arm', lambda *a: None)
    monkeypatch.setattr(off, 'arm_line', lambda u: line)
    monkeypatch.setattr(off, 'rings', lambda u: 9)
    monkeypatch.setattr(off, 'rings_end', lambda u: 9)
    monkeypatch.setattr(rings, 'ring_up', lambda u: (up, 0))
    monkeypatch.setattr(rings, 'up_the_arm', lambda u: up)
    monkeypatch.setattr(room, 'Gaps', lambda u: SimpleNamespace(now=lambda: (room_mm / 1000, 0.02, 0.02)))
    row = {}
    off.ready(u, 'same', 612000, row)
    assert row['start_why'] == why
    assert room.faults({k: str(v) for k, v in row.items()}) == ([why] if why else [])      # and again from what the file says


@pytest.mark.parametrize('task, share', (('bib', 'cover_min'), ('blanket', 'cover_min'), ('towel', 'target_min')))
def test_bib_blanket_and_towel_are_judged_by_the_numbers_as_they_are(monkeypatch, task, share):
    import importlib

    from tools.compare import others
    monkeypatch.delenv('ASSISTIVE_SCENE', raising=False)
    monkeypatch.delenv('ASSISTIVE_SIZES', raising=False)
    monkeypatch.setenv('ASSISTIVE_MORE', '')
    scene = importlib.import_module(others.TASKS[task]['module'].replace('.run', '.scene'))
    said = {}

    class Scene:
        peak = {}

        def __init__(self, *a):
            pass

        def run(self, *a):
            fine = dict(cover_min=0.95, cover_end=1.0, face_max=0.0, head_max=0.0, head_after=0.0, neck_n=0.0, cloth_n=5.0, robot_person_n=0.0, robots_n=0.0, robot_chair_n=0.0, robot_bed_n=0.0)
            return dict(fine, **said)
    monkeypatch.setattr(scene, dict(bib='Bib', blanket='Cover', towel='Lay')[task], Scene)
    for change, good in ((dict(), (1, 1)), (dict(cover_min=0.9), (1, 1)), (dict(cover_min=0.89996), (0, 0)), (dict(cloth_n=10.00004), (0, 1)), (dict(cloth_n=15.00004), (0, 0)), (dict(robot_person_n=1.00004), (0, 0))):
        said.clear()
        said.update(change)
        r = others.episode((task, '', 'chest' if task == 'towel' else '', 'script', 446030))
        assert (r['error'], r['good'], r['good15']) == ('', *good), change
        raw = json.loads(r['raw'])
        assert r['up'] == raw[share] == {**dict(cover_min=0.95), **change}['cover_min'] and r['peak_n'] == {**dict(cloth_n=5.0), **change}['cloth_n']
