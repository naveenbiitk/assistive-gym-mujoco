"""tools/grok/on_vm.py without Grok: a small repository on the disk stands for GitHub, and a git of our own drops connections."""
import csv
import json
import os
import shutil
import stat
import subprocess
import sys
import time

import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GIT = shutil.which('git')
DROPS = '''#!/bin/bash
# the first N calls of each command that needs the network fail, as on 1 January 2027
case " $* " in *" clone "*) k=clone;; *" checkout "*) k=checkout;; *" push "*) k=push;; *" refs/heads/grok-job-"*) k=job;; *) exec {git} "$@";; esac
n=$(cat {count}/$k 2>/dev/null || echo 0); echo $((n+1)) > {count}/$k
d=DROP_$k; [ $n -lt ${{!d:-${{DROP:-0}}}} ] && {{ echo "fatal: unable to access: gnutls_handshake() failed" >&2; exit 128; }}
exec {git} "$@"
'''


def git(*a, cwd):
    return subprocess.run([GIT, '-c', 'user.name=t', '-c', 'user.email=t@localhost', *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def machine(tmp_path):
    """on(what, drop) runs one of the agent's commands; on.hub is 'GitHub', on.calls how often each command was tried."""
    src, hub, count, tools = tmp_path / 'src', tmp_path / 'hub.git', tmp_path / 'count', tmp_path / 'bin'
    for d in (src / 'tools' / 'grok', src / 'tools' / 'colab', count, tools, tmp_path / 'work' / 'env' / 'bin'):
        d.mkdir(parents=True)
    with open(os.path.join(HERE, 'tools', 'grok', 'on_vm.py')) as f:
        (src / 'tools' / 'grok' / 'on_vm.py').write_text(f.read().replace('pause=15', 'pause=.05'))
    (src / 'tools' / 'colab' / 'requirements.txt').write_text('')
    (src / 'rows.py').write_text('import sys\nopen(sys.argv[1], "w").write("person,good\\n1,1\\n")\n')
    git('init', '-q', cwd=src), git('checkout', '-q', '-b', 'b', cwd=src), git('add', '-A', cwd=src), git('commit', '-q', '-m', 'x', cwd=src)
    commit = git('rev-parse', 'HEAD', cwd=src)
    git('clone', '-q', '--bare', str(src), str(hub), cwd=tmp_path)
    git('config', 'uploadpack.allowFilter', 'true', cwd=hub), git('config', 'uploadpack.allowAnySHA1InWant', 'true', cwd=hub)
    job = dict(name='n', branch='grok-rows-n', repo='file://%s' % hub, commit=commit, people='1-1', command=['rows.py', '{out}', '{people}'], env={})
    git('checkout', '-q', '--orphan', 'j', cwd=src), git('rm', '-rqf', '.', cwd=src)
    (src / 'job.json').write_text(json.dumps(job))
    git('add', '-A', cwd=src), git('commit', '-q', '-m', 'j', cwd=src), git('push', '-q', str(hub), 'j:refs/heads/grok-job-n', cwd=src)
    git('clone', '-q', '-b', 'b', 'file://%s' % hub, str(tmp_path / 'agent'), cwd=tmp_path)
    for path, text in ((tools / 'git', DROPS.format(git=GIT, count=count)), (tools / 'uv', '#!/bin/bash\nexit 0\n'), (tmp_path / 'work' / 'env' / 'bin' / 'python', '#!/bin/bash\nexec %s "$@"\n' % sys.executable)):
        path.write_text(text)
        path.chmod(path.stat().st_mode | stat.S_IXUSR)

    def on(what, drop=0, **only):
        return subprocess.run([sys.executable, 'tools/grok/on_vm.py', what, 'n'], cwd=tmp_path / 'agent', capture_output=True, text=True, env=dict(os.environ, GROK_WORK=str(tmp_path / 'work'), DROP=str(drop), **{'DROP_' + k: str(n) for k, n in only.items()}, PATH='%s:%s' % (tools, os.environ['PATH'])))
    on.hub, on.work, on.calls = hub, tmp_path / 'work', lambda k: int((count / k).read_text()) if (count / k).exists() else 0
    return on


def came(on):
    """The facts on the results branch, or None."""
    there = git('branch', '--list', 'grok-rows-n', cwd=on.hub)
    return json.loads(git('show', 'grok-rows-n:about.json', cwd=on.hub)) if there else None


@pytest.mark.parametrize('drop', (0, 3))
def test_a_dropped_connection_costs_nothing(machine, drop):
    """Every command that needs the network fails ``drop`` times: the rows come all the same."""
    assert machine('start', drop).returncode == 0
    w = machine('wait', drop)
    assert 'ENDED with code 0, 1 rows' in w.stdout, w.stdout + w.stderr + (machine.work / 'out' / 'n' / 'log.txt').read_text()
    p = machine('push', drop)
    assert p.returncode == 0 and 'PUSHED' in p.stdout, p.stdout + p.stderr
    facts = came(machine)
    assert facts['code'] == 0 and facts['dirty'] == '' and facts['asked'] == ['rows.py', '{out}', '{people}']
    assert list(csv.DictReader(git('show', 'grok-rows-n:rows.csv', cwd=machine.hub).splitlines())) == [dict(person='1', good='1')]
    assert [machine.calls(k) for k in ('job', 'clone', 'checkout', 'push')] == [drop + 1] * 4          # the job is fetched by 'start' alone


def test_a_connection_that_stays_away_ends_and_says_that_nothing_was_computed(machine):
    """The facts name no command: by that cloud_queue.py knows that the share can be sent again."""
    assert machine('start', checkout=99).returncode == 0
    assert 'ENDED with code 1, 0 rows' in machine('wait').stdout
    assert 'PUSHED' in machine('push').stdout
    facts = came(machine)
    assert facts['code'] == 1 and facts.get('asked') is None and facts['rows_sha256'] == ''
    assert 'FAILED: git checkout' in git('show', 'grok-rows-n:log.txt', cwd=machine.hub) and machine.calls('checkout') == 8


def test_the_same_job_is_not_started_twice(machine):
    assert machine('start').returncode == 0
    assert 'started here already' in machine('start').stderr
