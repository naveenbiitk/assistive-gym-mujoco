"""For the paper's results: how the order of the methods depends on the force limit, and where each method fails (card 322). No new run: it counts the stored rows of tests again.

    PYTHONPATH=. python -m tools.paper.by_limit            # tables to tools/paper/results/by_limit.md, curves to by_limit.csv
    PYTHONPATH=. python -m tools.paper.by_limit --figure    # and tools/paper/results/by_limit.png (needs matplotlib)

A run counts at a limit of x N when the task is done and nothing ever pressed the person harder than x. The marks of all these tests were fixed for 10 N (some also for 15 N). The other limits were looked at
afterwards, and every script and the simple controller were tuned for 10 N: our sleeve scripts wait when the cloth presses with 8 N. So a curve says what these controllers do, not what the best controller for 5 N would do.
"""
import argparse
import collections
import csv
import json
import math

LIMITS, NONE = (5, 7.5, 10, 12.5, 15, 20), 1e9
C, P, F = 'tools/compare/results/', 'tools/paper/rows/', 'tools/fair/results/compared_usual_'
SCRIPT, PPO, SIMPLE = 'our script', 'PPO', 'simple controller'
#: name: (files, {method in the rows: its name here}, what the reader has to know)
TESTS = collections.OrderedDict([
    ('Sleeve on, usual body, with the simple controller', ((F + 'sleeve_on.csv',), {'way': SCRIPT, 'rl=sleeve_on_ppo0': PPO, 'follows': SIMPLE, 'script|on=0|sway=0': 'our oldest script'}, 'practice, 200 used people, 0.005 s; our script is `way`, two changes before the plan\'s')),
    ('Sleeve on, usual body, dry skin', ((C + 'by_elbow/test_dry.csv',), {'way, by the elbow': SCRIPT, 'way|turns=2|straighter=1': 'our script before the elbow choice', 'rl=sleeve_on_ppo0': PPO}, 'test, 300 new people, 0.005 s')),
    ('Sleeve on, usual body, moist skin', ((C + 'by_elbow/test_moist.csv',), {'way, by the elbow': SCRIPT, 'way|turns=2|straighter=1': 'our script before the elbow choice', 'rl=sleeve_on_ppo0': PPO}, 'test, the same 300 people, 0.005 s')),
    ('Sleeve on, real US sizes, dry skin', ((C + 'by_elbow/test_real_dry.csv',), {'way, by the elbow': SCRIPT, 'way|turns=2|straighter=1': 'our script before the elbow choice', 'rl=sleeve_on_repaired_body_ppo0': PPO}, 'test, the same 300 people, 0.005 s, repaired body')),
    ('Sleeve off, usual body', ((C + 'ppo_off/test_585000_585599.csv',), {"ours|moment=True|side='outer'|around=0.1|wrong=0.02": SCRIPT, 'rl=sleeve_off_ppo0': PPO, 'follows|damper=0.03': SIMPLE, 'script': 'our script without the slow-down rule'}, 'test, 577 new people, 0.01 s; the simple controller before its last search')),
    ('Sleeve off, usual body, simple controller after its last search', ((F + 'sleeve_off.csv',), {'script': SCRIPT, 'rl=sleeve_off_ppo0': PPO, 'follows': SIMPLE}, 'practice, 190 used people, 0.01 s')),
    ('Sleeve off, usual body, three copying networks', ((P + 'sleeve_off_usual_603000.csv',), {'script': SCRIPT, 'rl=sleeve_off_ppo0': PPO, 'copy=sleeve_off_copied0': 'copying, training 1', 'copy=sleeve_off_copied1': 'copying, training 2', 'copy=sleeve_off_copied2': 'copying, training 3'}, 'test, 285 new people, 0.005 s; the copies with the hand that stopped too early')),
    ('Sleeve off, real US sizes', ((P + 'sleeve_off_real_602000.csv', P + 'sleeve_off_real_602000_training3.csv'), {'script, thick bodies': SCRIPT, 'rl=sleeve_off_real_sizes_ppo0': 'PPO, training 1', 'rl=sleeve_off_real_sizes_ppo1': 'PPO, training 2', 'rl=sleeve_off_real_sizes_ppo2': 'PPO, training 3'}, 'test, 282 new people, 0.005 s, repaired body')),
    ('Bib, usual body', ((F + 'bib.csv',), {'script, repaired': SCRIPT, 'follows': SIMPLE}, 'practice, 200 used people')),
    ('Blanket, usual body', ((F + 'blanket.csv',), {'script, repaired': SCRIPT, 'follows, looks': SIMPLE}, 'practice, 200 used people')),
    ('Towel, usual body', ((F + 'towel.csv',), {'script, repaired': SCRIPT, 'follows, looks': SIMPLE}, 'practice, 200 used people, three places each')),
])
RULE = {'bib': 'tools.bib_place.run', 'blanket': 'tools.blanket_cover.run', 'towel': 'tools.towel.run'}


