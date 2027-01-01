"""Run an experiment command on a Grok cloud machine and bring its rows back.

    python -m tools.grok.run --name try1 --commit <full sha on GitHub> --people 604000-604009 --out rows.csv \\
        --env ASSISTIVE_FRICTION=true -- -m tools.fair.through_arm --task "sleeve on" --step 0.0025 \\
        --methods "way, by the elbow" --workers {workers} --people {people} --out {out}

As tools/colab/run.py, with one difference: an agent (an AI model) sits between us and the machine. It is told to type three
commands of tools/grok/on_vm.py and nothing else; the job waits on a branch grok-job-<name>, so that nothing is retyped. The rows come back on a branch grok-rows-<name> with the machine, the versions,
the commit and the checksum. This script refuses them if any of these is wrong or if the agent did anything besides the three
commands, and it sends nothing if a file the job needs is not in the commit. Needs grok (2.0 or later), signed in, a plan
with cloud agents and GitHub connected. Start it in a clean checkout whose branch is on GitHub: the agent gets that branch.
"""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
REPO = 'https://github.com/naveenbiitk/assistive-gym-mujoco.git'
GROK = shutil.which('grok') or os.path.expanduser('~/.local/bin/grok')
VERSIONS = 'python 3.11.'                                                 # and the packages of tools/colab/requirements.txt
FULL = 80         # percent of the weekly pool: beyond it nothing is sent, so that paid usage never starts
TELL = """Run a prepared job. Everything it needs is already in this repository and in the scripts: there is nothing to look up, install, write or repair.

You may run ONLY these three commands, in the root of the repository, exactly as they stand:

1. python3 tools/grok/on_vm.py start {name}
2. python3 tools/grok/on_vm.py wait {name}
   It returns after at most 4 minutes. Run it again and again until it prints ENDED. This can take up to {hours:g} hours.
3. python3 tools/grok/on_vm.py push {name}
   Run it also when the job ended with an error code: its log comes back that way.

STRICT RULES. Every command you type is read afterwards, and one that is not on this list makes the whole result worthless.
- No other command, no other tool, no reading or searching of files, no looking at the results.
- Type each command by itself: no loops, no pipes, no scripts around them, nothing in the background.
- Do not write, change, commit or delete anything, and do not open a pull request.
- Do not install anything, and do not run or repair an experiment yourself.
- If a command fails, do not try to fix it: run the push command, then stop.
- Never state a result. End with the last line the push command printed, word for word.
"""


def git(*a, check=True):
    r = subprocess.run(['git', *a], capture_output=True, cwd=ROOT)
    if check and r.returncode:
        sys.exit('git %s: %s' % (a[0], r.stderr.decode()[-1000:]))
    return r.stdout


def order(job):
    """job.json alone, on a branch of its own without history."""
    def write(*a, text):
        return subprocess.run(['git', *a], input=text, capture_output=True, text=True, check=True, cwd=ROOT).stdout.strip()
    blob = write('hash-object', '-w', '--stdin', text=json.dumps(job, indent=1))
    commit = write('commit-tree', write('mktree', text='100644 blob %s\tjob.json\n' % blob), text="Job %s for a Grok cloud machine\n\nSigned: Claude (Anthropic), on Naveen's laptop\n" % job['name'])
    git('push', '-q', 'origin', commit + ':refs/heads/grok-job-' + job['name'])


def grok(*a, limit=180):
    r = subprocess.run([GROK, *a], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=limit, cwd=ROOT)
    if r.returncode:
        raise RuntimeError('grok %s: %s' % (' '.join(a[:2]), (r.stdout + r.stderr)[-2000:]))
    return r.stdout


def say(text):
    print(time.strftime('%H:%M:%S'), text, flush=True)


def fetched(branch):
    """The files of the results branch, or None while it is not there."""
    if not git('ls-remote', 'origin', 'refs/heads/' + branch).strip():
        return None
    git('fetch', '-q', 'origin', 'refs/heads/' + branch)
    return {f: git('show', 'FETCH_HEAD:' + f) for f in git('ls-tree', '--name-only', 'FETCH_HEAD').decode().split()}


