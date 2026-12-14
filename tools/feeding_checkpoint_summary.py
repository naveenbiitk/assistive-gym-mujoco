"""Summarize paired episode CSVs from feeding_checkpoint_search."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy.stats import binomtest


def read(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    ids = [(r['seed'], r['start_sha256']) for r in rows]
    if not rows or len(ids) != len(set(ids)) or len(set(r['seed'] for r in rows)) != len(rows):
        raise ValueError(f'{path}: missing or repeated scene identities')
    return ids, {k: np.array([float(r[k]) for r in rows])
                 for k in ('success', 'food', 'return', 'peak_newtons', 'mean_newtons',
                           'over_5n_steps', 'reset_retries')}


def summary(path, base_path):
    ids, vals = read(path)
    ref_ids, ref = read(base_path)
    if ids != ref_ids:
        raise ValueError(f'{path} and {base_path}: evaluation scenes do not match')
    if not all(np.isfinite(v).all() for v in vals.values()):
        raise ValueError(f'{path}: nonfinite evaluation results')
    delta = vals['success'] - ref['success']
    two = {k: float(np.mean(vals[k])) for k in
           ('food', 'return', 'peak_newtons', 'mean_newtons', 'over_5n_steps')}
    idx = np.random.default_rng(314159).integers(0, len(ids), size=(10000, len(ids)))
    wins = int(np.count_nonzero(delta == 1))
    losses = int(np.count_nonzero(delta == -1))
    relative_force = vals['peak_newtons'] - ref['peak_newtons']
    return {
        'n': len(ids), 'successes': int(vals['success'].sum()), 'mean': two,
        'p95_peak_n': float(np.quantile(vals['peak_newtons'], .95)),
        'max_peak_n': float(np.max(vals['peak_newtons'])),
        'reset_retries': int(np.sum(vals['reset_retries'])),
        'success_delta_pp': 100 * float(np.mean(delta)),
        'success_delta_ci95_pp': list(np.quantile(100 * delta[idx].mean(1), [.025, .975])),
        'mean_peak_delta_ci95_n': list(np.quantile(relative_force[idx].mean(1), [.025, .975])),
        'paired_wins': wins, 'paired_losses': losses,
        'mcnemar_exact_unadjusted_p': binomtest(wins, wins + losses, .5).pvalue if wins + losses else 1.,
    }


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('baseline', type=Path)
    p.add_argument('arms', nargs='+', type=Path)
    a = p.parse_args()
    print(json.dumps({x.stem: summary(x, a.baseline) for x in a.arms}, indent=2, allow_nan=False))
