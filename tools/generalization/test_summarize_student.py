"""The verdict rule of PLAN.md at its boundary (Codex review of card #241, finding 1)."""
from summarize_student import holds, on_the_line


def cell(successes, over, n=50):
    return dict(n=n, successes=successes, over_limit=over)


def test_over_limit_rise_of_exactly_ten_points_holds():
    assert holds(cell(39, 9), cell(42, 14))          # DressingPR2 student, nominal: 9/50 to 14/50
    assert not holds(cell(39, 9), cell(42, 15))


def test_success_drop_of_exactly_ten_points_holds():
    assert holds(cell(35, 0), cell(30, 0))
    assert not holds(cell(35, 0), cell(29, 0))


def test_both_parts_are_needed():
    assert not holds(cell(40, 3), cell(45, 11))      # success kept, contact up 16 points
    assert holds(cell(40, 3), cell(45, 8))


def test_unequal_cell_sizes_use_rates():
    assert holds(cell(20, 2, n=50), cell(36, 8, n=100))      # 40 % to 36 %, 4 % to 8 %
    assert not holds(cell(20, 2, n=50), cell(29, 8, n=100))  # 40 % to 29 %


def test_borderline_is_a_hold_exactly_on_the_line():
    assert on_the_line(cell(39, 9), cell(42, 14))        # contact rise of exactly 10 points
    assert on_the_line(cell(44, 4), cell(39, 3))         # success drop of exactly 10 points
    assert not on_the_line(cell(39, 9), cell(42, 13))    # holds with room to spare
    assert not on_the_line(cell(38, 4), cell(26, 9))     # contact on the line, but it degrades on success
