"""The fresh-scene scorer refuses unmatched scenes and keeps PR 26's not-interpretable rule."""
import pytest

import smolvla_hold_score as hs

SEEDS = (1, 2, 3, 4)


def row(seed, method='smolvla', t=1.0, grasps=2):
    return dict(seed=seed, method=method, t=t, o=0.1, peak_head=0.0, peak_force_n=0.0, completion=False, grasps=grasps,
                reset_sha='sha%d' % seed)


def data(teacher_grasps=2):
    sc = [row(s, m, grasps=teacher_grasps if m == 'fixed_two_pull' else 1) for s in SEEDS for m in ('fixed_two_pull', 'single_script')]
    runs = {k: [row(s) for s in SEEDS] for k in ('unfiltered_a', 'unfiltered_b', 'hold')}
    return runs, sc


def test_scores_matched_scenes():
    S, v = hs.score_fresh(*data(), seeds=SEEDS)
    assert v['hold']['gate'] == 'PASS' and v['hold']['effect'] == 'no clear effect' and S['hold']['n'] == 4


def test_missing_scene_stops_the_scoring():
    runs, sc = data()
    runs['hold'] = runs['hold'][:-1]
    with pytest.raises(SystemExit, match='NOT SCOREABLE: hold'):
        hs.score_fresh(runs, sc, seeds=SEEDS)


def test_skipped_and_repeated_scenes_stop_the_scoring():
    runs, sc = data()
    runs['unfiltered_a'][0] = dict(seed=1, skipped='no start')
    with pytest.raises(SystemExit, match='NOT SCOREABLE: unfiltered_a'):
        hs.score_fresh(runs, sc, seeds=SEEDS)
    runs, sc = data()
    runs['hold'].append(row(1))
    with pytest.raises(SystemExit, match='NOT SCOREABLE: hold'):
        hs.score_fresh(runs, sc, seeds=SEEDS)


def test_reset_mismatch_stops_the_scoring():
    runs, sc = data()
    runs['hold'][0]['reset_sha'] = 'other'
    with pytest.raises(SystemExit, match='reset mismatch'):
        hs.score_fresh(runs, sc, seeds=SEEDS)


def test_teacher_without_grasp_on_three_scenes_gives_no_verdict():
    runs, sc = data()
    n = 0
    for r in sc:
        if r['method'] == 'fixed_two_pull' and n < 3:
            r['grasps'] = 0
            n += 1
    _, v = hs.score_fresh(runs, sc, seeds=SEEDS)
    assert {v[k]['gate'] for k in v} == {'NOT INTERPRETABLE'}
