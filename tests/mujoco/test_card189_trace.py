from tools.card189_trace import gate


def c(mid, surface, force, eligible=True):
    return {"midpoint_m": [mid, 0, 0], "human_side_m": [surface, 0, 0],
            "normal_force_N": force, "eligible": eligible}


def test_same_contact_can_flip_target_and_scratch_gates():
    rows = [c(.026, .024, 6)]
    assert not gate(rows, [0, 0, 0], [0, 0, 0], "midpoint_m")["reward_gate"]
    assert gate(rows, [0, 0, 0], [0, 0, 0], "human_side_m")["reward_gate"]


def test_contacts_sum_force_and_choose_last_eligible_point():
    rows = [c(.004, .004, 4), c(.020, .020, 6), c(.022, .022, 100, False)]
    result = gate(rows, [0, 0, 0], [0, 0, 0], "human_side_m")
    assert result["accepted_indices"] == [0, 1]
    assert result["position_m"] == [.020, 0, 0]
    assert result["force_N"] == 10
    assert not result["reward_gate"]


def test_strict_boundaries_and_contact_order():
    origin = [0, 0, 0]
    rows = [c(.025, .025, 1), c(.016, .016, 2), c(.010, .010, 2)]
    assert gate(rows, origin, origin, "midpoint_m")["accepted_indices"] == [1, 2]
    assert not gate(rows, origin, origin, "midpoint_m")["reward_gate"]
    assert gate(list(reversed(rows)), origin, origin, "midpoint_m")["reward_gate"]
