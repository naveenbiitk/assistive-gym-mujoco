# Plan: Baxter pulls both sleeves on to 70 % of the upper arm (card 320)

Written and committed before the test.

**Problem.** The script stops when the benchmark calls the arm dressed; the sleeves then end about half way up (card 318).
**One change.** Each arm stops when its own sleeve is 70 % up the upper arm (`PULL_TO=0.7`, whole ring). On bent elbows the path goes on to 90 % of the upper arm instead of 50 %. Same scene, starts, path to the elbow, grip and 200 steps.

**Practice (people 3000 to 3029, `results/further_practice.csv`):** both sleeves at least 60 % up at the end and the cloth never above 15 N: 70 % (21 of 30) at 90 degrees, 20 % (6) at 105. Stopping at the threshold: 0 and 0.

**Test.** 60 people that no script here has seen, 4030 to 4089, elbows about 90 and 105, both ways of stopping, on the Nano: 240 runs. The cloth's force is read at every physics step (new column `cloth_every_n`), not every 0.1 s. A person without a start counts as a failure.

"Good" = both sleeves at least 60 % up at the end and the cloth never above Baxter's 15 N.

| Mark | Passes when |
|---|---|
| 1 | good for at least 30 of 60 people at 90 degrees |
| 2 | more people good than with the old stop at 90 degrees, p < 0.01 (sign test on the people that differ) |
| 3 | both sleeves on at the end (whole ring) for at most 4 people fewer than with the old stop, at each bend |
| 4 | touches the person or the chair in at most 4 of its 120 runs, never above 20 N |

105 degrees is reported, without a mark for "good": practice says it stays hard. One test, no second try with these people.

Signed: Claude (Anthropic), on Naveen's laptop
