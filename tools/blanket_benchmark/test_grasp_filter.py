from grasp_filter import GraspFilter


def test_off_is_passthrough():
    f = GraspFilter()
    held = False
    for step, want in enumerate([0, 1, 0, 1, 1, 0, 0, 1]):
        out = f(bool(want), held, 0.3, step)
        assert out == bool(want)
        held = out
    assert f.ignored_releases == f.refused_grasps == 0


def test_release_inside_hold_is_ignored_then_allowed():
    f = GraspFilter(min_hold_steps=20)
    assert f(True, False, 0.01, 5)
    assert f(False, True, 0.01, 10)          # 5 steps in: kept
    assert f(False, True, 0.01, 24)          # 19 steps in: kept
    assert not f(False, True, 0.01, 25)      # 20 steps in: released
    assert f.ignored_releases == 2


def test_stop_and_abort_release_at_once():
    for flag in ('stop', 'abort'):
        f = GraspFilter(min_hold_steps=1000, max_regrasp_dist=0.05)
        assert f(True, False, 0.01, 0)
        assert not f(True, True, 0.01, 1, **{flag: True})      # even while the policy wants to hold
        assert f.ignored_releases == 0


def test_far_regrasp_refused_near_allowed():
    f = GraspFilter(max_regrasp_dist=0.05)
    assert not f(True, False, 0.09, 0)
    assert f.refused_grasps == 1
    assert f(True, False, 0.04, 1)
    assert not f(False, True, 0.04, 2)       # no hold rule: release goes through


def test_hold_counted_from_the_grasp_the_filter_let_through():
    f = GraspFilter(min_hold_steps=10, max_regrasp_dist=0.05)
    assert not f(True, False, 0.2, 0)        # refused: no hold started
    assert f(True, False, 0.0, 7)
    assert f(False, True, 0.0, 12)           # 5 steps into the real hold
    assert not f(False, True, 0.0, 17)
