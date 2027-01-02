"""Puts the shares of a rehearsal or of the final test, made on several machines, into one file a part. Nothing is simulated. (hub card 531)

    python -m tools.paper1.join --stage final --out JOINED FOLDER1 FOLDER2 ...
    python -m tools.paper1.join --stage check --part "bib, usual" --people 446030-446031 --out JOINED FOLDER1 FOLDER2

It stops (exit code 3) and writes nothing for a part with a row missing or twice, a row without its own settings record or with a setting that is not the plan's, a person on two machines, a start that is not the same for every method, or files of
another commit, table, MuJoCo, numpy, methods, networks or switches. Only in the final runs whole shares of two commits can stand beside each other, those of run.versions.
"""
import argparse
import csv
import json
import os

from tools.compare import plan
from tools.paper1 import check, run, table

ALIKE = tuple(k for k in run.SAME if k not in ('machine', 'people', 'share'))


def joined(parts, jobs, versions=()):
    """All rows in the plan's order. ``parts``: [(name, notes, rows)], a note for every time the command was started. ``versions``: the pairs of commit and table.py that count (run.versions), each share by one of them; without: all
    files have the same one. Refused if anything is not as it must be."""
    run.need(parts, 'no file')
    first, rows, by, on, made = None, [], {}, {}, {}
    for name, notes, some in parts:
        run.need(notes, '%s has no note' % name)
        for n in notes:
            first = first or n
            other = [k for k in ALIKE if k not in n or n[k] != first.get(k) and not (versions and k in ('commit', 'table'))]
            run.need(not other, '%s was made with another %s' % (name, ', '.join(other)))
            run.need(not versions or (n['commit'], n['table']) in versions, '%s was made with another commit or table.py' % name)
        run.need(len({(n['machine'], n['people'], n.get('share'), n['commit'], n['table']) for n in notes}) == 1, '%s was made by more than one machine or commit, or for more than one share' % name)
        lo, hi = map(int, notes[0]['people'].split('-'))
        for p in range(lo, hi + 1):
            made.setdefault(p, set()).add(notes[0]['commit'])
        for r in some:
            k = run.key_of(r)
            run.need(r['commit'] == notes[0]['commit'] and r['machine'] == notes[0]['machine'], '%s: the row %s has another commit or machine than its note' % (name, k))
            run.need(k in jobs and lo <= int(r['person']) <= hi, '%s: the row %s is not planned there' % (name, k))
            run.need(k not in by, 'twice: %s, in %s and in %s' % (k, on.get(k), name))
            by[k], on[k] = r, name
    missing = [k for k in jobs if k not in by]
    run.need(not missing, '%d rows missing, first %s' % (len(missing), missing[:1]))
    where = {}
    for k, r in by.items():
        where.setdefault(k[2], set()).add(r['machine'])
    two = [p for p, m in where.items() if len(m) > 1]
    run.need(not two, 'people on two machines: ' + ' '.join(two[:5]))
    run.need(all(len(c) == 1 for c in made.values()), 'people in shares of two commits')
    rows = [by[k] for k in jobs]
    run.need(not run.other_starts(rows), 'starts that differ between methods: %s' % (list(run.other_starts(rows))[:3],))
    return rows


def files(folder, name):
    """The files of this part in a folder, whole or a share."""
    return [os.path.join(folder, f) for f in sorted(os.listdir(folder)) if f == name or f.startswith(name[:-4] + '_share') and f.endswith('.csv')]


def read(folder, name):
    out = []
    for path in files(folder, name):
        with open(path) as g:
            text = g.read()
        run.need(text.endswith('\n'), path + ' has a line that was cut off')
        notes = path + '.txt'
        out.append((path, json.load(open(notes)) if os.path.exists(notes) else [], plan.rows_of(path)))
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('folders', nargs='+')
    a.add_argument('--stage', choices=('check', *table.BLOCKS), required=True)
    a.add_argument('--part', action='append')
    a.add_argument('--people', help='only for a check')
    a.add_argument('--methods', help='only for a check')
    a.add_argument('--starts', action='store_true')
    a.add_argument('--out', required=True)
    a = a.parse_args()
    bad = 0
    for part in a.part or table.PARTS:
        name = run.file_of(a.stage, part, a.starts)
        try:
            run.need(a.stage == 'check' or not a.methods and not a.starts, 'a rehearsal and the final test are joined with all methods')
            parts = [x for f in a.folders for x in read(f, name)]
            rows = joined(parts, run.planned(part, run.methods_for(part, a.methods.split(',') if a.methods else None), run.people_for(a.stage, a.people)), run.versions(a.stage, part, check.git('rev-parse', 'HEAD')) if a.stage == 'final' else ())
            out = os.path.join(a.out, name)
            run.need(not os.path.exists(out), out + ' is there already')
            read_back = {run.key_of(r): x for path, _, some in parts for r, x in zip(some, run.records(path, some, a.stage != 'check'))}
            os.makedirs(a.out, exist_ok=True)
            with open(out[:-4] + '_read.jsonl', 'w') as f:
                f.writelines(read_back[run.key_of(r)] + '\n' for r in rows)
                run.keep(f)
            plan.write_note(out + '.txt', [n for _, notes, _ in parts for n in notes])
            with open(out + '.new', 'w', newline='') as f:
                w = csv.DictWriter(f, run.fields())
                w.writeheader()
                w.writerows(rows)
                run.keep(f)
            os.replace(out + '.new', out)                                   # the rows last: where they are, the rest is there too
            print('%s: %d rows of %d files, machines: %s' % (part, len(rows), len(parts), '; '.join(sorted({r['machine'] for r in rows}))))
        except (run.Refused, plan.NotThePlan) as x:
            print('%s: NOT JOINED, %s' % (part, x))
            bad = 3
    return bad


if __name__ == '__main__':
    raise SystemExit(main())
