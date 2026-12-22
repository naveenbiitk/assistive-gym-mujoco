# How good must the camera be? The whole curve on 300 new people (card #280)

Written 2026-12-21 before any of these runs. Simulation only. Follow-up of [RESULTS.md](RESULTS.md).

**Before.** One size of error (2 cm) was tested on 300 people. Other sizes were tried on 60 development people only. The margin, aiming 2 cm further out and back, was never tested with an exact arm.

**Runs.** Seeds 191000-191029, never used before, five robots, elbow about 90 and 105 degrees: 300 people. Every person gets all 24 settings:

- all arm points shifted together by 0, 1, 2, 3, 4 or 6 cm: script, script with the margin, learned policy (seed 0, 13 bodies);
- shaking of 1, 2 or 4 cm: script and learned policy.

```bash
python -m tools.arm_error.run --first 191000 --count 5 --levels curve --elbows usual,bent --out curve_191000.csv     # six parts of five seeds
```

**Machine.** The Nano, an ARM computer. Single episodes may differ from the laptop's. All comparisons here are between settings on the Nano, on the same people.

**Bars, dressed within the contact limit, paired sign test on the same people.**

1. The margin may stay on: with an exact arm the script with the margin has at most 10 people of 300 fewer than without.
2. The margin helps the script at 2 cm and at 4 cm (more people, p < 0.01 each).
3. A 2 cm shift costs the policy people (fewer, p < 0.01).

**Reported without a bar.** Both curves, dressed and within the limit; the size at which a third of the error-free successes is lost, with the 5 to 95 % range when the people are drawn again.

Nothing is changed after looking at a part. A part that breaks off is run again from its start.

Signed: Claude (Anthropic), on Naveen's laptop