def wrong(job, files):
    """Everything about the results that is not as ordered."""
    facts, bad = json.loads(files['about.json']), []
    wanted = dict(line.strip().split('==') for line in open(os.path.join(ROOT, 'tools', 'colab', 'requirements.txt')) if '==' in line)
    for k in ('name', 'commit', 'people', 'env'):
        if facts.get(k) != job[k]:
            bad.append('%s is %r' % (k, facts.get(k)))
    if facts.get('asked') != job['command']:
        bad.append('the command is %r' % facts.get('asked'))
    said = facts.get('versions', '')
    if VERSIONS not in said or any('%s %s' % (p, wanted[p]) not in said for p in ('mujoco', 'numpy', 'scipy')):
        bad.append('versions: ' + said)
    if facts.get('code') != 0:
        bad.append('the command ended with %s: %s' % (facts.get('code'), files.get('log.txt', b'').decode()[-1500:]))
    if facts.get('dirty'):
        bad.append('files were changed on the machine: ' + facts['dirty'][:300])
    if hashlib.sha256(files.get('rows.csv', b'')).hexdigest() != facts.get('rows_sha256'):
        bad.append('the rows are not those the script wrote')
    return bad


def missing(job):
    """What the job needs and the commit does not have: found here, before a machine is started."""
    there = lambda f: not subprocess.run(['git', 'cat-file', '-e', '%s:%s' % (job['commit'], f)], capture_output=True, cwd=ROOT).returncode
    words, bad = job['command'], []
    if words[:1] == ['-m'] and len(words) > 1:
        module = words[1].replace('.', '/')
        if not any(there(module + end) for end in ('.py', '/__main__.py')):
            bad.append(words[1])
    elif not words or not there(words[0]):
        bad.append(words[0] if words else 'a command')
    files = re.findall(r'\b(?:tools|configs|assistive_mujoco|legacy)/[\w./-]+', ' '.join([*words, *job['env'].values()]))
    bad += [f for f in dict.fromkeys(files) if not there(f)]
    if not re.fullmatch(r'\d+-\d+', job['people']):
        bad.append('people as a range, first-last')
    text = ' '.join(words)
    return bad + ['{%s} in the command' % k for k in ('people', 'out') if '{%s}' % k not in text]


def strayed(agent, name):
    """Everything the agent did besides the three commands, from its transcript."""
    allowed = re.compile(r'(cd [\w./-]+ && )?python3 tools/grok/on_vm\.py (start|wait|push) %s' % re.escape(name))
    for _ in range(9):                                                    # the transcript comes a little after the rows
        did = []
        for line in grok('cloud', 'transcript', '--stdout', agent).splitlines():
            try:
                content = json.loads(line).get('message', {}).get('content')
            except (ValueError, AttributeError):
                continue
            did += [x for x in content or [] if isinstance(x, dict) and x.get('type') == 'tool_use'] if isinstance(content, list) else []
        typed = [str(x['input'].get('command', '')).strip() if x['name'] == 'run_terminal_cmd' else x['name'] + ' ' + json.dumps(x['input'])[:200] for x in did]
        if any(re.search(r'on_vm\.py push ', t) for t in typed):
            return [t for t in typed if not allowed.fullmatch(t)], len(typed)
        time.sleep(10)
    return ['its transcript does not show the push command'], len(typed)


def costs(text):
    """Why a job could cost money, from `grok usage --json`; empty when it is safe. Naveen, 2026-12-28: nothing from the credit card."""
    try:
        u = json.loads(text)
        used, paid = float(u['usedPercent']), float(u['payAsYouGo']['usedCents'])
        whole = u['status'] == 'ok' and not u.get('partialFailure')
    except (ValueError, KeyError, TypeError):
        whole = False
    if not whole:
        return 'the usage cannot be read'
    if paid > 0:
        return 'paid usage has begun: %.2f dollars' % (paid / 100)
    if not used < FULL:
        return '%.0f %% of the weekly pool is used and we stop at %d %%; it is new on %s' % (used, FULL, u.get('resetsAt'))
    return ''


