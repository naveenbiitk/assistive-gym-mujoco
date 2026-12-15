"""tools/distill_dagger.py: padding and masking of the multi-pair student, and what a rollout may touch."""
import numpy as np
import pytest

torch = pytest.importorskip('torch')

from tools import distill_dagger as dd  # noqa: E402

torch.set_num_threads(1)  # tiny networks: more threads only fight the rollout workers


def _student(width=32, depth=1):
    dims = {'A': (5, 2), 'B': (8, 3)}
    norm = {'A': (np.zeros(5, np.float32), np.ones(5, np.float32)),
            'B': (np.ones(8, np.float32), 2 * np.ones(8, np.float32))}
    return dd.Student(['A', 'B'], dims, norm, width, depth)


def test_encode_pads_normalises_and_marks_the_pair():
    s = _student()
    x = s.encode('A', np.full(5, 3.0))
    assert x.shape == (1, 8 + 2)
    assert np.allclose(x[0, :5], 3.0) and np.allclose(x[0, 5:8], 0.0)
    assert x[0, 8] == 1.0 and x[0, 9] == 0.0
    x = s.encode('B', np.full(8, 5.0))
    assert np.allclose(x[0, :8], 2.0) and x[0, 9] == 1.0
    assert np.all(np.abs(s.encode('B', np.full(8, 1e6))[0, :8]) <= 8.0)  # clipped


def test_act_has_the_pairs_own_dimension_and_bounds():
    s = _student()
    a = s.act('A', np.zeros(5))
    b = s.act('B', np.zeros(8))
    assert a.shape == (2,) and b.shape == (3,)
    assert np.all(np.abs(a) <= 1.0) and np.all(np.abs(b) <= 1.0)


def test_checkpoint_round_trip_gives_the_same_action():
    s = _student()
    t = dd.Student.from_checkpoint(s.checkpoint())
    obs = np.linspace(-1, 1, 8)
    assert np.array_equal(s.act('B', obs), t.act('B', obs))


def test_fit_learns_each_pair_and_ignores_padded_action_dimensions():
    torch.manual_seed(0)
    rng = np.random.default_rng(0)
    s = _student(width=64, depth=1)
    oa = rng.normal(size=(600, 5)).astype(np.float32)
    ob = rng.normal(size=(300, 8)).astype(np.float32)
    data = {'A': (oa, np.tanh(oa[:, :2])), 'B': (ob, -np.tanh(ob[:, :3]))}
    loss = dd.fit(s, data, epochs=150, batch=128, lr=3e-3, device='cpu', log=lambda m: None)
    assert loss < 2e-3
    assert np.allclose(s.act('A', oa[0]), np.tanh(oa[0, :2]), atol=0.15)
    assert np.allclose(s.act('B', ob[0]), -np.tanh(ob[0, :3]), atol=0.15)


def test_summarise_counts_an_errored_episode_as_a_failure():
    row = dict(pair='A', seed=1, task_success=1, task_progress=1.0, peak_newtons=3.0, mean_newtons=1.0,
               reset_retries=0, error='')
    row['return'] = 5.0
    bad = dict(row, seed=2, task_success=0, peak_newtons=float('nan'), error='SimulationUnstable: x')
    bad['return'] = float('nan')
    out = dd.summarise([row, bad])['A']
    assert out['episodes'] == 2 and out['errors'] == 1 and out['success_rate'] == 0.5
    assert out['mean_peak_n'] == 3.0


@pytest.mark.slow
def test_evaluation_rollout_builds_no_teacher(monkeypatch):
    import tools.rl_teachers as teachers

    labelled = dd.rollout({'pair': 'FeedingJaco', 'seed': 60001, 'policy': None})
    assert labelled['error'] == '' and labelled['obs'].shape[0] == labelled['act'].shape[0] > 0
    assert labelled['obs'].shape[1] == dd.pair_dims('FeedingJaco')[0]

    def forbidden(_):
        raise AssertionError('the teacher was built in an evaluation rollout')
    monkeypatch.setattr(teachers, 'make_teacher', forbidden)
    s = dd.Student(['FeedingJaco'], {'FeedingJaco': dd.pair_dims('FeedingJaco')},
                   {'FeedingJaco': (np.zeros(58, np.float32), np.ones(58, np.float32))}, 16, 1)
    monkeypatch.setitem(dd._W, 'policy', s)
    monkeypatch.setitem(dd._W, 'policy_path', 'in-memory')
    out = dd.rollout({'pair': 'FeedingJaco', 'seed': 120000, 'policy': 'in-memory', 'beta': 0.0, 'label': False})
    assert out['error'] == '' and 'obs' not in out
