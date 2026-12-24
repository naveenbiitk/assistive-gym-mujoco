# Gait belt and ankle towel under the rules of the cloth tasks (card 372)

[RESULTS.md](RESULTS.md) says what came out, [PLAN.md](PLAN.md) what was fixed before the test.

- `belt/`: a Panda with a gripper that wraps puts a belt with handles round a seated person. From dot-tasks PR 94.
- `ankle/`: a Stretch with a thin tray puts a towel under a lifted ankle. From dot-tasks PR 93.
- `test.sh` the one test, `table.py` its numbers, `film_pair.py` the films, `results/` every run.

The two folders use the same file names (`scene.py`, `run.py`), so start each from its own folder. `FINER=2` halves the time step.
