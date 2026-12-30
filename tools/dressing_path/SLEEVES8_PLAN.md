# Do the two changes to the one-sleeve script hold for eight kinds of sleeve?

Hub card #345. MuJoCo 4.2.0, simulation. Written after the practice run and before the test; the marks are those of the card, from before the practice.

**Script.** `hand|thread=0.08`: the links keep away from the person (card 342) and the sleeve's opening goes onto the hand first (card 343). Nothing is adjusted to a sleeve, and the robot does not know which one it holds. Compared with `hand|room=0`, neither change.

**Sleeves.** One property changed at a time (`SLEEVES` in `tools/ask_pose/whole.py`): usual (22 cm), narrow and wide (15 %), long (33 cm), slippery (half the friction), rough (1.5 times), stiff (3 times), heavy (2 times). Usual arm and body, five robots, the arm told 2 cm wrong, one limit of 10 N.

**Practice** (409000 to 409159, 20 per sleeve, `results/sleeves8_practice.csv`): 56 % (89) to 86 % (138) of 160, 51 better, 2 worse; long sleeve 8 to 13 of 20.

**Test.** 320 new people (408000 to 408319), each once per way, 40 per sleeve. Good: at least 60 % up the upper arm and never over 10 N. Marks:

1. At least 10 points better.
2. Sign test p < 0.001.
3. Better or equal with each of the eight sleeves.
4. The long sleeve good for at least 50 %.

    python -m tools.tuned_script.run --people 408000-408319 --each --conds sleeves --ways "hand|room=0,hand|thread=0.08" --out test.csv

Signed: Claude (Anthropic), on Naveen's laptop
