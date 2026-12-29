"""Writes the go-ahead for one stage, if it is one. Nobody copies a text by hand: Codex's answer comes whole from the file that Codex itself wrote. (hub card 531)

    python -m tools.paper1.go_ahead rehearsal --codex ANSWER.md --naveen "Start the rehearsal"

ANSWER.md is the output of a call to Codex whose whole answer is the approval (``run.approval``); its report is another file. ``--naveen`` is the message that Naveen sent for this stage, whole. ``run.allowed`` judges both before
anything is written; what stands there for another stage stays.
"""
import argparse
import json
import os
import sys

from tools.paper1 import check, run, table


def write(stage, answer, naveen, commit, table_sum, path):
    """The go-ahead file with this stage in it. Refused if it would not open this stage."""
    go = {}
    if os.path.exists(path):
        with open(path) as f:
            go = json.load(f)
    with open(answer) as f:
        go[stage] = dict(codex=f.read(), naveen=naveen, commit=commit, table=table_sum)
    run.allowed(go, stage, commit, table_sum)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.new', 'w') as f:
        json.dump(go, f, indent=1)
    os.replace(path + '.new', path)


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('stage', choices=tuple(run.START))
    a.add_argument('--codex', required=True)
    a.add_argument('--naveen', required=True)
    a = a.parse_args(argv)
    path = os.path.expanduser(table.GO_AHEAD)
    try:
        write(a.stage, a.codex, a.naveen, check.git('rev-parse', 'HEAD'), check.sha(table.__file__), path)
    except run.Refused as x:
        print('REFUSED: %s' % x)
        return 2
    print('go-ahead for the %s is in %s' % (a.stage, path))
    return 0


if __name__ == '__main__':
    sys.exit(main())