def short(m, task):
    m = m.replace('tools/compare/policies/', '').replace('.npz', '').replace('|slow=0.03', '')
    return m.split('|')[0] if m.startswith('follows') and '|speed' in m and task != 'towel' else m      # the numbers of the simple controller's search; on the towel they are a worse try for the chest (153 of 200 against 177), not the plan's


def force(r):
    """The largest force on the person if the task is done, None if it is not."""
    if r['error']:
        return None
    raw = json.loads(r['raw']) if r.get('raw') else {}
    if r['task'] in RULE:
        import importlib
        run = importlib.import_module(RULE[r['task']])
        return raw['cloth_n'] if run.good({**dict.fromkeys(run.FIELDS, ''), 'error': '', **raw}, force=NONE) else None      # its other rules (neck, robots, chair) stay
    if r['task'] == 'sleeve on':
        return float(r['peak_n']) if float(r['up'] or 0) >= 0.6 else None
    left = raw.get('rings_left', r['up'])
    return float(r['peak_n']) if str(left) in ('0', '0.0') else None


def read(name):
    """{method: {person: [force or None, one for every place]}}, the same persons for every method."""
    files, names, _ = TESTS[name]
    M = {v: collections.defaultdict(dict) for v in names.values()}
    out = set()
    for f in files:
        for r in csv.DictReader(open(f)):
            m = names.get(short(r['method'], r['task']))
            if not m:
                continue
            x = force(r)
            for limit, k in ((10, 'good'), (15, 'good15')):
                assert int(r[k]) == int(x is not None and x <= limit), (name, r['person'], m, k)      # the count of the test itself
            M[m][r['person']][r['cond'] if r['task'] == 'towel' else ''] = x
            if r['task'] == 'sleeve off' and r['start']:
                out.add(r['person'])
    keep = set.intersection(*[set(v) for v in M.values()]) - out
    return {m: {p: list(v[p].values()) for p in sorted(keep)} for m, v in M.items()}


def share(v, x):
    return 100 * sum(f is not None and f <= x for fs in v.values() for f in fs) / sum(map(len, v.values()))


def count(v, x):
    return sum(f is not None and f <= x for fs in v.values() for f in fs)


def pair(a, b, x):
    """Points of a over b at limit x with the 95 % interval over people."""
    d = [100 * (sum(f is not None and f <= x for f in a[p]) / len(a[p]) - sum(f is not None and f <= x for f in b[p]) / len(b[p])) for p in a]
    m = sum(d) / len(d)
    h = 1.96 * math.sqrt(sum((v - m) ** 2 for v in d) / (len(d) - 1) / len(d))
    return '%+.1f (%+.1f to %+.1f)' % (m, m - h, m + h)


