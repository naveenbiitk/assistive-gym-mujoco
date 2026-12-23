"""friction.py <settings> <module> <its arguments>: runs a task with other friction settings in every model with cloth, in the worker processes too.
Settings, comma between: noslip=10 (extra friction steps; also changes the motors, which are joint friction here), cone=1 (elliptic), impratio=10 (friction so much
harder than the normal force; contacts only)."""
import importlib
import os
import sys

import mujoco

sys.path.insert(0, os.getcwd())
if __name__ == '__main__':
    os.environ['FRICTION'] = sys.argv[1]
NAMES = dict(noslip='noslip_iterations', cone='cone', impratio='impratio', iterations='iterations', tolerance='tolerance')
build = mujoco.MjSpec.compile


def compile(self, *a, **k):
    m = build(self, *a, **k)
    if m.nflex:
        for s in filter(None, os.environ['FRICTION'].split(',')):
            name, v = s.split('=')
            setattr(m.opt, NAMES[name], float(v) if name in ('impratio', 'tolerance') else int(v))
    return m


mujoco.MjSpec.compile = compile
if __name__ == '__main__':
    name, sys.argv = sys.argv[2], sys.argv[2:]
    importlib.import_module(name).main()
