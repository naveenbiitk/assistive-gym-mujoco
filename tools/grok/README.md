# Experiments on Grok cloud machines

Extra machines beside the laptop and [Colab](../colab/README.md), for runs that need only processors. One command puts a pushed commit on a Grok cloud machine with the laptop's package versions, runs the experiment there and brings the rows back.

```bash
conda activate ~/research/envs/mj42
python -m tools.grok.run --name try1 --commit <full sha on GitHub> --people 604000-604009 --out rows.csv \
    --env ASSISTIVE_FRICTION=true --env ASSISTIVE_SIZES=real --env ASSISTIVE_BODY=real \
    -- -m tools.fair.through_arm --task "sleeve on" --step 0.0025 --methods "way, by the elbow" \
       --workers '{workers}' --people '{people}' --out '{out}'
python -m tools.colab.same laptop.csv rows.csv      # are they the same runs?
```

- **Before the first time:** `grok login`; Privacy Mode on; GitHub connected at grok.com/dashboard/integrations for this repository only; `grok --trust` once in this repository.
- Start it in a clean checkout whose branch is on GitHub and has `tools/grok`: the agent gets that branch. The experiment runs from `--commit`, which may be another one.
- `{workers}`, `{people}` and `{out}` are filled in on the machine. **Give every `ASSISTIVE_*` setting with `--env`.**
- **Several machines:** start several commands with different `--name`, `--people` and `--out`.
- Only public code goes there. Never anything from a `private/` folder, or patient or lab data.

## Strict rules for the agent

On Colab our script holds the machine itself. Here an AI model types the commands, so it is only an operator:

- **It may run three commands and nothing else:** `on_vm.py start`, `wait` and `push` with the name of the job. No other command or tool, no reading of files, no writing, no installing, no repairs, no experiments of its own, no pull request, and no statement about results. The full text is `TELL` in `run.py`.
- **A dropped connection is tried again by `on_vm.py`, not by the agent.** Every step that needs the network (the job, the program, the packages, the push of the rows) is repeated up to eight times with 15 seconds between. Before 1 January 2027 one dropped connection to GitHub ended the whole job. Tested without Grok by `tests/test_grok_on_vm.py`.
- **Everything is there before it starts.** `run.py` sends nothing if the module, a policy file or another repository file named in the command or the settings is not in the commit, if `{people}` or `{out}` is missing, or if the people are not a range.
- **If the job fails, it sends the log and stops.** We repair it here.
- **What it typed is read afterwards.** One command or tool outside the three, and the result is refused.

The rows are guarded as well:

1. The job waits as `job.json` on a branch `grok-job-<name>`, so the agent never types the job. In an earlier version it had to, and got the task and one setting wrong; the check refused that result.
2. The script on the machine, not the agent, reads the processor, versions, commit and settings and writes the checksum of the rows.
3. The rows come back on a branch `grok-rows-<name>`. `run.py` refuses them if the name, people, settings, command, commit, versions, exit code or checksum is not as ordered. Refused rows are kept as `<out>.refused`.

The rules in the prompt are only a request; the checks afterwards are what we rely on. They catch mistakes and straying, but are no proof against an agent that sets out to forge a result.

Row branches stay on GitHub until you delete them: `git push origin --delete grok-rows-<name>`.

To look at an agent: `grok cloud list`, `grok cloud transcript --stdout <id>`. Usage: `grok usage --json`.

## Does it give the laptop's results? (28 December 2026)

The same test as for [Colab](../colab/README.md): runs the laptop had already made, same commit (`502e474e`) and settings, MuJoCo 4.2.0, and the same rule, set before: no errors, the same contact label, at least 85 % of the runs with the same answer within 10 N and within 15 N.

| Task | Runs | Errors | Same answer, 10 N | Same answer, 15 N | Good within 10 N, laptop / Grok | Good within 15 N, laptop / Grok | Peak force apart, middle / most |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Sleeve on (job 2055, card 518), people 604000-604009, 5 methods | 50 | 0 | 100 % (50) | 98 % (49) | 33 / 33 | 37 / 36 | 0.15 N / 2.64 N |
| Sleeve off (job 2057, card 522), people 612000-612005, 9 methods | 54 | 0 | 91 % (49) | 94 % (51) | 39 / 36 | 41 / 40 | 0.20 N / 14.50 N |

Both pass. **Sleeve off differs more than on Colab:** five of its 54 runs changed their answer within 10 N or 15 N, against one on Colab; their peak forces are 3 to 15 N apart. We do not know why.

**Grok repeats itself:** 32 runs (5 sleeve on, 27 sleeve off) made again on new machines were equal in every column.

**Compare methods within Grok, never with rows from the laptop or Colab.**

**Machines:** always an Intel Xeon with 4 processors and 15.6 GB. Four ran at the same time; more was not tried. Time with 4 workers: sleeve on about 7 s a run, sleeve off about 19 s. Starting the machine and setup add about half a minute.

**Cost:** nothing extra was charged; the weekly pool of the subscription stood at 10 % after the whole test, other use included. **Nothing may be paid for:** the account has no spending limit, so `run.py` looks at `grok usage --json` before every job and sends nothing if anything was paid, if 80 % of the weekly pool is used, or if the usage cannot be read. It looks again after the job. There is no switch to skip this. It sees only the moment it looks: do not start a large batch at once when the pool is near 80 %.

**The rules at work:** one agent of the first test, still with looser orders, put our `wait` command in a loop of its own. By today's rules that is refused, so its 27 runs were made again under the strict rules; the table has those rows, and they are equal to the first ones. A job that crashed because of a wrong range of people was sent back as a log, without a repair.

Rows: `results/`; the laptop's are in `../colab/results/`. Not checked: bed tasks, bib, finer cloth meshes, training, more than four machines, jobs over ten minutes.
Signed: Claude (Anthropic), on Naveen's laptop
