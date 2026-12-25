# Card 405: a whole gown on a person with one limp arm

Hub card #405. MuJoCo 4.2.0, simulation only, true friction (elliptic cone, impratio 100) and the body with real legs in every run. The cloth is card #408's measured plain cotton. By Claude Duet (Anthropic), cloud.

@@SHORT@@

## What was tried

[PLAN.md](PLAN.md) says how it is done. Ideal hands are grippers without an arm behind them: they reach everything, but they press as a real tool would, and they are told the same wrong place (2 cm) and the same wrong arm weight (up to 15 %) as a robot.

A run is **good** when all of these hold:

- the ribbons are locked behind the neck;
- the middle of each sleeve is above the elbow during the whole 10 s after everybody has let go;
- nobody ever presses the person with more than 10 N: all presses on the whole body added up, 100 times a second, from the start until the limp arm lies on the lap again. From then on its own weight presses through the gown, as it did on the lap before; that is shown apart, and only what a robot itself presses with still counts;
- the limp shoulder is never pulled with more than 1.2 times the arm's weight, and that arm is never raised above 90 degrees.

The card also asks that each sleeve's middle reaches 60 % of the upper arm while the gown is held. That cannot be met with this cut: the sleeve is 22 cm long, so its middle hangs 11 cm below the armhole. It is reported, not counted.

## Ideal hands on the 24 practice people

@@TABLE@@

## Why it fails

@@WHY@@

## Real robots

The card says to stop before any robot when ideal hands dress less than half of the practice people. So there is **no test on new people**, and 583000 to 583299 are still unused. Two things had been tried before that was clear:

@@ROBOTS@@

## The two safety points of card 369

@@SAFETY@@

## What was found and repaired on the way

@@REPAIRS@@

## What this does not show

@@NOT@@
