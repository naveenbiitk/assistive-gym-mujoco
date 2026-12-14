"""Card #207: card #189's ``card189_diagnosis.py cross-eval`` with the port's reset option ``ik_start`` set.

Same evaluation loop (it is ``card189_diagnosis.cross_eval``, called unchanged), same CSV columns; the only difference is
that the env is made with ``ik_start`` (``random`` is the port's default, ``chain`` the card's option). Evaluate one of
card #73's final models in the port, 100 seeds, mean action:

    PYTHONPATH=<checkout>/tools:<checkout> python card207_option_eval.py --ik-start chain \\
        --config configs/card73_ppo_scratchitch_jaco_mujoco.yaml --model <run>/model.zip \\
        --sha256-list <final_model_sha256.txt> --first-seed 100100 --out <csv>
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card189_diagnosis as d  # noqa: E402


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--ik-start', choices=('random', 'chain'), required=True)
    p.add_argument('--config', required=True)
    p.add_argument('--model', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--policy', choices=('deterministic', 'sampled'), default='deterministic')
    p.add_argument('--episodes', type=int, default=100)
    p.add_argument('--first-seed', type=int, default=d.FIRST_EVAL_SEED)
    p.add_argument('--sha256-list', default=None)
    args = p.parse_args(argv)
    kwargs = {} if args.ik_start == 'random' else {'ik_start': args.ik_start}

    def make_env(cfg, trainer):
        import gymnasium as gym
        trainer.register_envs(cfg['env_module'])
        return gym.make(cfg['env_id'], **kwargs)

    d.make_env = make_env
    print('ik_start=%s' % args.ik_start)
    d.cross_eval(args)


if __name__ == '__main__':
    sys.exit(main())
