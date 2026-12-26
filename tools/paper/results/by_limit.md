# Success against the force limit, from stored rows

A run counts at a limit of x N when the task is done and nothing ever pressed the person harder than x. The marks of all these tests were fixed for 10 N (some also for 15 N). The other limits were looked at afterwards, and every script and the simple controller were tuned for 10 N: our sleeve scripts wait when the cloth presses with 8 N. So a curve says what these controllers do, not what the best controller for 5 N would do.

Percent of runs done with at most that force; in brackets the runs at 10 N. "Middle": the middle case of the largest force among the runs that were done.

## Sleeve on, usual body, with the simple controller

Practice, 200 used people, 0.005 s; our script is `way`, two changes before the plan's.

| | 5 N | 7.5 N | 10 N | 12.5 N | 15 N | 20 N | no limit | middle |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| our script | 66 | 77 | 90 (181) | 90 | 90 | 90 | 92 | 2.7 N |
| PPO | 72 | 84 | 88 (177) | 91 | 91 | 91 | 92 | 2.2 N |
| simple controller | 54 | 71 | 76 (152) | 80 | 82 | 84 | 86 | 3.8 N |
| our oldest script | 47 | 60 | 72 (144) | 72 | 72 | 73 | 74 | 3.8 N |

| our script against, points | 5 N | 10 N | 15 N | no limit |
|---|---:|---:|---:|---:|
| PPO | -6.0 (-12.3 to +0.3) | +2.0 (-1.4 to +5.4) | -0.5 (-4.0 to +3.0) | +0.0 (-3.7 to +3.7) |
| simple controller | +12.0 (+5.1 to +18.9) | +14.5 (+9.2 to +19.8) | +8.5 (+4.2 to +12.8) | +6.0 (+1.7 to +10.3) |
| our oldest script | +19.0 (+12.0 to +26.0) | +18.5 (+12.9 to +24.1) | +18.0 (+12.5 to +23.5) | +18.0 (+12.3 to +23.7) |

## Sleeve on, usual body, dry skin

Test, 300 new people, 0.005 s.

| | 5 N | 7.5 N | 10 N | 12.5 N | 15 N | 20 N | no limit | middle |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| our script | 79 | 88 | 93 (280) | 94 | 95 | 95 | 95 | 2.3 N |
| our script before the elbow choice | 72 | 79 | 94 (283) | 94 | 95 | 95 | 96 | 2.6 N |
| PPO | 75 | 89 | 94 (282) | 95 | 95 | 95 | 96 | 2.4 N |

| our script against, points | 5 N | 10 N | 15 N | no limit |
|---|---:|---:|---:|---:|
| our script before the elbow choice | +7.3 (+3.7 to +10.9) | -1.0 (-2.7 to +0.7) | -0.3 (-2.1 to +1.4) | -0.7 (-2.3 to +0.9) |
| PPO | +3.7 (-1.2 to +8.5) | -0.7 (-3.6 to +2.3) | +0.0 (-2.6 to +2.6) | -0.7 (-3.1 to +1.8) |

## Sleeve on, usual body, moist skin

Test, the same 300 people, 0.005 s.

| | 5 N | 7.5 N | 10 N | 12.5 N | 15 N | 20 N | no limit | middle |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| our script | 46 | 60 | 88 (265) | 89 | 89 | 89 | 89 | 4.9 N |
| our script before the elbow choice | 34 | 48 | 62 (186) | 63 | 63 | 63 | 63 | 4.8 N |
| PPO | 34 | 56 | 73 (218) | 80 | 82 | 83 | 83 | 5.9 N |

| our script against, points | 5 N | 10 N | 15 N | no limit |
|---|---:|---:|---:|---:|
| our script before the elbow choice | +11.3 (+6.5 to +16.1) | +26.3 (+21.3 to +31.4) | +25.7 (+20.6 to +30.7) | +26.0 (+20.9 to +31.1) |
| PPO | +11.7 (+5.2 to +18.1) | +15.7 (+10.1 to +21.3) | +6.3 (+1.6 to +11.0) | +6.0 (+1.4 to +10.6) |

## Sleeve on, real US sizes, dry skin

Test, the same 300 people, 0.005 s, repaired body.

