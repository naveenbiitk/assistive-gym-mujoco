"""Is the band longer than the two real tabs when the magnets catch? (card 407)

lock.py lets the band be as long as the way between the corners at that moment, if that is more than the two tabs, so that nothing jerks. Then the lock would be easier than a real one. This prints both lengths (m).

    PYTHONPATH=. python -m tools.gown.lock_length 518300-518311
"""
import sys
from multiprocessing import get_context

WAY = 'friction=true,robot=1,lock=1,calm=8,stop=13'


def one(n):
    import tools.gown.lock as lock
    import tools.gown.run as run
    seen, old = {}, lock.Locked.press

    def press(self):
        was, v = self.caught, old(self)
        if self.caught and not was:
            seen.update(corners=round(self.around, 3), tabs=round(2 * self.way['tab'] + 2 * lock.TIP + lock.CATCH, 3), gap=round(self.tips_apart, 4))
        return v
    lock.Locked.press = press
    run.episode((WAY, n))
    lock.Locked.press = old
    return n, seen


if __name__ == '__main__':
    a, b = map(int, sys.argv[1].split('-'))
    with get_context('spawn').Pool(4) as p:
        for x in p.imap_unordered(one, range(a, b + 1)):
            print(*x, flush=True)
