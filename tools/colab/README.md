# Experiments on Google Colab

An extra machine beside the laptop for runs that need only processors. One command makes a Colab machine, puts a pushed commit of this repository on it with the laptop's package versions, runs the experiment there, fetches the rows and stops the machine.

```bash
conda activate ~/research/envs/mj42        # has the colab command, signed in
python -m tools.colab.run --name try1 --high-mem --commit <full sha on GitHub> --people 604000-604009 --out rows.csv \
    --env ASSISTIVE_FRICTION=true --env ASSISTIVE_SIZES=real --env ASSISTIVE_BODY=real \
    -- -m tools.fair.through_arm --task "sleeve on" --step 0.0025 --methods "way, by the elbow" \
       --workers '{workers}' --people '{people}' --out '{out}'
python -m tools.colab.same laptop.csv rows.csv      # are they the same runs?
```

- `{workers}`, `{people}` and `{out}` are filled in on the machine. Any command that takes a range of people and writes one CSV works; its code has to be in the commit.
- **Give every `ASSISTIVE_*` setting with `--env`.** Those of your own shell are not passed on.
- `--high-mem`: 8 processors and 50 GB, about 0.26 compute units an hour. Without it: 2 processors and 12 GB.
- **AMD is the default.** Colab does not let you choose the processor, so the tool looks at the machine it was given, hands back anything that is not AMD and asks again, up to 5 times (`--tries`). After that it goes on with what it has and says so. `--processor ""` takes any.
- The laptop has to stay on and online: it looks every 20 seconds, fetches the rows and stops the machine. If it is killed, look with `colab sessions` and stop with `colab stop -s <name>`.
- Only public code goes to Colab. Never send anything from a `private/` folder, or patient or lab data.

## Several machines at once

**Two processor machines run in parallel: verified on 28 December 2026.** With `--high-mem` that is 16 processors beside the laptop, for about 0.5 units an hour.

- **One experiment on two machines:** add `--machines 2`. The people are divided over the machines and the rows come back in one file. Put `{people}` in the command, or both machines do the same people.
- **Two experiments at once:** start two commands with different `--name` and `--out`.
- **Two is the limit we found:** a third machine was refused, with 200 compute units on the account. Without units it was one. Colab may change this; a refused machine makes the command fail with a message, and the rows of the other machine stay in `<out>.part0` or `<out>.part1`.

The check: 16 known sleeve-on runs (604002-604009, two methods) with `--machines 2` on two AMD EPYC 7B12 machines, 8 runs each at the same time. No errors, and equal in every column to the runs of a single Colab machine (`results/sleeve_on_colab_two_amd.csv`). One of the two was an Intel at first; the tool handed it back and had an AMD 13 seconds later.

## Does it give the laptop's results? (28 December 2026)

Runs the laptop had already made, repeated with the same commit (`502e474e`) and settings, MuJoCo 4.2.0. The rule was committed before any row was seen: no errors, the same contact label, at least 85 % of the runs with the same answer within 10 N and within 15 N.

| Task | Runs | Machine | Errors | Same answer, 10 N | Same answer, 15 N | Good within 10 N, laptop / Colab | Good within 15 N, laptop / Colab | Peak force apart, middle / most |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Sleeve on (job 2055, card 518), people 604000-604009, 5 methods | 50 | 2 processors | 0 | 98 % (49) | 98 % (49) | 33 / 34 | 37 / 36 | 0.18 N / 2.13 N |
| Sleeve off (job 2057, card 522), people 612000-612005, 9 methods | 54 | 8 processors | 0 | 98 % (53) | 98 % (53) | 39 / 38 | 41 / 40 | 0.24 N / 7.64 N |

Both pass. **Colab repeats itself:** 18 of the sleeve-off runs, made again on a new `--high-mem` machine, were equal in every column. 16 of the sleeve-on runs, divided with `--machines 2` over an AMD and an Intel machine with 8 processors, were equal in every column to those of the machine with 2.

Time: sleeve off 20 s a run on 8 processors (the laptop with 8 workers took about 13 s a run over the whole job of 540); sleeve on 45 s a run on 2 processors (the laptop with 8 workers about 4 s). Setup takes about half a minute. Neither kind of processor is shown to be faster: 8 sleeve-on runs took 54, 78 and 192 s on AMD and 163 s on Intel, but of different people, and some people take much longer. The two tests in the table, the repeat and the trials used 0.14 compute units. Rows: `results/`.

**Compare methods within Colab or within the laptop, never across.** Single runs differ between the two, as they do between the laptop and `onboard`. Colab itself gives other processors from time to time (seen: AMD EPYC 7B12, Intel Xeon 2.20 GHz). They gave equal numbers in the few runs above; the tool prints the processor, so look at it if two Colab results do not agree. AMD is the default (Naveen's choice), so that all Colab results come from one kind of processor.

Not checked: bed tasks, bib, finer cloth meshes, training, GPU machines.

Signed: Claude (Anthropic), on Naveen's laptop