| | 5 N | 7.5 N | 10 N | 12.5 N | 15 N | 20 N | no limit | middle |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| our script | 36 | 53 | 80 (239) | 84 | 87 | 88 | 88 | 6.1 N |
| our script before the elbow choice | 28 | 42 | 67 (202) | 75 | 78 | 79 | 79 | 7.0 N |
| PPO | 50 | 70 | 88 (265) | 92 | 93 | 94 | 94 | 4.7 N |

| our script against, points | 5 N | 10 N | 15 N | no limit |
|---|---:|---:|---:|---:|
| our script before the elbow choice | +8.0 (+4.2 to +11.8) | +12.3 (+8.0 to +16.7) | +9.0 (+5.0 to +13.0) | +9.0 (+5.2 to +12.8) |
| PPO | -14.7 (-20.7 to -8.6) | -8.7 (-14.0 to -3.4) | -6.0 (-10.2 to -1.8) | -6.3 (-10.2 to -2.4) |

## Sleeve off, usual body

Test, 577 new people, 0.01 s; the simple controller before its last search.

| | 5 N | 7.5 N | 10 N | 12.5 N | 15 N | 20 N | no limit | middle |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| our script | 71 | 84 | 93 (537) | 96 | 97 | 98 | 98 | 2.5 N |
| PPO | 49 | 70 | 92 (531) | 96 | 97 | 97 | 97 | 5.0 N |
| simple controller | 3 | 20 | 58 (334) | 81 | 94 | 98 | 98 | 9.6 N |
| our script without the slow-down rule | 67 | 80 | 88 (508) | 91 | 93 | 94 | 98 | 2.6 N |

| our script against, points | 5 N | 10 N | 15 N | no limit |
|---|---:|---:|---:|---:|
| PPO | +22.0 (+17.6 to +26.4) | +1.0 (-1.7 to +3.8) | -0.2 (-1.8 to +1.5) | +0.5 (-0.9 to +1.9) |
| simple controller | +68.1 (+64.3 to +71.9) | +35.2 (+30.8 to +39.6) | +2.9 (+0.9 to +4.9) | +0.2 (-1.1 to +1.4) |
| our script without the slow-down rule | +4.0 (+2.4 to +5.6) | +5.0 (+3.2 to +6.9) | +4.5 (+2.8 to +6.2) | -0.2 (-0.5 to +0.2) |

## Sleeve off, usual body, simple controller after its last search

Practice, 190 used people, 0.01 s.

| | 5 N | 7.5 N | 10 N | 12.5 N | 15 N | 20 N | no limit | middle |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| our script | 64 | 72 | 87 (165) | 89 | 91 | 92 | 93 | 2.5 N |
| PPO | 45 | 63 | 84 (160) | 93 | 93 | 96 | 96 | 5.4 N |
| simple controller | 3 | 12 | 52 (99) | 84 | 96 | 97 | 97 | 9.7 N |

| our script against, points | 5 N | 10 N | 15 N | no limit |
|---|---:|---:|---:|---:|
| PPO | +18.9 (+11.0 to +26.9) | +2.6 (-3.3 to +8.6) | -2.6 (-7.8 to +2.5) | -3.2 (-7.3 to +1.0) |
| simple controller | +61.1 (+53.9 to +68.2) | +34.7 (+26.5 to +43.0) | -5.3 (-9.6 to -0.9) | -4.2 (-7.4 to -1.0) |

## Sleeve off, usual body, three copying networks

Test, 285 new people, 0.005 s; the copies with the hand that stopped too early.

| | 5 N | 7.5 N | 10 N | 12.5 N | 15 N | 20 N | no limit | middle |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| our script | 65 | 77 | 90 (256) | 91 | 93 | 94 | 95 | 2.7 N |
| PPO | 35 | 59 | 91 (258) | 95 | 96 | 98 | 98 | 6.3 N |
| copying, training 1 | 39 | 63 | 78 (222) | 82 | 84 | 85 | 86 | 5.5 N |
| copying, training 2 | 45 | 68 | 81 (231) | 84 | 86 | 87 | 87 | 5.0 N |
| copying, training 3 | 39 | 61 | 71 (203) | 74 | 75 | 82 | 83 | 5.4 N |

