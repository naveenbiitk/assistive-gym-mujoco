"""Do all machines compile the same scenes? (hub card 531)

    python -m tools.paper1.machines --out here.npz            # every number of the ten parts' compiled models, one used person each, as the first physics step would find them
    python -m tools.paper1.machines --compare a.npz b.npz     # the largest difference of every array that differs
"""
import argparse
import os
import platform
import subprocess
import sys
import tempfile

import numpy as np

from tools.paper1 import check, run, table

PERSON = {'sleeve on': 604001, 'sleeve off': 612001}                       # bed and bib: 446031
NOT_PHYSICS = ('mesh_pathadr',)                                          # where a mesh's file name begins in the list of names: another home folder, another number (the Nano's user has one letter fewer)
CLOSE = 1e-9                                                              # of an array's largest number: below this two machines only round differently


def dump(part, out):
    from assistive_mujoco.core.sim import Simulator
    task, _ = table.split(part)
    run.guard(part, True, True)
    init, found = Simulator.__init__, {}

    def then_stop(self, model, *a, **k):
        init(self, model, *a, **k)
        if model.nflex:
            found.update(check.arrays(model))
            raise check.Enough()
    Simulator.__init__ = then_stop
    p, place, m = PERSON.get(task, 446031), table.PLACES.get(task, ('',))[0], table.METHODS[table.split(part)]['S'][0]
    from tools.compare import run as command
    try:
        command.one(run.planned(part, [m], [p])[m, place, str(p)])
    except check.Enough:
        pass
    np.savez_compressed(out, **{k: np.asarray(v) for k, v in found.items()})


def compare(a, b):
    A, B, wrong = np.load(a), np.load(b), 0
    print('%s against %s' % (A['about'], B['about']))
    for part in table.PARTS:
        keys = [k for k in {**dict.fromkeys(A.files), **dict.fromkeys(B.files)} if k.startswith(part + ': ')]
        shape = [k for k in keys if k not in A.files or k not in B.files or A[k].shape != B[k].shape]
        far = {}
        for k in keys:
            if k.endswith(NOT_PHYSICS) or k in shape or A[k].dtype.kind not in 'fiub' or not A[k].size:
                continue
            x, y = A[k].astype(float), B[k].astype(float)
            d = float(np.abs(x - y).max())
            if d:
                far[k.partition(': ')[2]] = d / max(float(np.abs(x).max()), 1e-300)
        large = {k: v for k, v in far.items() if v > CLOSE}
        wrong += bool(large or shape or not keys)
        print('%-18s %d arrays, %d not equal to the last bit, largest difference %.1e of the array\'s largest number%s%s' % (part, len(keys), len(far), max(far.values(), default=0.0), '; LARGER THAN ROUNDING: %s' % {k: '%.1e' % v for k, v in large.items()} if large else '', '; other shape: %s' % shape if shape else ''))
    return int(bool(wrong))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--out')
    a.add_argument('--part', help=argparse.SUPPRESS)
    a.add_argument('--compare', nargs=2)
    a = a.parse_args()
    if a.compare:
        return compare(*a.compare)
    if a.part:
        return dump(a.part, a.out)
    import mujoco
    whole = {'about': '%s, %s, mujoco %s, numpy %s, commit %s' % (platform.node(), platform.machine(), mujoco.__version__, np.__version__, check.git('rev-parse', '--short', 'HEAD'))}
    with tempfile.TemporaryDirectory() as tmp:
        for i, part in enumerate(table.PARTS):
            f = os.path.join(tmp, '%d.npz' % i)
            subprocess.run([sys.executable, '-W', 'ignore', '-m', 'tools.paper1.machines', '--part', part, '--out', f], env=run.clean(part), cwd=run.ROOT, check=True)
            with np.load(f) as z:
                whole.update({'%s: %s' % (part, k): z[k] for k in z.files})
            print(part, 'read', flush=True)
    np.savez_compressed(a.out, **whole)


if __name__ == '__main__':
    sys.exit(main())
