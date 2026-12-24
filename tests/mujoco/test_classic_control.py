"""The simple controllers of card 390: what they are told and how the hand gives way (no simulation of a whole run)."""
import numpy as np
import pytest

from tools.classic.hands import Compliance
from tools.classic.numbers import FIRST, MEAN, numbers
from tools.classic.run import LOCKED, METHODS, TASKS, TEST, jobs_of
from tools.classic.search import RANGE, SOFT_STAGES, STAGES, candidates, people_of


def test_the_hand_gives_way_along_the_force_and_comes_back():
    c = Compliance(stiff=100.0, slow=0.3, dead=1.0)
    c.feel([0, 0, -2.0])                                                # the cloth's own weight counts as zero
    for _ in range(60):
        e = c.feel([0, -6.0, -2.0])
    assert np.allclose(e, [0, -0.05, 0], atol=1e-4)                     # (6 N - 1 N) / 100 N/m
    for _ in range(60):
        e = c.feel([0, 0.5, -2.0])
    assert np.linalg.norm(e) < 1e-4


@pytest.mark.parametrize('task', TASKS)
def test_every_setting_uses_known_numbers_and_people_are_used_ones(task):
    assert set(RANGE[task]) <= set(FIRST[task]) and task in MEAN
    for m in ('fixed', 'follows', 'gives way'):
        stages = (SOFT_STAGES if m == 'gives way' else STAGES)[task]
        assert sum(a * b for a, b in stages) <= 300                     # the card's limit
        for c in candidates(task, m, stages[0][0]):
            numbers(task, m, c)
    P = people_of(task, 45)
    assert len(set(P)) == 45 and not set(P) & (set(LOCKED) | set(TEST))
    a, b = numbers(task, 'follows'), numbers(task, 'gives way')
    assert all(a[k] == b[k] for k in RANGE[task])                       # the same path


def test_every_person_meets_every_method_once():
    for t in TASKS:
        J = [j for g in jobs_of([t], METHODS, TEST) for j in g]
        assert len(J) == len(set(J)) == 600
