"""tools/colab/run.py without Colab: a machine is stopped only when its work is here or was never begun."""
import argparse
import base64
import hashlib
import json
import os
import subprocess
import sys

import pytest

from tools.colab import run

ROWS = b'person,good\n1,1\n2,0\n'


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A made-up Colab. ``w.look``: what each look brings (an exception, or the machine's answer; the last one stays); ``w.files``: what each download brings."""
    w = argparse.Namespace(did=[], look=[dict(rows=2, ended='0')], files=[ROWS], stops=[''], sessions='[n-0] x | Hardware: CPU', on=[], out=str(tmp_path / 'rows.part0'), clock=[0.0])

    def colab(*a, limit=0):
        w.did.append(a[0])
        if a[0] == 'download':
            with open(a[-1], 'wb') as f:
                f.write(w.files.pop(0) if len(w.files) > 1 else w.files[0])
        if a[0] == 'stop' and w.stops[0]:
            raise RuntimeError(w.stops[0])
        if a[0] == 'sessions':
            w.did.pop()
            if isinstance(w.sessions, Exception):
                raise w.sessions
            return w.sessions
        return 'READY'

    def vm(session, job, limit=0):
        w.did.append(job['do'])
        if job['do'] != 'look':
            return 'PROCESSOR AMD EPYC\n'
        x = w.look.pop(0) if len(w.look) > 1 else w.look[0]
        if isinstance(x, Exception):
            raise x
        return 'LOOK ' + json.dumps(dict(dict(log='its log', sha256=hashlib.sha256(ROWS).hexdigest()), **x)) + '\n'
    monkeypatch.setattr(run, 'colab', colab)
    monkeypatch.setattr(run, 'vm', vm)
    monkeypatch.setattr(run.time, 'sleep', lambda s: w.clock.__setitem__(0, w.clock[0] + s))
    monkeypatch.setattr(run.time, 'time', lambda: w.clock[0])
    w.go = lambda again=False: run.one(argparse.Namespace(name='n', commit='c', command=[], env=[], again=again, tries=1, high_mem=False, processor='AMD', hours=2, patience=30, on=w.on), 'n-0', '1-2', w.out)
    return w


def test_rows_that_are_here_stop_the_machine(world):
    assert world.go() == '' and world.did[-2:] == ['download', 'stop'] and open(world.out, 'rb').read() == ROWS


def test_a_lost_connection_keeps_the_machine_and_the_same_command_fetches_the_rows(world, capsys):
    world.look = [RuntimeError('no connection')]
    assert 'no answer' in world.go() and 'stop' not in world.did and world.clock[0] > 1800 and 'KEPT' in capsys.readouterr().out
    world.look, world.did[:] = [RuntimeError('still not'), dict(rows=2, ended='0')], []
    assert world.go(again=True) == '' and world.did == ['look', 'look', 'download', 'stop']      # nothing is made or started a second time


def test_a_short_silence_is_waited_for(world):
    world.look = [RuntimeError('x')] * 40 + [dict(rows=2, ended='0')]
    assert world.go() == '' and world.did.count('start') == 1


def test_the_time_limit_keeps_the_machine(world):
    world.look = [dict(rows=1, ended='')]
    assert 'the time limit' in world.go() and 'stop' not in world.did and 'download' not in world.did


def test_a_download_that_is_not_whole_is_fetched_again(world):
    world.files = [ROWS[:9], ROWS]
    assert world.go() == '' and world.did.count('download') == 2
    world.files, world.did[:] = [ROWS[:9]], []
    assert 'not those on the machine' in world.go() and 'stop' not in world.did


def test_a_command_that_failed_leaves_no_machine_on(world):
    world.look = [dict(rows=0, ended='3')]
    assert "ended with '3'" in world.go() and world.did[-1] == 'stop'


def test_a_machine_that_never_began_is_stopped(world, monkeypatch):
    monkeypatch.setattr(run, 'machine', lambda *a: (_ for _ in ()).throw(RuntimeError('no machine')))
    assert world.go() == 'no machine' and world.did == ['stop']


def test_a_command_that_had_not_begun_is_started_once(world):
    world.look = [dict(rows=0, ended='', none=True), dict(rows=2, ended='0')]
    assert world.go(again=True) == '' and world.did == ['look', 'setup', 'start', 'look', 'download', 'stop']      # the break may have come in the middle of the setup


def test_a_command_that_can_never_be_started_is_given_up(world):
    world.look = [dict(rows=0, ended='', none=True)]
    assert 'nothing has run' in world.go(again=True) and world.clock[0] < 3600 and world.did[-1] == 'stop' and 'download' not in world.did


def test_a_machine_that_is_not_ready_makes_no_folder():
    job = base64.b64encode(json.dumps(dict(name='n', do='start', command=[], people='1-2', env={})).encode()).decode()
    r = subprocess.run([sys.executable, 'tools/colab/on_vm.py'], env=dict(os.environ, JOB=job), capture_output=True, text=True)
    assert r.returncode == 1 and 'not ready' in r.stderr and not os.path.exists('/content/out/n')


def test_rows_that_came_just_before_a_break_are_not_fetched_again(world):
    assert world.go() == ''
    world.did[:] = []
    assert world.go(again=True) == '' and world.did == ['stop'] and open(world.out, 'rb').read() == ROWS


def test_rows_of_a_command_that_failed_are_no_success_after_a_break(world):
    """Found by Codex: the break came after the rows were saved and before the command's own end was looked at, and then the file alone counted as success."""
    world.look = [dict(rows=2, ended='3')]
    first = world.go()
    world.did[:] = []
    assert "ended with '3'" in first and world.go(again=True) == first and world.did == ['stop'] and open(world.out, 'rb').read() == ROWS


@pytest.mark.parametrize('spoil', [lambda out: os.remove(out + '.end'), lambda out: open(out + '.end', 'w').close(), lambda out: open(out, 'ab').write(b'3,1\n')])
def test_rows_that_nobody_can_vouch_for_are_put_aside_and_fetched_again(world, spoil):
    world.go()
    spoil(world.out)
    world.did[:] = []
    assert world.go(again=True) == '' and world.did == ['look', 'download', 'stop'] and open(world.out, 'rb').read() == ROWS
    spoil(world.out)
    world.did[:], world.sessions = [], '[colab] No active sessions found on server.'
    assert 'GONE' in world.go(again=True) and not world.did and not os.path.exists(world.out)
    folder = os.path.dirname(world.out)
    assert sum('.unknown' in f for f in os.listdir(folder)) >= 1            # nothing is deleted


def test_how_the_command_ended_is_on_the_disk_before_its_rows(world, monkeypatch):
    real = run.colab
    monkeypatch.setattr(run, 'colab', lambda *a, **k: (world.did.append(run.ending(world.out)['ended']) if a[0] == 'download' else None, real(*a, **k))[1])
    world.look = [dict(rows=2, ended='7')]
    world.go()
    assert world.did[-3:] == ['7', 'download', 'stop']


def test_a_machine_that_is_gone_is_said_at_once_and_nothing_is_started(world):
    world.sessions = '[colab] No active sessions found on server.'
    assert 'GONE' in world.go(again=True) and not world.did
    world.sessions = RuntimeError('no list')                                # says nothing about the machine: go on looking for it
    assert world.go(again=True) == '' and world.did[0] == 'look'


def test_a_machine_that_cannot_be_stopped_is_reported(world, capsys):
    world.stops = ['no']
    assert world.go() == '' and world.on == ['n-0'] and world.did.count('stop') == 5 and 'STILL ON' in capsys.readouterr().out


def test_the_rows_are_on_the_disk_before_the_machine_is_handed_back(world, monkeypatch):
    monkeypatch.setattr(run.os, 'fsync', lambda f: world.did.append('fsync'))
    world.go()
    assert world.did[-6:] == ['fsync', 'fsync', 'download', 'fsync', 'fsync', 'stop']
