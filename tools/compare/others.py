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
        assert m in ways or '|' in m or (task == 'sleeve off' and m.startswith('posture=')), '%s has no method %s, only %s' % (task, m, ', '.join(ways))
    if task == 'sleeve off':
        return [(task, ROBOTS[p % 5], ARMS[p // 5 % 4], m, p) for p in people for m in methods]
    return [(task, '', c, m, p) for p in people for c in TASKS[task].get('conds', ('',)) for m in methods]


def episode(job):
    task, robot, cond, name, person = job
    t = TASKS[task]
    run, way = importlib.import_module(t['module']), t['methods'].get(name, name)
    if task == 'sleeve off' and name.startswith('posture='):            # card 419: 'posture=plan', and 'posture=script', the script told 2 cm wrong; 'script' above is told exactly
        from tools.posture import off
        r = off.episode(robot, cond, name[8:], person)
    else:
        r = run.episode((robot, 'nominal', cond, way, person) if task == 'sleeve off' else (person, cond, way) if task == 'towel' else (person, way))
    row = dict(robot=robot, cond=cond or r.get('posture') or r.get('pose') or '', method=name, person=person, error=r.get('error', ''), gender=r.get('gender', ''), up=r.get(t['share'], ''), peak_n=r.get(t['force'], ''))
    try:
        for k, most in (('good', 10.0), ('good15', 15.0)):
            row[k] = int(bool(run.good({**dict.fromkeys(run.FIELDS, ''), **r}, force=most)))
        row['start'] = '' if task != 'sleeve off' or run.was_on(r) else 'was not on'
    except (ValueError, KeyError, TypeError) as x:                      # a stopped run without its numbers is not good
        row.update(good=0, good15=0, error=row['error'] or 'no numbers: %s' % x)
    return row
