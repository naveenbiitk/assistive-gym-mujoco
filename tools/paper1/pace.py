"""How far is a run, and how fast is this machine? (hub card 531)

    PAPER1_PACE=60 python -m tools.paper1.run --stage check ...      # a line every 60 s for every run under way
    python -m tools.paper1.pace --rows FOLDER --log LOG --need "sleeve off, real" 1      # a job's early check: fails unless these parts have rows, or are under way and moving

It only counts the calls of the simulation's physics step and reads the clock; nothing of the simulation is touched.
"""
import argparse
import glob
import os
import re
import sys
import threading
import time

NAME = 'PAPER1_PACE'
LINE = re.compile(r'^PACE (.+?) \| (\S+) \| (\S*) ?\| (\d+) physics steps, ([\d.]+) s simulated, (\d+) s passed, ([\d.]+) ms a step in the last (\d+) s$')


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

    def line(self, part, person, place, began, before, then, now):
        new, took = self.steps - before, now - then
        return 'PACE %s | %s | %s | %d physics steps, %.1f s simulated, %d s passed, %.2f ms a step in the last %d s' % (part, person, place.replace(' ', '_'), self.steps, self.steps * self.of, now - began, 1000 * took / new if new else 0.0, took)


def watch(part, person, place=''):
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
            print(pace.line(part, person, place, began, before, then, now), flush=True)
            before, then = pace.steps, now
    threading.Thread(target=tell, daemon=True).start()
    return pace


def early(folder, log, needs, commit=None):
    """What is wrong at a job's early check: for every part so many rows without an error and with the machine's commit, or runs under way whose last two lines moved on."""
    import csv
    import json
    wrong, seen = [], {}
    if log and os.path.exists(log):
        with open(log) as f:
            for m in filter(None, (LINE.match(x.strip()) for x in f)):
                seen.setdefault((m[1], m[2], m[3]), []).append(int(m[4]))
    for part, n in needs:
        paths = glob.glob(os.path.join(folder, '*_%s.csv' % part.replace(', ', '_').replace(' ', '_')))
        rows = []
        for p in paths:
            with open(p) as f:
                rows += [r for r in csv.DictReader(f) if r['part'] == part]
            with open(p + '.txt') as f:
                note = json.load(f)[-1]
            if commit and note['commit'] != commit:
                wrong.append('%s: made with commit %s, not %s' % (part, note['commit'][:8], commit[:8]))
            if note['mujoco'] != '4.2.0':
                wrong.append('%s: MuJoCo %s' % (part, note['mujoco']))
        errors = [r['error'] for r in rows if r['error']]
        unread = [r['person'] for r in rows if not r['error'] and (not int(r['checked'] or 0) or not r['start_sum'])]
        if errors:
            wrong.append('%s: %d rows with an error, first: %s' % (part, len(errors), errors[0]))
        if unread:
            wrong.append('%s: rows whose setup was not read: %s' % (part, ' '.join(unread)))
        done = {r['person'] for r in rows}
        moving = [k for k, v in seen.items() if k[0] == part and k[1] not in done and v[-1] > (v[-2] if len(v) > 1 else 0)]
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