def main():
    argv = sys.argv[1:]
    if '--' not in argv:
        sys.exit(__doc__)
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for x in ('name', 'commit', 'people', 'out'):
        a.add_argument('--' + x, required=True)
    a.add_argument('--env', action='append', default=[], metavar='KEY=VALUE')
    a.add_argument('--model', default='composer-2.5', help='the agent only types commands: the cheapest model of the plan')
    a.add_argument('--hours', type=float, default=2)
    a = argparse.Namespace(**vars(a.parse_args(argv[:argv.index('--')])), command=argv[argv.index('--') + 1:])
    if os.path.exists(a.out):
        sys.exit(a.out + ' is there already')
    if not re.fullmatch('[a-z0-9-]+', a.name):
        sys.exit('--name: small letters, digits and - only')
    if len(a.commit) != 40 or not git('branch', '-r', '--contains', a.commit, check=False).strip():
        sys.exit('the commit has to be a full sha that is on GitHub')
    here = git('branch', '--show-current').decode().strip()
    if git('status', '--porcelain').strip() or git('rev-parse', 'HEAD') != git('rev-parse', 'origin/' + here):
        sys.exit('commit and push this checkout first: the agent gets the branch as it is on GitHub')
    job = dict(name=a.name, branch='grok-rows-' + a.name, repo=REPO, commit=a.commit, people=a.people, command=a.command, env=dict(x.split('=', 1) for x in a.env))
    lack = missing(job)
    if lack:
        sys.exit('nothing sent; missing at %s: %s' % (a.commit[:8], ', '.join(lack)))
    if fetched(job['branch']) is not None:
        sys.exit('the branch %s is there already: take another --name' % job['branch'])
    risk = costs(grok('usage', '--json'))
    if risk:
        sys.exit('nothing sent, it could cost money: ' + risk)
    order(job)
    out = grok('cloud', 'send', '--model', a.model, '--format', 'json', '-m', TELL.format(name=a.name, hours=a.hours))
    agent = re.search(r'bc-[0-9A-Za-z-]+', out)
    if not agent:
        sys.exit('no agent: ' + out.strip())
    say('sent: ' + agent[0])
    t, files = time.time(), None
    while files is None and time.time() - t < a.hours * 3600 + 900:
        time.sleep(20)
        files = fetched(job['branch'])
    if files is None:
        sys.exit('no rows after %.1f hours; look with: grok cloud transcript --stdout %s' % ((time.time() - t) / 3600, agent[0]))
    git('push', '-q', 'origin', '--delete', 'grok-job-' + a.name, check=False)      # done with; about.json has all of it
    risk = costs(grok('usage', '--json'))
    say('MONEY: ' + risk if risk else 'nothing paid')
    bad = wrong(job, files)
    other, n = strayed(agent[0], a.name)
    bad += ['the agent also did: ' + x for x in other]
    say('the agent typed %d commands, %d of them not ours' % (n, len(other)))
    keep = a.out if not bad else a.out + '.refused'
    for f, name in (('rows.csv', keep), ('about.json', keep + '.about.json'), ('log.txt', keep + '.log')):
        if f in files:
            open(name, 'wb').write(files[f])
    facts = json.loads(files['about.json'])
    say('%s, %s processors, %s GB, %s workers; %s s; %s' % tuple(facts.get(k) for k in ('processor', 'processors', 'memory_gb', 'workers', 'seconds', 'versions')))
    if bad:
        sys.exit('REFUSED: ' + '; '.join(bad))
    say('%d rows in %s' % (len(list(csv.DictReader(files['rows.csv'].decode().splitlines()))), a.out))


if __name__ == '__main__':
    main()
