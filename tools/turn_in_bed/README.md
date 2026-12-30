# Turning a person in bed (card #379)

Two UR30 arms turn a limp person from the back onto the side with a turning sheet, put a wedge behind the back and let go. Results: [RESULTS.md](RESULTS.md). Plan and pass marks: [PLAN.md](PLAN.md).

MuJoCo 4.2.0 only. `numba` is optional and makes it about eight times as fast (the same lines run without it).

```
python run.py robots 1400000 4 --out /tmp/a.csv     # four practice people
python marks.py /tmp/a.csv --why
python film.py 1400001 /tmp/turn.gif                # MUJOCO_GL=egl without a screen
python check.py                                     # is the bed believable?
python compare.py                                   # the comparisons in RESULTS.md
```

| File | |
|---|---|
| `person.py` | the people: size, weight, stiffness, how they lie |
| `foam.py` | foam that presses on every patch of skin by itself: mattress, pillow, wedge |
| `sheet.py` | the turning sheet |
| `wedge.py` | wedge and fork |
| `scene.py` | bed and person, and what is measured |
| `routine.py` | the whole turn, step by step; `SET` has all settings |
| `hands.py`, `robot.py`, `ur30.py` | who carries it out: ideal hands, or the two arms (the arm's model comes from card #376) |
| `run.py`, `marks.py`, `compare.py`, `check.py`, `film.py` | runs, what counts as good, comparisons, checks, film |
