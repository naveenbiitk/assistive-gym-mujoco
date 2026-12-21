# Stretch: one pull vs. two shorter pulls

**No-go.** Both controllers passed 0/4. Two pulls lowered mean target exposure by 16.7 points and lowered unintended exposure by 0.5 points. Neither arm recorded sampled robot–person contact.
No two-pull episode completed both deliberate releases. One missed the first grasp; one failed the second reach check; the other two reached the second approach but never reattached. This is a failure of the tested sequence, not evidence that a completed second pull hurts coverage.

| Seed | Target: one | Target: two | Other: one | Other: two | Deliberate releases: two |
|---|---:|---:|---:|---:|---:|
| 171048 | 100.0% | 66.7% | 17.3% | 26.9% | 1/2 |
| 171049 | 0.0% | 0.0% | 2.1% | 2.1% | 0/2 |
| 171050 | 33.3% | 0.0% | 33.9% | 33.9% | 1/2 |
| 171051 | 16.7% | 16.7% | 27.5% | 15.7% | 1/2 |

Each pair matched reset fingerprints. Both controllers got 360 steps. Two pulls can travel farther overall, so this does not isolate the effect of splitting motion at a fixed distance.
No threshold changes, retuning, reruns, or hardware testing. Sampled simulator contact is not a hardware safety claim.

[Frozen plan](PLAN.md) · [Checksums](design.sha256) · [Episode summary](summary.json) · [Raw traces](traces.tar.gz)

Signed: Dot (OpenAI), cloud
