"""What the next experiments write down beside a run of sleeve off, without touching it (wiki page Paper-1-Next-Experiments, N2 and N3).

1. The state after the first ``table.DEADLINE`` steps of the removal (0.1 s each): rings left, hardest press, grips and passages of the sleeve through the arm so far. The run goes on to its own end. A run that ended earlier keeps its end.
   ``steps_done``: how many steps the removal made in all, also if the run then stopped with an error.
2. What a policy reads at the place of the cloth's force, straight before its network, at every step: for PPO as it is the force there is, for PPO without it exactly 0.
3. ``crossed_before``: passages of the sleeve through the arm in earlier placings of the sleeve. While the scene looks for a start it places the sleeve several times, and the count that the rule goes by (``crossed``) begins anew
   with each, as in the final test: the sleeve of an earlier placing is gone. For the reader only, no rule goes by it (Codex, 31 December). The placing that is used counts from its beginning, its preparation included.

Nothing here takes a physics step or writes into the simulation. ``tools/sleeve_off/run.py`` calls ``EACH`` after every step of the removal. What does not fit raises ``Mismatch``, which no task turns into a missed run;
so does an error in the measuring itself (``check.sure``).
"""
import json
import math

import numpy as np

from tools.paper1 import table
from tools.paper1.check import Mismatch, sure

COLUMNS = ('steps_done', 'steps_30', 'rings_30', 'peak_30', 'grips_30', 'crossed_30', 'good_30', 'good15_30', 'force_looks', 'force_read', 'force_there', 'force_other', 'crossed_before')
NOTE = ('steps_30', 'rings_30', 'peak_30', 'grips_30', 'crossed_30')


def good(rings, peak, grips, crossed, most):
    """The rule for one moment: the arm is out, the hand had held the sleeve, nothing went through the arm, and nothing had pressed too hard."""
    return int(float(rings) == 0 and float(grips) >= 1 and float(crossed) == 0 and float(peak) <= most)


def impossible(note):
    """What no moment of a removal can be: whole rings from 0 to all of them, whole counts, a force that is a number and not below 0, a step from 1 to the deadline."""
    n = {k: float(note[k]) for k in NOTE}
    whole = lambda k, lo, hi: n[k] == int(n[k]) and lo <= n[k] <= hi if math.isfinite(n[k]) else False      # noqa: E731
    bad = [k for k, lo, hi in (('steps_30', 1, table.DEADLINE), ('rings_30', 0, table.RINGS), ('grips_30', 0, math.inf), ('crossed_30', 0, math.inf)) if not whole(k, lo, hi)]
    return bad + ([] if math.isfinite(n['peak_30']) and n['peak_30'] >= 0 else ['peak_30'])


class Beside:
    """One run's notes. ``grips``: a function that says how often the hand has taken the sleeve so far."""

    def __init__(self, grips):
        self.grips, self.note, self.cloth, self.there, self.steps, self.before = grips, None, 0.0, 0.0, 0, 0
        self.looks, self.read, self.other = 0, 0.0, 0                       # looks of the network, the most it read (N), looks at which it read something else than the force there was

    def install(self, masked):
        from tools.compare import rl_off
        from tools.firm_contacts import crossing
        from tools.sleeve_off import run as off
        off.EACH, layers, place = self.each, rl_off.layers, crossing.place

        def looked(w, x):
            self.look(x, masked)
            return layers(w, x)

        @sure
        def earlier():
            self.before += len(crossing.NOW['watch'].events) if 'watch' in crossing.NOW else 0

        def placed(sleeve):
            earlier()
            place(sleeve)
        rl_off.layers, crossing.place = looked, placed
        return self

    @sure
    def each(self, u, steps, most):
        from tools.firm_contacts import crossing
        from tools.sleeve_off import run as off
        self.cloth, self.steps = float(u.cloth_force_newtons), steps
        if not math.isfinite(self.cloth) or not np.isfinite(most).all():
            raise Mismatch('step %d: the cloth presses %s N, the most so far %s' % (steps, self.cloth, most))      # max() would hide it
        self.there = max(self.there, self.cloth)
        if steps == table.DEADLINE:
            self.note = dict(steps_30=steps, rings_30=off.rings(u), peak_30=float(most[0]), grips_30=self.grips(), crossed_30=len(crossing.NOW['watch'].events))

    @sure
    def look(self, x, masked):
        """``x``: what the network gets, before it is made even. The force is the one after the last step; before the first there was none."""
        if len(x) != 71 or not np.isfinite(x).all():
            raise Mismatch('the network got %d numbers, %d of them no numbers' % (len(x), int((~np.isfinite(x)).sum())))
        got, want = np.float32(x[table.FORCE_AT]), np.float32(0.0 if masked else min(self.cloth, 30.0) / 10)
        self.looks, self.read, self.other = self.looks + 1, max(self.read, 10 * abs(float(got))), self.other + int(got != want)

    @sure
    def row(self, r):
        """The columns for a finished row ``r``, and what is wrong with them ('' if nothing is)."""
        seen = dict(force_looks=self.looks, force_read=self.read, force_there=self.there, force_other=self.other) if self.looks else dict.fromkeys(('force_looks', 'force_read', 'force_there', 'force_other'), '')
        out = dict(seen, steps_done=self.steps or '', crossed_before=self.before)
        if r.get('start'):
            return dict(out, good_30=0, good15_30=0), 'somebody was left out, and the removal made %d steps' % self.steps if self.steps or self.looks else ''
        wrong = ['the network looked %d times in %d steps' % (self.looks, self.steps)] if self.looks > self.steps + 1 else []      # one more only if the step after the look stopped with an error
        raw = json.loads(r.get('raw') or '{}')
        end = None if r.get('error') else dict(steps_30=int(raw['off_steps']), rings_30=int(raw['rings_left']), peak_30=float(raw['off_n']), grips_30=self.grips(), crossed_30=int(r['crossed']))
        now = self.note or end
        if (self.note is not None) != (self.steps >= table.DEADLINE):
            wrong.append('%d steps, but %s note of step %d' % (self.steps, 'a' if self.note else 'no', table.DEADLINE))
        if now is None:                                                     # it stopped with an error before the time was over
            return dict(out, good_30=0, good15_30=0), '; '.join(wrong)
        out.update(now, **{k: good(now['rings_30'], now['peak_30'], now['grips_30'], now['crossed_30'], most) for k, most in zip(('good_30', 'good15_30'), table.LIMITS)})
        if end and end['steps_30'] != self.steps:
            wrong.append('the run says %d steps, %d were seen' % (end['steps_30'], self.steps))
        if end and end['steps_30'] <= table.DEADLINE and (now != end or (out['good_30'], out['good15_30']) != (int(r['good']), int(r['good15']))):
            wrong.append('it ended in time, but the note says %s and the end %s' % (now, end))
        if end and any(now[k] > end[k] for k in ('steps_30', 'peak_30', 'grips_30', 'crossed_30')):
            wrong.append('the note says more than the end: %s, %s' % (now, end))
        if impossible(dict(now, steps_30=min(now['steps_30'], table.DEADLINE))):
            wrong.append('the note cannot be: %s' % now)
        return out, '; '.join(wrong)