def tables():
    out = ['# Success against the force limit, from stored rows', '', __doc__.split('\n\n')[-1].replace('\n', ' ').strip(), '', 'Percent of runs done with at most that force; in brackets the runs at 10 N. "Middle": the middle case of the largest force among the runs that were done.', '']
    curves = []
    for name, (_, _, note) in TESTS.items():
        R = read(name)
        n, runs = len(next(iter(R.values()))), sum(map(len, next(iter(R.values())).values()))
        out += ['## ' + name, '', '%s%s.' % (note[0].upper() + note[1:], '' if runs == n else ' (%d runs)' % runs), '', '| | ' + ' | '.join('%g N' % x for x in LIMITS) + ' | no limit | middle |', '|---|' + '---:|' * (len(LIMITS) + 2)]
        for m, v in R.items():
            f = sorted(x for fs in v.values() for x in fs if x is not None)
            out.append('| %s | %s | %.0f | %.1f N |' % (m, ' | '.join('%.0f%s' % (share(v, x), ' (%d)' % count(v, x) if x == 10 else '') for x in LIMITS), share(v, NONE), f[len(f) // 2]))
            curves += [dict(test=name, method=m, limit=x / 4, percent=round(share(v, x / 4), 2)) for x in range(0, 81)]
        first = list(R)[0]
        out += ['', '| ' + first + ' against, points | 5 N | 10 N | 15 N | no limit |', '|---|---:|---:|---:|---:|']
        out += ['| %s | %s |' % (m, ' | '.join(pair(R[first], v, x) for x in (5, 10, 15, NONE))) for m, v in list(R.items())[1:]] + ['']
    return out, curves


def figure(curves, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    INK, SOFT, GRID = '#0b0b0b', '#52514e', '#e1e0d9'
    look = {SCRIPT: ('#2a78d6', '-'), PPO: ('#eb6834', '-'), SIMPLE: ('#1baf7a', '-'), 'our script before the elbow choice': ('#2a78d6', (0, (4, 2)))}
    look.update({'PPO, training %d' % k: ('#eb6834', s) for k, s in ((1, '-'), (2, (0, (4, 2))), (3, (0, (1, 1.5))))})
    panels = {'Sleeve on, usual body, with the simple controller': 'Sleeve on, dry skin (practice, 200)', 'Sleeve on, usual body, moist skin': 'Sleeve on, moist skin (test, 300)', 'Sleeve on, real US sizes, dry skin': 'Sleeve on, real US sizes (test, 300)',
              'Sleeve off, usual body': 'Sleeve off, usual body (test, 577)', 'Sleeve off, real US sizes': 'Sleeve off, real US sizes (test, 282)', 'Towel, usual body': 'Towel, usual body (practice, 200)'}
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'text.color': INK, 'axes.labelcolor': SOFT, 'xtick.color': SOFT, 'ytick.color': SOFT})
    fig, axes = plt.subplots(2, 3, figsize=(12, 7), sharex=True, sharey=True)
    for ax, name in zip(axes.flat, panels):
        for x in (10, 15):
            ax.axvline(x, color='#c3c2b7', lw=1, zorder=0)
        by = collections.OrderedDict()
        for c in curves:
            if c['test'] == name and c['method'] in look:
                by.setdefault(c['method'], []).append((c['limit'], c['percent']))
        for m, xy in by.items():
            ax.plot(*zip(*xy), color=look[m][0], ls=look[m][1], lw=2, label=m, solid_capstyle='round')
        ax.set_title(panels[name], loc='left', fontsize=10, color=INK)
        ax.grid(axis='y', color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        for s in ('top', 'right', 'left'):
            ax.spines[s].set_visible(False)
        ax.spines['bottom'].set_color('#c3c2b7')
        ax.tick_params(length=0)
        ax.set(xlim=(0, 20), ylim=(0, 100), xticks=(0, 5, 10, 15, 20), yticks=(0, 25, 50, 75, 100))
        ax.legend(loc='lower right', frameon=False, fontsize=8.5, labelcolor=INK)
    for ax in axes[1]:
        ax.set_xlabel('largest force allowed on the person (N)')
    for ax in axes[:, 0]:
        ax.set_ylabel('runs done within the limit (%)')
    fig.tight_layout()
    fig.savefig(path, dpi=160, facecolor='white')
    return fig


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--figure', action='store_true')
    a = a.parse_args()
    lines, curves = tables()
    with open('tools/paper/results/by_limit.md', 'w') as f:
        f.write('\n'.join(lines))
    with open('tools/paper/results/by_limit.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, curves[0])
        w.writeheader()
        w.writerows(curves)
    print('\n'.join(lines))
    if a.figure:
        figure(curves, 'tools/paper/results/by_limit.png')
