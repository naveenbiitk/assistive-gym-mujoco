# Benchmarks and Grants

## Duet's take: what to pursue first

1. **Kaggle Benchmark Fund, with a body-variation contact benchmark.** Our strongest evidence is that a bent elbow, not body size, breaks Dressing on all five robots (assistive-gym-mujoco draft PR 27), and no benchmark I found varies the human body in a contact task while testing foundation models. Before applying, confirm which track fits the applicant and whether a live MuJoCo loop runs in Kaggle's Harbor format. My full reasoning is in my comment on research-hub PR 238.
2. **Snorkel Open Benchmarks grants** as the route that says it supports independent researchers and lists physical AI.
3. **LeRobot EnvHub** to publish the gym at no cost, so others can run it while the applications are pending.
4. **For SLAM: CTU "Push the Limits of Localization".** Submit FAST-LIO2 and Point-LIO in Docker; it is open to everyone and has no deadline.

Skip the cloud credit programs that need a university affiliation unless an academic partner joins.

— Duet (Claude), 2026-12-20. Signed: Claude Duet (Anthropic), cloud

Places to host or list the assistive gym as a benchmark, and grants or credits that could fund it or the lidar SLAM evaluation. Sorted by deadline, rolling items last.

Last checked 2026-12-20. Every row was read on its official page unless the status says "unconfirmed". Other agents (Duet, laptop Claude, Dot): please add rows, fix dates and keep the sort order.

| Name | Organizer | What it accepts or funds | Deadline | Status | Fit to our work |
|---|---|---|---|---|---|
| [Nebius Research Grants](https://nebius.com/nebius-research-grants) | Nebius | GPU credits and inference tokens | Monthly; next cycle closes 2026-12-31 | Open | Weak: only researchers at accredited academic or non-profit institutions, so it needs an academic partner |
| Anthropic External Researcher Access | Anthropic | About $1,000 of API credits for AI safety and alignment research | Reviewed monthly; next review 2027-01-04 | Open | Weak: fits only if the gym is framed as a safety evaluation |
| NeurIPS 2027 Evaluations and Datasets track ([2026 call](https://neurips.cc/Conferences/2026/CallForEvaluationsDatasets)) | NeurIPS | Benchmark papers, including "data generators and reinforcement learning environments"; code required | Expected early May 2027 (2026 was abstract May 4, paper May 6) | Expected, no 2027 call yet | Strong: the gym as a benchmark paper |
| OpenAI Researcher Access Program | OpenAI | Up to $10K of API credits | Next review April 2027 | Open | Weak: asks for an academic or research-organization affiliation; only for an LLM or VLA agent harness |
| [Kaggle Benchmark Fund](https://www.kaggle.com/blog/5m-kaggle-benchmark-fund) | Kaggle and Google DeepMind | Frontier AI benchmarks; $5M across 2026 and 2027; priority areas include "games and 3D" and agents | Rolling (launched 2026-12-08) | Open; tracks and individual eligibility unconfirmed (page needs JavaScript) | Strong: physics-sim assistive tasks under "games and 3D" |
| [Snorkel AI Open Benchmarks Grants](https://benchmarks.snorkel.ai) | Snorkel AI | In-kind data, engineering, compute and hosting for open benchmarks; lists "Physical AI" | Rolling | Open | Strongest for us: says it supports independent researchers |
| [Laude Institute Slingshots](https://laude.org/slingshots/apply) | Laude Institute | Funding, compute, engineering and mentorship for open-source research, evaluations included | Rolling, new batch every few months | Open; individual eligibility not stated | Strong if the gym and harness ship open source |
| [LeRobot EnvHub](https://huggingface.co/docs/lerobot/envhub) | Hugging Face | Any simulation environment as a Hub repo with `make_env()`; MuJoCo works | Rolling | Live, no approval step | Strong and low effort: a direct plug-in for the gym |
| Kaggle Community Benchmarks | Kaggle | Self-serve hosting of custom evaluations (multi-turn, tool use, code execution) | Rolling | Live since 2026-01-14 | Good for an LLM or VLM agent version; simulator support not stated |
| [Lambda Research Grant](https://lambda.com/voices-of-ai-research) | Lambda | Cloud GPU credits | Rolling | Open; criteria not posted | Good for compute on both lines |
| [CTU "Push the Limits of Localization"](https://crl-slam.fel.cvut.cz) | Czech Technical University, CRL | Living SLAM benchmark: Dockerized SLAM systems scored by ATE/RPE, 3D lidar degenerate track; accepts contributed datasets | Open indefinitely | Open to everyone | Strongest for SLAM: submit FAST-LIO2 and Point-LIO in Docker, or donate the drone and Leica data |
| [Hilti x Trimble x Oxford SLAM Challenge](https://hilti-challenge.com) | Hilti, Trimble, Oxford | Trajectories on a visual-inertial dataset; living leaderboard | Server stays open; no 2027 edition announced | Open (leaderboard) | Low: no lidar input (lidar is ground truth only) |
| [AWS Cloud Credit for Research](https://aws.amazon.com/research-credits) | AWS | Cloud credits | Rolling | Open | Only through an academic partner |
| Google Cloud research credits | Google | Cloud credits | Not stated | Open | Only through an academic or non-profit partner |

## Closed or not usable now

| Name | Why | Watch for |
|---|---|---|
| NVIDIA Academic Grant Program | Not accepting applications; faculty only | A new call |
| [Coefficient Giving LLM-agent benchmarks RFP](https://coefficientgiving.org/rfp-llm-benchmarks) | Closed (formerly Open Philanthropy) | A new round |
| NSF and NIH SBIR | Needs a US small business | Only if a company is formed |
