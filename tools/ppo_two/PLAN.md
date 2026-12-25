# PPO on the towel, the blanket and the bib: plan of the one test (card 416)

Pushed before the test ran. The row "trial and error (PPO)" of the paper's methods table has a number for the sleeve only (card 400). This fills it for the three tasks with two robots.

**What is tested.** One network per task, trained with PPO on practice people only and chosen on practice people only ([FILES.txt](FILES.txt) has their SHA-256):

| Task | Policy | Training steps | Practice runs good at 10 N, without chance tries |
|---|---|---:|---:|
| Towel (chest, middle, lower legs) | [towel.npz](policies/towel.npz) | 1,164,288 | 33 of 45 (chest 5, middle 14, lower legs 14 of 15) |
| Blanket | [blanket.npz](policies/blanket.npz) | 253,952, from the towel's policy at 1.08 million | 14 of 28, the best of its last three states |
| Bib | [bib.npz](policies/bib.npz) | 198,656 | 0 of 12 |

**On whom.** People 544000 to 544099, never used before by any method, once. The towel has three places on each of them (300 runs), the blanket and the bib one run each.

**Beside.** The same people, one command (`tools.compare.run`), the same senses for all (joints told 2 cm wrong, the cloth's edge seen 1 cm wrong): `script`, and the simple controller of card 414: `follows, looks` for the towel and the blanket, `follows` for the bib.

**Good** is the task's own rule: covered enough, nothing over the face, cloth on the person at most 10 N (also counted at 15 N, from the same runs), robot on the person at most 1 N.

## Marks

1. **It learns:** PPO is good for at least 50 of 100 at 10 N, in each task.
2. **It keeps up:** at 10 N PPO is at most 5 points behind the script, in each task.
3. **It is gentle:** runs over 10 N on the person are at most 5 points more than the script's.

A missed mark is a result and is written down. Nobody of these 100 is run again, whatever comes out. People 500000 to 500299 stay locked.

What I expect from the practice runs: the towel passes mark 1 and misses mark 2 because of the chest, the blanket is close to mark 1, the bib fails.

## How the policies were trained

One cloud computer, 4 cores, no graphics card, 24 and 25 December 2026. 36 trainings were started, most of them stopped early because they did not learn or because I found a fault: 15 for the towel (2.24 million steps, 29,900 practice runs,
11.6 hours), 9 for the blanket (0.84 million, 11,600 runs, 11.5 hours), 12 for the bib (0.81 million, 10,300 runs, 10.4 hours), often two side by side. [recipe.sh](recipe.sh) has the ones that led to the three files.

- **Senses:** the same as the other methods', and as those of the taught network of card 401. The policy never senses the force on the person. *(Corrected after the test. The plan said "never senses a force", but it does feel the pull at its own two hands, as the others do.)*
- **Orders:** seven numbers every 0.1 s: for each hand its speed along the bed, sideways and up, and when to let go. The hands open after 10 orders to let go on end (bib: 5).
- **Reward, in training only:** nearer to the right place, less for pressing over 5 N, for touching the person, the bed or the other robot, and a gain or a loss at the end.
- **Help in training only:** the part that guesses how a run will end (the critic) also got the forces; each step also counted with left and right exchanged; the places and postures that went worst were practised most.
- **Our script was not used** for these three policies. Eight later trainings of the bib began most practice runs part of the way along the script's path; without that help they stayed at 0 % too (5 to 9 % when the script had brought the hands there) and are not tested.

Practice people: 484000 to 497999 for training, 441000 to 441027 and 446000 to 446011 for looking.
