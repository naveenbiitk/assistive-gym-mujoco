"""The choice between script and network by the thickness of the arm (card 447)."""
from tools.compare.sleeve import THIN, by_size


def test_thin_arms_get_the_script_and_thick_ones_the_network():
    assert by_size('a.npz|slow=0.03', THIN - 0.1) == 'way'
    assert by_size('a.npz|slow=0.03', THIN) == by_size('a.npz|slow=0.03', 40) == 'rl=a.npz|slow=0.03'
