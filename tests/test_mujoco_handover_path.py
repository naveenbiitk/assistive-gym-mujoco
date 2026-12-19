"""The endpoint optimizer and the drawn path are distinct geometry checks."""
import json

import pytest

pytest.importorskip('mujoco')
from tools.optimize_handover import main, motion_samples


def test_motion_samples_match_animation_endpoints():
    samples = list(motion_samples())
    assert len(samples) == 91
    assert samples[0] == ('start pose', 0., 0., 0.)
    assert samples[30][1:] == (1., 0., 0.)
    assert samples[60][1:] == (1., 1., 0.)
    assert samples[-1][1:] == (1., 1., 1.)


def test_cup_path_can_overlap_despite_feasible_endpoint(tmp_path):
    args = ['--object', 'cup', '--generations', '10']
    plain, audited = tmp_path / 'plain', tmp_path / 'audit'
    assert main([*args, '--out', str(plain)]) == 0
    assert main([*args, '--out', str(audited), '--audit-path']) == 0
    file = 'capsule_male_cup.json'
    default = json.loads((plain / file).read_text())
    result = json.loads((audited / file).read_text())
    assert result['feasible']
    audit = result.pop('path_audit')
    assert result == default
    assert audit['samples'] == 91 and audit['endpoint_feasible']
    assert audit['samples_over_tolerance'] > 0
    assert audit['first_violation']['stage'] == 'gripper reaches out'
    assert 60 < audit['first_violation']['sample'] < 90
    assert audit['max_penetration_m']['person'] > audit['overlap_tolerance_m']
    assert not audit['passes_geometry_screen']