| our script against, points | 5 N | 10 N | 15 N | no limit |
|---|---:|---:|---:|---:|
| PPO | +29.5 (+22.9 to +36.1) | -0.7 (-5.3 to +3.9) | -3.2 (-6.3 to -0.0) | -3.2 (-5.6 to -0.7) |
| copying, training 1 | +26.0 (+19.4 to +32.5) | +11.9 (+6.5 to +17.4) | +9.8 (+5.0 to +14.7) | +8.8 (+4.3 to +13.3) |
| copying, training 2 | +20.0 (+13.6 to +26.4) | +8.8 (+3.7 to +13.9) | +7.0 (+2.6 to +11.4) | +7.7 (+3.3 to +12.1) |
| copying, training 3 | +26.0 (+19.2 to +32.7) | +18.6 (+12.5 to +24.6) | +18.2 (+12.5 to +23.9) | +11.9 (+7.2 to +16.7) |

## Sleeve off, real US sizes

Test, 282 new people, 0.005 s, repaired body.

| | 5 N | 7.5 N | 10 N | 12.5 N | 15 N | 20 N | no limit | middle |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| our script | 30 | 54 | 74 (208) | 85 | 93 | 98 | 99 | 7.0 N |
| PPO, training 1 | 14 | 63 | 80 (226) | 91 | 96 | 97 | 97 | 6.6 N |
| PPO, training 2 | 20 | 60 | 79 (223) | 89 | 91 | 92 | 93 | 6.7 N |
| PPO, training 3 | 15 | 35 | 60 (170) | 74 | 82 | 88 | 88 | 8.4 N |

| our script against, points | 5 N | 10 N | 15 N | no limit |
|---|---:|---:|---:|---:|
| PPO, training 1 | +16.7 (+10.8 to +22.5) | -6.4 (-13.0 to +0.3) | -2.5 (-6.1 to +1.1) | +1.8 (-0.3 to +3.9) |
| PPO, training 2 | +10.3 (+4.1 to +16.5) | -5.3 (-11.5 to +0.8) | +1.8 (-2.6 to +6.1) | +6.4 (+3.2 to +9.6) |
| PPO, training 3 | +15.6 (+9.4 to +21.8) | +13.5 (+5.8 to +21.1) | +11.0 (+5.7 to +16.3) | +10.6 (+6.8 to +14.5) |

## Bib, usual body

Practice, 200 used people.

| | 5 N | 7.5 N | 10 N | 12.5 N | 15 N | 20 N | no limit | middle |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| our script | 100 | 100 | 100 (200) | 100 | 100 | 100 | 100 | 2.9 N |
| simple controller | 100 | 100 | 100 (200) | 100 | 100 | 100 | 100 | 3.2 N |

| our script against, points | 5 N | 10 N | 15 N | no limit |
|---|---:|---:|---:|---:|
| simple controller | +0.0 (+0.0 to +0.0) | +0.0 (+0.0 to +0.0) | +0.0 (+0.0 to +0.0) | +0.0 (+0.0 to +0.0) |

## Blanket, usual body

Practice, 200 used people.

| | 5 N | 7.5 N | 10 N | 12.5 N | 15 N | 20 N | no limit | middle |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| our script | 0 | 44 | 95 (190) | 98 | 98 | 98 | 98 | 7.7 N |
| simple controller | 0 | 38 | 94 (188) | 97 | 97 | 98 | 98 | 7.7 N |

| our script against, points | 5 N | 10 N | 15 N | no limit |
|---|---:|---:|---:|---:|
| simple controller | +0.0 (+0.0 to +0.0) | +1.0 (-2.7 to +4.7) | +1.0 (-1.4 to +3.4) | +0.5 (-1.7 to +2.7) |

## Towel, usual body

Practice, 200 used people, three places each (600 runs).

| | 5 N | 7.5 N | 10 N | 12.5 N | 15 N | 20 N | no limit | middle |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| our script | 44 | 85 | 97 (581) | 98 | 98 | 99 | 99 | 5.2 N |
| simple controller | 56 | 94 | 95 (570) | 96 | 96 | 96 | 96 | 4.7 N |

| our script against, points | 5 N | 10 N | 15 N | no limit |
|---|---:|---:|---:|---:|
| simple controller | -12.0 (-16.2 to -7.8) | +1.8 (-0.2 to +3.9) | +2.3 (+0.6 to +4.0) | +2.2 (+0.6 to +3.7) |
