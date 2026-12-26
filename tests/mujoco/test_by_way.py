"""The script of points beside the arm (card 434)."""
import numpy as np

from tools.compare.by_way import NUMBERS, frame


def test_frame_is_square_to_the_forearm_and_keeps_its_side():
    s, e, w = np.array([0.1, 0.0, 1.0]), np.array([0.0, -0.1, 0.8]), np.array([0.0, -0.4, 0.8])
    M = frame(s, e, w, np.array([0, 0, 1.0]))
    assert np.allclose(M.T @ M, np.eye(3))
    assert np.allclose(M[:, 0], [0, -1, 0]) and (s - e) @ M[:, 1] > 0 and M[2, 2] > 0
    assert np.allclose(frame(s, e, w, M[:, 2]), M) and np.allclose(frame(s, e, w, -M[:, 2])[:, 2], -M[:, 2])


def test_it_goes_back_when_the_cloth_holds_the_hand_and_then_on_again():
    """Without MuJoCo: only the place on the way counts."""
    from types import SimpleNamespace as N

    from tools.compare import by_way

    s, e, w = np.array([0.15, 0.0, 1.0]), np.array([0.0, -0.05, 0.8]), np.array([0.0, -0.3, 0.8])
    t = by_way.ByWay.__new__(by_way.ByWay)
    d = N(xpos=np.array([s, e, w]), site_xpos=np.array([w + [0, 0, 0.2]]))
    t.env = N(sim=N(data=d), shoulder_id=0, elbow_id=1, wrist_id=2, ee_site=0, action_robot_len=7, cloth_force_newtons=1.0)
    t.n, t.wrong, t.still, t.until, t.out, t.at, t.points, t.thread = dict(NUMBERS), np.zeros(3), 0, None, None, 0.0, None, None
    t._move = lambda err, d: d.site_xpos.__setitem__(0, d.site_xpos[0] + err)                             # the hand gets where it wants to
    real, by_way_ring = None, __import__('tools.dressing_path.ring', fromlist=['ring_up'])
    real, by_way_ring.ring_up = by_way_ring.ring_up, lambda u: (0.0, 0.0)
    try:
        for _ in range(12):
            t.action()
        far = t.at
        assert far > 15
        t.env.cloth_force_newtons = 9.0
        d.site_xpos[0] += [0, 0.1, 0]                                   # held 10 cm behind its place
        t._move = lambda err, d: None
        for _ in range(9):
            t.action()
        assert t.at == far                                              # stands still for a second
        for _ in range(6):
            t.action()
        assert abs(t.at - (far - NUMBERS['retry'])) < 1e-9 or t.at < far
        t.env.cloth_force_newtons = 1.0
        t._move = lambda err, d: d.site_xpos.__setitem__(0, d.site_xpos[0] + err)
        for _ in range(12):
            t.action()
        assert t.at > far
    finally:
        by_way_ring.ring_up = real


def test_the_last_points_turn_with_the_upper_arm():
    """A person whose elbow is bent less has the shoulder further away along the forearm's line; at 90 degrees nothing changes (card 445)."""
    from types import SimpleNamespace as N

    from tools.compare import by_way

    def last(bend, turns, straighter=0, **more):
        b = np.radians(bend)
        e, w = np.array([0.0, 0.0, 0.8]), np.array([0.0, -0.25, 0.8])
        s = e + 0.28 * np.array([np.sin(b), -np.cos(b) * -1, 0.0])
        t = by_way.ByWay.__new__(by_way.ByWay)
        d = N(xpos=np.array([s, e, w]), site_xpos=np.array([w + [0, 0, 0.2]]))
        t.env = N(sim=N(data=d), shoulder_id=0, elbow_id=1, wrist_id=2, ee_site=0, action_robot_len=7, cloth_force_newtons=1.0, gender='male')
        t.n, t.wrong, t.still, t.until, t.out, t.at, t.points, t.thread = dict(NUMBERS, turns=turns, straighter=straighter, **more), np.zeros(3), 0, None, None, 0.0, None, None
        t.by_elbow = turns is None
        t._move = lambda err, d: None
        from tools.dressing_path import ring
        real, ring.ring_up = ring.ring_up, lambda u: (0.0, 0.0)
        try:
            t.action()
        finally:
            ring.ring_up = real
        M = by_way.frame(s, e, w, t.out)
        a = (M.T @ (s - e))[:2] / np.linalg.norm(s - e)
        return t.points[-1, :2] @ a, t.points
    assert np.allclose(last(90, 0)[1], last(90, 2)[1])
    assert np.isclose(last(90, 0)[0], NUMBERS['on']) and np.isclose(last(60, 1)[0], NUMBERS['on'])      # as far up the upper arm as at 90 degrees
    assert last(60, 0)[0] > NUMBERS['on'] + 1
    assert np.allclose(last(105, 0)[1], last(105, 2, 1)[1]) and not np.allclose(last(105, 0)[1], last(105, 2)[1])      # bent more: only left alone with straighter=1
    assert np.allclose(last(60, 2)[1], last(60, 2, 1)[1])
    from tools.compare.by_way import BOTH, numbers                      # by the elbow: the one path or the other, whole (card 467)
    for bend in (60, 76, 78, 90, 105):
        turned, both = last(bend, 2)[1], last(bend, 0, **numbers(BOTH))[1]
        assert not np.allclose(turned, both) and np.allclose(last(bend, None)[1], turned if bend < 77 else both), bend
