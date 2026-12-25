"""Sleeve off, bib, blanket and towel for the common command (card 389): which way of each task's own script is which method, and one row that looks the same for every task.

Every method takes the person to be 2 cm from where the person is, except 'script, exact'. Good is the task's own rule with at most 10 N on the person.
'simple path' is the first version of each task, never tuned: a fixed path from the measured places, without looking at the cloth. The classic controller of the table is 'follows' (card 390).
"""
import importlib
import json

ARMS = ('same', 'low', 'bent', 'bent and low')                          # what the person did with the arm before the sleeve comes off
OFF = "ours|moment=True|side='outer'|around=0.1|grips=0.05"            # card 354; not worse than the one before: 88 against 87 % of 141 (24 December). The hand holds only what is within 5 cm, like the simple controllers' (card 414)
TASKS = {
    'sleeve off': dict(module='tools.sleeve_off.run', share='rings_left', force='off_n', methods={
        'simple path': 'top|wrong=0.02', 'along the forearm': 'cuff|wrong=0.02', 'script': OFF + '|wrong=0.02', 'script, exact': OFF, 'simple path, exact': 'top'}),
    'bib': dict(module='tools.bib_place.run', share='cover_min', force='cloth_n', methods={
        'simple path': 'dot|wrong=0.02', 'script': 'shut|straps=0.2|wrong=0.02', 'script, exact': 'shut|straps=0.2', 'script, not closed': 'ours|density=0.42|friction=0.45|wrong=0.02'}),
    'blanket': dict(module='tools.blanket_cover.run', share='cover_min', force='cloth_n', methods={
        'simple path': 'dot|density=0.32|friction=0.45|wrong=0.02', 'script': 'wide|wrong=0.02|sees=0.01', 'script, exact': 'wide', 'script, does not look': 'wide|wrong=0.02'}),
    'towel': dict(module='tools.towel.run', share='target_min', force='cloth_n', conds=('chest', 'middle', 'lower legs'), methods={
        'simple path': 'first|wrong=0.02', 'script': 'ours|chin=0.06|wrong=0.02|sees=0.01', 'script, exact': 'ours|chin=0.06', 'script, does not look': 'ours|chin=0.06|wrong=0.02'}),
}
CLASSIC = ('nothing', 'fixed', 'follows', 'gives way', 'follows, looks')      # card 390: the floor and the simple controllers, each tuned on used people; 'follows' is the classic controller of the table, for blanket and towel with a look at the cloth's edge (card 414)


def classic(task, robot, cond, name, person):
    """One run of card 390's controllers with this command's people, scenes and rule."""
    from tools.classic import beds, sleeves
    from tools.classic.numbers import numbers
    name, _, slow = name.partition('|slow=')
    v = numbers(task, name)
    if slow:                                                            # card 428: the simple controller with the velocity damper too
        assert task == 'sleeve off', 'the damper is for one arm'
        v['damper'] = float(slow)
    if task == 'sleeve off':
        from tools.sleeve_off import run as off

        def undress(u, t, go, **kw):
            if name != 'nothing':
                return sleeves.pull_off(u, t, go, person, v, name)
            t.phase = 'pull'
            for _ in range(off.STEPS):
                go([0.0] * u.action_robot_len)
            return 0.0
        script, off.undress = off.undress, undress
        try:
            return off.episode((robot, 'nominal', cond, OFF, person))    # on the scene of the script; what the controller is told is 2 cm wrong all the same
        finally:
            off.undress = script
    beds.target_of = lambda person: cond
    s = dict(blanket=beds.make_blanket, towel=beds.make_towel, bib=beds.make_bib)[task](name, person, v)
    beds.change_hands(s, name, v)
    row = dict(gender=s.person.gender, pose=s.person.posture if task == 'bib' else s.person.pose, error='')
    try:
        r = beds.hold_and_let_go(s) if name == 'nothing' else beds.run_bib(s) if task == 'bib' else s.run()
    except Exception as x:                                              # noqa: BLE001
        r = dict({k + '_n': n for k, n in s.peak.items()}, error='%s: %s' % (type(x).__name__, str(x)[:120]))
    r = {k: round(float(x), 4) if k != 'error' else x for k, x in r.items()}
    return {**row, **({'target_min': r['cover_min']} if 'cover_min' in r else {}), **r}


def jobs(task, methods, people):
    from tools.dressing_path.run import ROBOTS
    ways = TASKS[task]['methods']
    for m in methods:
        assert m in ways or m in CLASSIC and (m != 'follows, looks' or task in ('blanket', 'towel')) or '|' in m or m.startswith(('net=', 'rl=')) and task != 'sleeve off', '%s has no method %s, only %s' % (task, m, ', '.join([*ways, *CLASSIC]))
    if task == 'sleeve off':
        return [(task, ROBOTS[p % 5], ARMS[p // 5 % 4], m, p) for p in people for m in methods]
    return [(task, '', c, m, p) for p in people for c in TASKS[task].get('conds', ('',)) for m in methods]


def episode(job):
    task, robot, cond, name, person = job
    t = TASKS[task]
    base, _, change = name.partition('|')                               # 'script|slow=0.03': the script with this changed or added (card 414)
    run, way, more = importlib.import_module(t['module']), t['methods'].get(name) or ('%s|%s' % (t['methods'][base], change) if base in t['methods'] else name), {}
    if name.startswith('net='):                                         # a trained network moves the hands (two_hands.py), with the script's cloth and senses
        from tools.compare.two_hands import Pilot
        way, more = t['methods']['script'], dict(pilot=Pilot(name[4:], (task + ' ' + cond).strip()))
    if name.startswith('rl='):                                          # learned by trial and error (rl_two.py)
        from tools.compare.rl_two import Policy
        way, more = t['methods']['script'], dict(pilot=Policy(name[3:], (task + ' ' + cond).strip()))
    if name.split('|')[0] in CLASSIC:
        r = classic(task, robot, cond, name, person)
    else:
        r = run.episode((robot, 'nominal', cond, way, person) if task == 'sleeve off' else (person, cond, way) if task == 'towel' else (person, way), **more)
    row = dict(raw=json.dumps({k: v for k, v in r.items() if v not in ('', None)}, default=float), robot=robot, cond=cond or r.get('posture') or r.get('pose') or '', method=name, person=person, error=r.get('error', ''), gender=r.get('gender', ''), up=r.get(t['share'], ''),
               peak_n=r.get(t['force'], ''), cloth_n=r.get('off_cloth_n', r.get('cloth_n', '')), robot_n=r.get('off_robot_n', r.get('robot_person_n', '')))
    try:
        for k, most in (('good', 10.0), ('good15', 15.0)):
            row[k] = int(bool(run.good({**dict.fromkeys(run.FIELDS, ''), **r}, force=most)))
        row['start'] = '' if task != 'sleeve off' or run.was_on(r) else 'was not on'
    except (ValueError, KeyError, TypeError) as x:                      # a stopped run without its numbers is not good
        row.update(good=0, good15=0, error=row['error'] or 'no numbers: %s' % x)
    return row
