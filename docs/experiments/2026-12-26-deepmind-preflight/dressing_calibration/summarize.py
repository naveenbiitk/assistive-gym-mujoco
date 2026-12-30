"""Summarize derived force metrics and evaluate fixed preflight gate."""
import argparse
import csv
import json
from pathlib import Path
import statistics


def summarize(rows):
    by_variant={}
    for row in rows:
        by_variant.setdefault(row['variant'],[]).append(row)
    out={}
    for variant,attempts in by_variant.items():
        if len(attempts)!=13 or len({r['trace'] for r in attempts})!=13:
            raise ValueError(f'{variant}: expected 13 distinct trials, got {len(attempts)}')
        good=[r for r in attempts if not r['error'] and int(r['warnings'])==0]
        def med(key):
            return statistics.median(float(r[key]) for r in good) if good else None
        def maximum(key):
            return max((float(r[key]) for r in good),default=None)
        above=sum(float(r['pull_peak_n'])>=7 for r in good)
        out[variant]={
            'valid':len(good),'attempts':len(attempts),'n_peak_ge_7':above,
            'gate_pass':len(good)==13 and above>=7,
            'median_real_pull_peak_n':med('real_pull_peak_n'),
            'median_pull_peak_n':med('pull_peak_n'),
            'max_pull_peak_n':maximum('pull_peak_n'),
            'median_pull_rmse_n':med('pull_rmse_n'),
            'median_real_vertical_peak_n':med('real_vertical_peak_n'),
            'median_vertical_peak_n':med('vertical_peak_n'),
            'median_vertical_rmse_n':med('vertical_rmse_n'),
            'median_skin_peak_n':med('skin_peak_n'),
            'max_skin_peak_n':maximum('skin_peak_n'),
            'total_runtime_s':sum(float(r['runtime_s']) for r in attempts),
        }
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('csv',type=Path)
    args=p.parse_args()
    with args.csv.open() as f: print(json.dumps(summarize(list(csv.DictReader(f))),indent=2,allow_nan=False))
