"""Sleeve off, bib, blanket and towel for the common command (card 389): which way of each task's own script is which method, and one row that looks the same for every task.

Every method takes the person to be 2 cm from where the person is, except 'script, exact'. Good is the task's own rule with at most 10 N on the person.
'simple path' is the first version of each task: a fixed path from the measured places, without looking at the cloth.
"""
import importlib

ARMS = ('same', 'low', 'bent', 'bent and low')                          # what the person did with the arm before the sleeve comes off
OFF = "ours|moment=True"
TASKS = {
    'sleeve off': dict(module='tools.sleeve_off.run', share='rings_left', force='off_n', methods={'simple path': 'top', 'along the forearm': 'cuff', 'script': OFF}),
    'bib': dict(module='tools.bib_place.run', share='cover_min', force='cloth_n', methods={
        'simple path': 'dot|wrong=0.02', 'script': 'shut|straps=0.2|wrong=0.02', 'script, exact': 'shut|straps=0.2', 'script, not closed': 'ours|density=0.42|friction=0.45|wrong=0.02'}),
    'blanket': dict(module='tools.blanket_cover.run', share='cover_min', force='cloth_n', methods={
        'simple path': 'dot|density=0.32|friction=0.45|wrong=0.02', 'script': 'wide|wrong=0.02|sees=0.01', 'script, exact': 'wide', 'script, does not look': 'wide|wrong=0.02'}),
    'towel': dict(module='tools.towel.run', share='target_min', force='cloth_n', conds=('chest', 'middle', 'lower legs'), methods={
        'simple path': 'first|wrong=0.02', 'script': 'ours|chin=0.06|wrong=0.02|sees=0.01', 'script, exact': 'ours|chin=0.06', 'script, does not look': 'ours|chin=0.06|wrong=0.02'}),
}


def jobs(task, methods, people):
    from tools.dressing_path.run import ROBOTS
    ways = TASKS[task]['methods']
    for m in methods:
        assert m in ways or '|' in m or m.startswith(('net=', 'dp=')) and task != 'sleeve off', '%s has no method %s, only %s' % (task, m, ', '.join(ways))
    if task == 'sleeve off':
        return [(task, ROBOTS[p % 5], ARMS[p // 5 % 4], m, p) for p in people for m in methods]
    return [(task, '', c, m, p) for p in people for c in TASKS[task].get('conds', ('',)) for m in methods]


def episode(job):
    task, robot, cond, name, person = job
    t = TASKS[task]
    run, way, more = importlib.import_module(t['module']), t['methods'].get(name, name), {}
    if name.startswith('net='):                                         # a trained network moves the hands (two_hands.py), with the script's cloth and senses
        from tools.compare.two_hands import Pilot
        way, more = t['methods']['script'], dict(pilot=Pilot(name[4:], (task + ' ' + cond).strip()))
    if name.startswith('dp='):
        from tools.diffusion.drive import Towel
        way, more = t['methods']['script'], dict(pilot=Towel(name[3:], (task + ' ' + cond).strip(), person))
    r = run.episode((robot, 'nominal', cond, way, person) if task == 'sleeve off' else (person, cond, way) if task == 'towel' else (person, way), **more)
    row = dict(robot=robot, cond=cond or r.get('posture') or r.get('pose') or '', method=name, person=person, error=r.get('error', ''), gender=r.get('gender', ''), up=r.get(t['share'], ''), peak_n=r.get(t['force'], ''))
    try:
        row['good'] = int(bool(run.good({**dict.fromkeys(run.FIELDS, ''), **r}, force=10.0)))
        row['start'] = '' if task != 'sleeve off' or run.was_on(r) else 'was not on'
    except (ValueError, KeyError, TypeError) as x:                      # a stopped run without its numbers is not good
        row.update(good=0, error=row['error'] or 'no numbers: %s' % x)
    return row
