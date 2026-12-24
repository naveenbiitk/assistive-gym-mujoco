"""Card 411: the rule for thick arms leaves the turn at the elbow alone. Without a whole run."""
import pytest

from tools.compare import sleeve
from tools.thick_arms import test as one_test
from tools.tuned_script import run as script


def numbers(way):
    return dict((k, float(v)) for k, v in (m.split('=') for m in way.split('|')[1:]))


@pytest.mark.parametrize('radius', (0.043, 0.0499, 0.056, 0.069))
def test_the_turn_is_the_same_for_every_arm(monkeypatch, radius):
    monkeypatch.setattr(script, 'arm_radius', lambda u: radius)
    now, then = (numbers(sleeve.OURS + script.for_thickness(None, 1.0, keep)) for keep in (True, False))
    assert numbers(sleeve.OURS)['keep'] == 1 and now['shift'] == 0.15
    if radius < script.THICK:                                           # nothing at all changes
        assert now == then == numbers(sleeve.OURS)
    else:                                                               # card 358's rule put its own number in the place of the script's
        assert then['shift'] == pytest.approx(1.5 * (radius - script.USUAL), abs=1e-4) and then['shift'] < 0.05
        assert now['out'] == then['out'] > 0 and now['ahead'] == then['ahead'] > 0


def test_locked_people_are_refused(monkeypatch):
    monkeypatch.setattr('sys.argv', ['test', 'sleeve', '500299-500300', 'never.csv'])
    with pytest.raises(AssertionError, match='locked'):
        one_test.main()
