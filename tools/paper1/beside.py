"""What the next experiments write down beside a run of sleeve off, without touching it (wiki page Paper-1-Next-Experiments, N2 and N3).

1. The state after the first ``table.DEADLINE`` steps of the removal (0.1 s each): rings left, hardest press, grips and passages of the sleeve through the arm so far. The run goes on to its own end. A run that ended earlier keeps its end.
2. What a policy reads at the place of the cloth's force, straight before its network, at every step: for PPO as it is the force there is, for PPO without it exactly 0.

Nothing here takes a physics step or writes into the simulation. ``tools/sleeve_off/run.py`` calls ``EACH`` after every step of the removal.
"""
import json

import numpy as np

from tools.paper1 import table

COLUMNS = ('steps_30', 'rings_30', 'peak_30', 'grips_30', 'crossed_30', 'good_30', 'good15_30', 'force_looks', 'force_read', 'force_there', 'force_other')


def good(rings, peak, grips, crossed, most):
    """The rule for one moment: the arm is out, the hand had held the sleeve, nothing went through the arm, and nothing had pressed too hard."""
    return int(int(rings) == 0 and int(grips) >= 1 and int(crossed) == 0 and float(peak) <= most)


class Beside:
    """One run's notes. ``grips``: a function that says how often the hand has taken the sleeve so far."""

    def __init__(self, grips):
        self.grips, self.note, self.cloth, self.there = grips, None, 0.0, 0.0
        self.looks, self.read, self.other = 0, 0.0, 0                       # looks of the network, the most it read (N), looks at which it read something else than the force there was

    def install(self, masked):
        from tools.compare import rl_off
        from tools.sleeve_off import run as off
        off.EACH, layers = self.each, rl_off.layers

        def looked(w, x):
            self.look(x, masked)
            return layers(w, x)
        rl_off.layers = looked
        return self

    def each(self, u, steps, most):
        from tools.firm_contacts import crossing
        from tools.sleeve_off import run as off
        self.cloth = float(u.cloth_force_newtons)
        self.there = max(self.there, self.cloth)
        if steps == table.DEADLINE:
            self.note = dict(steps_30=steps, rings_30=off.rings(u), peak_30=float(most[0]), grips_30=self.grips(), crossed_30=len(crossing.NOW['watch'].events))

    def look(self, x, masked):
        """``x``: what the network gets, before it is made even. The force is the one after the last step; before the first there was none."""
        assert len(x) == 71
        got, want = np.float32(x[table.FORCE_AT]), np.float32(0.0 if masked else min(self.cloth, 30.0) / 10)
        self.looks, self.read, self.other = self.looks + 1, max(self.read, 10 * abs(float(got))), self.other + int(got != want)

    def row(self, r):
        """The columns for a finished row ``r``, and what is wrong with them ('' if nothing is)."""
        out = dict(force_looks=self.looks or '', force_read=self.read if self.looks else '', force_there=self.there if self.looks else '', force_other=self.other if self.looks else '')
        if r.get('start'):
            return dict(out, good_30=0, good15_30=0), ''
        raw = json.loads(r.get('raw') or '{}')
        end = None if r.get('error') else dict(steps_30=int(raw['off_steps']), rings_30=int(raw['rings_left']), peak_30=float(raw['off_n']), grips_30=self.grips(), crossed_30=int(r['crossed']))
        now = self.note or end
        if now is None:                                                     # it stopped with an error before the time was over
            return dict(out, good_30=0, good15_30=0), ''
        out.update(now, **{k: good(now['rings_30'], now['peak_30'], now['grips_30'], now['crossed_30'], most) for k, most in zip(('good_30', 'good15_30'), table.LIMITS)})
        wrong = []
        if end and (end['steps_30'] > table.DEADLINE) != (self.note is not None and end['steps_30'] != table.DEADLINE):
            wrong.append('%d steps, but %s note of step %d' % (end['steps_30'], 'a' if self.note else 'no', table.DEADLINE))
        if end and end['steps_30'] <= table.DEADLINE and (now != end or (out['good_30'], out['good15_30']) != (int(r['good']), int(r['good15']))):
            wrong.append('it ended in time, but the note says %s and the end %s' % (now, end))
        if end and any(now[k] > end[k] for k in ('steps_30', 'peak_30', 'grips_30', 'crossed_30')):
            wrong.append('the note says more than the end: %s, %s' % (now, end))
        return out, '; '.join(wrong)
