"""Writes the go-ahead for one stage, if it is one. Nobody copies a text by hand: Codex's answer comes whole from the file that Codex itself wrote. (hub card 531)

    python -m tools.paper1.go_ahead rehearsal --codex ANSWER.md --clearance CLEARANCE.md --naveen "Start the rehearsal"
    python -m tools.paper1.go_ahead final --codex ANSWER.md --clearance CLEARANCE.md --rehearsal RESULT.md --naveen "Start the final runs"

ANSWER.md is the output of a call to Codex whose whole answer is the approval (``run.approval``); its report is another file. CLEARANCE.md says that nobody has used the people of the final runs, RESULT.md is what the analysis wrote about
the rehearsal. The approval names the SHA-256 of both, so it belongs to what Codex has read. ``--naveen`` is the message that Naveen sent for this stage, whole. ``run.allowed`` judges all of it before anything is written; what stands there
for another stage stays.
"""
import argparse
import json
import os
import sys

from tools.paper1 import check, run, table


def evidence(stage, files, commit):
    """{what: its SHA-256}, if the files are what they should be."""
    out, people, runs = {}, '%d-%d' % table.BLOCKS['final'], sum(len(run.planned(p, run.methods_for(p), run.people_for('rehearsal', None))) for p in table.PARTS)
    for k in table.EVIDENCE[stage]:
        run.need(files.get(k), 'the %s needs the file: %s' % (stage, k))
        with open(files[k]) as f:
            text = f.read()
        for x in {'Clearance': (people,), 'Rehearsal': ('the rehearsal', '%d runs' % runs, 'commit `%s`' % commit)}[k]:
            run.need(x in text, '%s is not the %s: it does not say %r' % (files[k], k, x))
        out[k] = check.sha(files[k])
    return out


def write(stage, answer, naveen, commit, table_sum, path, files):
    """The go-ahead file with this stage in it. Refused if it would not open this stage."""
    go = {}
    if os.path.exists(path):
        with open(path) as f:
            go = json.load(f)
    with open(answer) as f:
        go[stage] = dict(codex=f.read(), naveen=naveen, commit=commit, table=table_sum, evidence=evidence(stage, files, commit))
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
    a.add_argument('--clearance', required=True)
    a.add_argument('--rehearsal', help='only for the final runs')
    a = a.parse_args(argv)
    path = os.path.expanduser(table.GO_AHEAD)
    try:
        write(a.stage, a.codex, a.naveen, check.git('rev-parse', 'HEAD'), check.sha(table.__file__), path, dict(Clearance=a.clearance, Rehearsal=a.rehearsal))
    except run.Refused as x:
        print('REFUSED: %s' % x)
        return 2
    print('go-ahead for the %s is in %s' % (a.stage, path))
    return 0


if __name__ == '__main__':
    sys.exit(main())
