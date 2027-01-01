"""How far is a run, and how fast is this machine? (hub card 531)

    PAPER1_PACE=60 python -m tools.paper1.run --stage check ...      # a line every 60 s for every run under way
    python -m tools.paper1.pace --rows FOLDER --log LOG --need "sleeve off, real" 1      # a job's early check: fails unless these parts have rows, or are under way and moving

It only counts the calls of the simulation's physics step and reads the clock; nothing of the simulation is touched.
"""
import argparse
import os
import re
import sys
import threading
import time

NAME = 'PAPER1_PACE'
FRESH = 300                                                               # s: a line that is older says nothing about now
LINE = re.compile(r'^PACE (.+?) \| (\S+) \| (\S*) ?\| (\S+) \| at (\d+) \| (\d+) physics steps, ([\d.]+) s simulated, (\d+) s passed, ([\d.]+) ms a step in the last (\d+) s$')


class Pace:
    def __init__(self):
        self.steps = self.of = 0

    def install(self):
        from assistive_mujoco.core.sim import Simulator
        step = Simulator.physics_step

        def counted(sim, *a, **k):
            self.steps, self.of = self.steps + 1, sim.timestep
            return step(sim, *a, **k)
        Simulator.physics_step = counted
        return self

    def line(self, part, person, place, method, began, before, then, now):
        new, took = self.steps - before, now - then
        return 'PACE %s | %s | %s | %s | at %d | %d physics steps, %.1f s simulated, %d s passed, %.2f ms a step in the last %d s' % (part, person, place.replace(' ', '_'), method.replace(' ', '_'), now, self.steps, self.steps * self.of, now - began, 1000 * took / new if new else 0.0, took)


def watch(part, person, place='', method=''):
    """A line every so many seconds until this process ends. Does nothing without the switch."""
    every = float(os.environ.get(NAME) or 0)
    if not every:
        return None
    pace, began = Pace().install(), time.time()

    def tell():
        before, then = 0, time.time()
        while True:
            time.sleep(every)
            now = time.time()
            print(pace.line(part, person, place, method, began, before, then, now), flush=True)
            before, then = pace.steps, now
    threading.Thread(target=tell, daemon=True).start()
    return pace


def early(folder, log, needs, commit=None, now=None):
    """What is wrong at a job's early check: for every part so many rows without an error and with the machine's commit, or runs under way: no row yet, a last line
    of the last five minutes (``now``: s since 1970), and more physics steps in it than in the line before."""
    import json
    from tools.compare.plan import rows_of
    from tools.paper1.join import files
    from tools.paper1.run import covered, file_of, key_of
    wrong, seen, now = [], {}, time.time() if now is None else now
    if log and os.path.exists(log):
        with open(log) as f:
            for m in filter(None, (LINE.match(x.strip()) for x in f)):
                seen.setdefault((m[1], m[2], m[3], m[4]), []).append((int(m[5]), int(m[6])))
    for part, n in needs:
        paths = [p for stage in ('check', 'rehearsal', 'final') for p in files(folder, file_of(stage, part))]
        rows, planned = [], False
        for p in paths:
            rows += [r for r in rows_of(p) if r['part'] == part]
            with open(p + '.txt') as f:
                note = json.load(f)[-1]
            planned |= note.get('stage', 'check') != 'check'
            if commit and note['commit'] != commit:
                wrong.append('%s: made with commit %s, not %s' % (part, note['commit'][:8], commit[:8]))
            if note['mujoco'] != '4.2.0':
                wrong.append('%s: MuJoCo %s' % (part, note['mujoco']))
        errors = [r['error'] for r in rows if r['error']]
        unread = [r['person'] for r in rows if not r['error'] and (not int(r['checked'] or 0) or not r['start_sum'])]
        if errors:
            wrong.append('%s: %s' % (part, 'rows with an error; ' + covered('%d, first: %s' % (len(errors), errors[0])) if planned else '%d rows with an error, first: %s' % (len(errors), errors[0])))
        if unread:
            wrong.append('%s: rows whose setup was not read: %s' % (part, ' '.join(unread)))
        done = {tuple(x.replace(' ', '_') for x in (person, place, method)) for method, place, person in map(key_of, rows)}
        moving = [k for k, v in seen.items() if k[0] == part and k[1:] not in done and now - v[-1][0] <= FRESH and v[-1][1] > (v[-2][1] if len(v) > 1 else 0)]
        print('%s: %d rows, %d runs under way and moving, %d needed' % (part, len(rows), len(moving), n))
        if len(rows) + len(moving) < n:
            wrong.append('%s: %d rows and %d moving runs, not %d' % (part, len(rows), len(moving), n))
    return wrong


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--rows', required=True)
    a.add_argument('--log')
    a.add_argument('--commit')
    a.add_argument('--need', nargs=2, action='append', required=True, metavar=('PART', 'N'))
    a = a.parse_args()
    wrong = early(os.path.expanduser(a.rows), a.log and os.path.expanduser(a.log), [(p, int(n)) for p, n in a.need], a.commit)
    for x in wrong:
        print('WRONG: ' + x)
    print('early check: ' + ('NOT fine' if wrong else 'fine'))
    return int(bool(wrong))


if __name__ == '__main__':
    sys.exit(main())
