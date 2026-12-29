"""A part of the paper's runner on a cloud machine (hub card 531). tools/colab and tools/grok bring back one file of rows; the runner writes a folder: the rows, a note, and what was read back from every scene.

    python -m tools.grok.run --name g1 --commit <sha> --people 611002-611002 --out g1.csv -- -m tools.paper1.cloud run --part "sleeve on, usual" --people {people} --workers {workers} --out {out}
    python -m tools.paper1.cloud unpack g1.csv FOLDER          # here: the runner's own three files, byte for byte, for join.py

``run`` starts tools.paper1.run as it is and adds two columns to its rows: ``_note`` (in the first row) and ``_read``. So all of it is under the checksum of the rows.
The rehearsal and the final test need the go-ahead there as well: --env "PAPER1_GO_AHEAD=$(cat ~/research/data/paper1/go-ahead.json)". It is put where the runner looks for it, and the runner decides as here, by its commit and its table.
Nobody chooses people there: the plan's block is given as --people, and --share says which of them. The file of a job is public, so no private word belongs into the go-ahead.
"""
import argparse
import csv
import io
import json
import os
import subprocess
import sys

from tools.compare.plan import rows_of
from tools.paper1 import run, table

SENT, NOTE, READ = 'PAPER1_GO_AHEAD', '_note', '_read'


def command(stage, part, people, workers, folder, share='', methods=''):
    """The runner's own command. In the rehearsal and the final test the people are the plan's; what the cloud tool was told has to be the same."""
    args = [sys.executable, '-W', 'ignore', '-m', 'tools.paper1.run', '--stage', stage, '--part', part, '--workers', str(workers), '--out', folder] + ['--share', share] * bool(share) + ['--methods', methods] * bool(methods)
    if stage == 'check':
        return [*args, '--people', people]
    run.need(people == '%d-%d' % table.BLOCKS[stage], 'the people of the %s are %d-%d, not %s' % (stage, *table.BLOCKS[stage], people))
    return args


def put_go_ahead(environ=None):
    """The go-ahead that was sent along goes where the runner looks for it, on a machine that has none."""
    environ, path = os.environ if environ is None else environ, os.path.expanduser(table.GO_AHEAD)
    if environ.get(SENT):
        run.need(not os.path.exists(path), path + ' is there already')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w') as f:
            f.write(environ[SENT])


def pack(path, out):
    """The three files of the runner as one."""
    with open(path + '.txt') as f:
        note = f.read()
    with open(path[:-4] + '_read.jsonl') as f:
        read = f.read().splitlines()
    rows = rows_of(path)
    run.need(len(rows) == len(read), '%d rows, but %d were read back' % (len(rows), len(read)))
    with open(out, 'w', newline='') as f:
        w = csv.DictWriter(f, (*run.fields(), NOTE, READ))
        w.writeheader()
        for k, (r, x) in enumerate(zip(rows, read)):
            w.writerow({**r, NOTE: '' if k else note, READ: x})


def unpack(path, folder):
    """The reverse of ``pack``. Returns the rows' file."""
    csv.field_size_limit(10 ** 9)
    with open(path, newline='') as f:
        rows = list(csv.DictReader(io.StringIO(f.read(), newline='')))
    run.need(rows, path + ' has no row')
    note = rows[0][NOTE]
    last = json.loads(note)[-1]
    out = os.path.join(folder, run.file_of(last['stage'], last['part'], last['starts'], last['share'] or ''))
    run.need(not os.path.exists(out), out + ' is there already')
    os.makedirs(folder, exist_ok=True)
    with open(out, 'w', newline='') as f:
        w = csv.DictWriter(f, run.fields())
        w.writeheader()
        w.writerows({k: r[k] for k in run.fields()} for r in rows)
    with open(out + '.txt', 'w') as f:
        f.write(note)
    with open(out[:-4] + '_read.jsonl', 'w') as f:
        f.writelines(r[READ] + '\n' for r in rows)
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = a.add_subparsers(dest='do', required=True)
    r, u = sub.add_parser('run'), sub.add_parser('unpack')
    r.add_argument('--stage', choices=('check', *table.BLOCKS), default='check')
    for x in ('part', 'people', 'out'):
        r.add_argument('--' + x, required=True)
    for x in ('share', 'methods'):
        r.add_argument('--' + x, default='')
    r.add_argument('--workers', type=int, default=1)
    u.add_argument('file')
    u.add_argument('folder')
    a = a.parse_args()
    try:
        if a.do == 'unpack':
            print(unpack(a.file, a.folder))
            return 0
        folder = os.path.abspath(a.out) + '.d'
        order = command(a.stage, a.part, a.people, a.workers, folder, a.share, a.methods)
        put_go_ahead()
        code = subprocess.run(order, cwd=run.ROOT).returncode
        path = os.path.join(folder, run.file_of(a.stage, a.part, share=a.share))
        if os.path.exists(path + '.txt') and rows_of(path):                   # also after a stop: the rows until then come back
            pack(path, a.out)
        return code
    except run.Refused as x:
        print('REFUSED: %s' % x)
        return 2


if __name__ == '__main__':
    sys.exit(main())
