"""The hand of tools/let_go/shoulder.py leads the sleeve where it should, also when it turns (card 404)."""
import os

import numpy as np
import pytest

pytest.importorskip('gymnasium')


def test_the_hand_lays_the_sleeve_on_the_shoulder():
    os.environ['ASSISTIVE_FRICTION'], os.environ['ASSISTIVE_BODY'] = 'true', 'tubes'
    from tools.let_go.shoulder import person_rows
    r = person_rows((446012, ['over 6']))[0]
    assert not r['error']
    assert r['cut'] == 0 and r['lead_n'] < 10
    assert abs(r['inside'] - 6) < 0.5                                     # with the wrong tie the held point swung 17 cm away
    assert r['edge'] > 1 and np.isfinite(r['rest_n'])
