"""The fixed plan of the final test (cards 389 and 414): what runs, on whom and with which files stands in one committed file, not on the command line.

    python -m tools.compare.run --plan tools/compare/final_plan.json --part "sleeve on, usual" --people 446000-446029 --out practice.csv      # the same commands on used people
    python -m tools.compare.run --plan tools/compare/final_plan.json --part "sleeve on, usual" --final --out final/sleeve_on_usual.csv          # the test, once

With a plan nothing about the runs can be said on the command line but the people of a practice. A file with rows is gone on with only if its note (OUT.csv.txt) says that the same plan, code and machine
made them; it is looked at before anything is written. At the end every planned run must be there exactly once.
"""
import csv
import hashlib
import json
import os
import re

SAME = ('commit', 'machine', 'mujoco', 'friction', 'body', 'task', 'sizes', 'step', 'scene', 'more', 'start', 'methods', 'people', 'plan', 'files')


class NotThePlan(Exception):
    pass


def sha(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def files_of(methods):
    """The trained networks that the methods' names point to."""
    return sorted({p for m in methods for p in re.findall(r'[\w./~-]+\.(?:npz|zip|pt|pth|safetensors)', m)})


def read(path, part, final=False):
    """One part of the plan: its settings with 'methods' as a list, 'people', 'plan' (the file's SHA-256) and 'files' (network: SHA-256, as they are on this machine)."""
    with open(path) as f:
        plan = json.load(f)
    if part not in plan['parts']:
        raise NotThePlan('no part %r, only %s' % (part, ', '.join(plan['parts'])))
    p = dict(dict(sizes='usual', step='', scene='', more='', start=''), **plan['parts'][part])
    if len(set(p['methods'])) != len(p['methods']):
        raise NotThePlan('a method stands twice in ' + part)
    if final and not plan.get('frozen'):
        raise NotThePlan('the plan is a draft: "frozen" is not true')
    here = {}
    for x in files_of(p['methods']):
        if not os.path.exists(x):
            raise NotThePlan('missing: ' + x)
        here[x] = sha(x)
        if plan['files'].get(x) != here[x]:
            raise NotThePlan('%s is not the file of the plan: %s, not %s' % (x, here[x][:12], str(plan['files'].get(x))[:12]))
    return dict(p, people=plan['people'], plan=sha(path), files=here)


def rows_of(path):
    """The rows of a file as (row, ...); a last line that was cut off is left out. Reads only."""
    with open(path, newline='') as f:
        text = f.read()
    return list(csv.DictReader(text[:text.rfind('\n') + 1].splitlines()))


def may_go_on(out, made, expected, key):
    """What is already there, as a set of keys. ``made``: what makes the rows now; ``expected``: the keys of all planned runs. Raises before anything is changed if the file is of something else."""
    note = out + '.txt'
    if not os.path.exists(out):
        if os.path.exists(note):
            raise NotThePlan('%s is there without its rows' % note)
        return set()
    if not os.path.exists(note):
        raise NotThePlan('%s has no note that says what made it' % out)
    with open(note) as f:
        before = json.load(f)
    for b in before:
        other = [k for k in SAME if b.get(k) != made.get(k)]
        if other or not before:
            raise NotThePlan('the rows so far were made with another ' + ', '.join(other))
    have = [key(r) for r in rows_of(out)]
    check(have, expected, whole=False)
    return set(have)


def check(have, expected, whole=True):
    """Every key once, none that is not planned and, with ``whole``, none missing."""
    twice, foreign, missing = sorted({k for k in have if have.count(k) > 1}) if len(set(have)) != len(have) else [], sorted(set(have) - set(expected)), sorted(set(expected) - set(have)) if whole else []
    wrong = ['%d %s, first %s' % (len(x), name, x[0]) for name, x in (('runs twice', twice), ('runs that are not planned', foreign), ('runs missing', missing)) if x]
    if wrong:
        raise NotThePlan('; '.join(wrong))
