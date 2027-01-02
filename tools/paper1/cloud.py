"""A part of the paper's runner on a cloud machine (hub card 531). tools/colab and tools/grok bring back one file of rows; the runner writes a folder: the rows, a note, and what was read back from every scene.

    python -m tools.grok.run --name g1 --commit <sha> --people 611002-611002 --out g1.csv -- -m tools.paper1.cloud run --part "sleeve off, usual" --people {people} --workers {workers} --out {out}
    python -m tools.paper1.cloud unpack g1.csv FOLDER          # here: the runner's own three files, byte for byte, for join.py
    python -m tools.paper1.cloud whole FOLDER --stage final --part "sleeve off, usual" --share 3/150      # is this folder the whole share, and nothing else? Says nothing about the results

``run`` starts tools.paper1.run as it is and adds two columns to its rows: ``_note`` (in the first row) and ``_read``. So all of it is under the checksum of the rows.
In a rehearsal and in the final runs each row is covered (packed, one column): the Grok tool puts the rows on a public branch as soon as a share has ended, and nobody is to see an outcome there by looking before all runs are in.
The rehearsal and the final test need the go-ahead there as well: --env "PAPER1_GO_AHEAD=$(cat ~/research/data/paper1-next/go-ahead.json)". It is put where the runner looks for it, and the runner decides as here, by its commit and its table.
Nobody chooses people there: the plan's block is given as --people, and --share says which of them. The file of a job is public, so no private word belongs into the go-ahead.
"""
import argparse
import base64
import csv
import io
import json
import os
import subprocess
import sys
import zlib

from tools.compare.plan import rows_of
from tools.paper1 import check, run, table

SENT, NOTE, READ, COVERED = 'PAPER1_GO_AHEAD', '_note', '_read', 'covered'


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
    run.match(rows, read, path, strict=False)
    whole_rows = [{**r, NOTE: '' if k else note, READ: x} for k, (r, x) in enumerate(zip(rows, read))]
    if json.loads(note)[-1]['stage'] != 'check':
        whole_rows = [{COVERED: base64.b64encode(zlib.compress(json.dumps(r).encode())).decode()} for r in whole_rows]
    with open(out, 'w', newline='') as f:
        w = csv.DictWriter(f, whole_rows[0])
        w.writeheader()
        w.writerows(whole_rows)


def unpack(path, folder):
    """The reverse of ``pack``. Returns the rows' file."""
    csv.field_size_limit(10 ** 9)
    with open(path, newline='') as f:
        rows = list(csv.DictReader(io.StringIO(f.read(), newline='')))
    run.need(rows, path + ' has no row')
    if COVERED in rows[0]:
        rows = [json.loads(zlib.decompress(base64.b64decode(r[COVERED]))) for r in rows]
    note = rows[0][NOTE]
    last = json.loads(note)[-1]
    name = run.file_of(last['stage'], last['part'], last['starts'], last['share'] or '')
    run.need(not os.path.exists(folder), folder + ' is there already')
    new = folder.rstrip('/') + '.new'                                       # the folder gets its name when all three files are on the disk
    os.makedirs(new, exist_ok=True)
    out = os.path.join(new, name)
    with open(out, 'w', newline='') as f:
        w = csv.DictWriter(f, run.fields())
        w.writeheader()
        w.writerows({k: r[k] for k in run.fields()} for r in rows)
        run.keep(f)
    with open(out + '.txt', 'w') as f:
        f.write(note)
        run.keep(f)
    with open(out[:-4] + '_read.jsonl', 'w') as f:
        f.writelines(r[READ] + '\n' for r in rows)
        run.keep(f)
    os.replace(new, folder)
    return os.path.join(folder, name)


def whole(folder, stage, part, share, commit, people=None):
    """The number of rows of a share that is here completely, or a refusal: the three files and no other, made for this share by one version that counts (run.versions), every planned run once, every run with its own settings record."""
    name = run.file_of(stage, part, share=share)
    want, found = sorted([name, name + '.txt', name[:-4] + '_read.jsonl']), sorted(os.listdir(folder)) if os.path.isdir(folder) else []
    run.need(found == want, '%s holds %s' % (folder, found or 'nothing'))
    path = os.path.join(folder, name)
    with open(path, 'rb') as f:
        run.need(f.read().endswith(b'\n'), path + ' has a line that was cut off')
    with open(path + '.txt') as f:
        notes = json.load(f)
    theirs = run.share_of(run.people_for(stage, people), share)
    block = '%d-%d' % (theirs[0], theirs[-1])
    made = next((x for x in run.versions(stage, part, commit) if notes and x[0] == notes[0].get('commit')), (None, None))
    for n in notes or [{}]:
        said = tuple(n.get(k) for k in ('stage', 'part', 'share', 'commit', 'table', 'people'))
        run.need(said == (stage, part, share, *made, block), '%s was made for %s' % (path, said))
    rows = rows_of(path)
    jobs = run.planned(part, run.methods_for(part), theirs)
    have = [run.key_of(r) for r in rows]
    run.need(sorted(have) == sorted(jobs) and {(r['commit'], r['machine']) for r in rows} == {(made[0], notes[0]['machine'])}, '%s: %d runs, %d planned, or some of another commit or machine' % (path, len(have), len(jobs)))
    run.records(path, rows, stage != 'check')
    return len(rows)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = a.add_subparsers(dest='do', required=True)
    r, u, h = sub.add_parser('run'), sub.add_parser('unpack'), sub.add_parser('whole')
    r.add_argument('--stage', choices=('check', *table.BLOCKS), default='check')
    for x in ('part', 'people', 'out'):
        r.add_argument('--' + x, required=True)
    for x in ('share', 'methods'):
        r.add_argument('--' + x, default='')
    r.add_argument('--workers', type=int, default=1)
    u.add_argument('file')
    u.add_argument('folder')
    h.add_argument('folder')
    h.add_argument('--stage', choices=('check', *table.BLOCKS), required=True)
    h.add_argument('--part', required=True)
    h.add_argument('--share', required=True)
    h.add_argument('--people', help='only for a check')
    a = a.parse_args()
    try:
        if a.do == 'unpack':
            print(unpack(a.file, a.folder))
            return 0
        if a.do == 'whole':
            print('whole: %d runs' % whole(a.folder, a.stage, a.part, a.share, check.git('rev-parse', 'HEAD'), a.people))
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
