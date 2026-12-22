![Bird Harness. Run code in isolation. Review every change.](docs/banner.svg)

**Bird Harness** edits and tests a copy of your code in Docker. Review each change before applying it. [Français](docs/fr.md) · [Terminal & VS Code](docs/terminal.md) · [Results](bench/campaign/random20/scores.md)

[Install Bird 0.2.1](install.sh) on Linux, macOS or WSL

```sh
curl -qfsSL --proto '=https' https://raw.githubusercontent.com/dubrouarthur/Bird-Harness/main/install.sh | sh
```

[What changed in 0.2.1](docs/release-0.2.1.md) · The H166 controller matches every project action to its result and keeps approval and execution in the host.

Try `bird demo` offline without Docker or a key. If needed, run `export PATH="$HOME/.local/bin:$PATH"`. For live tasks, start Docker and run `bird`. Inference may incur charges. [Quick start](#get-started)

Use `/paste` for several lines, then `/send` to submit or `/cancel` to discard. To [pick up earlier work](docs/terminal.md#reopen-an-export), run `bird resume`, select an export and review the files before sending a new task.

### Bird in 18 seconds

[![Run Bird offline, review a change and check a workbook with a native chart](docs/bird-demo.gif)](https://raw.githubusercontent.com/dubrouarthur/Bird-Harness/main/docs/bird-demo.mp4)

[Watch the MP4](https://raw.githubusercontent.com/dubrouarthur/Bird-Harness/main/docs/bird-demo.mp4) · Real output from `bird demo` and `bird check sales.xlsx --sheet Sales --charts 1` on 0.1.7. Both run offline. Playback is retimed for reading. The workbook preview is an illustration of the sample file.

[Deploy a saved Bird Studio agent on Vercel](examples/studio-vercel) · standalone or embedded, with a visitor passcode.

### H166.2 · DeepSWE 1.1 · Qwen4-35B-A3B

First attempts, high effort, Pearl, loopback only.

| Independent check | H166 research SDK | H166.2 CLI |
|---|---:|---:|
| FastAPI | **137/137 · 3134/3134** | **137/137 · 3134/3134** |
| Bandit | 69/69 · 281/282 | 66/69 · 282/282 |
| Clack | **82/82 · 643/643** | 65/82 · 643/643 |
| Solved | 2/3 | 1/3 |
| Calls · inference USD | 335 · $0.3334 | 544 · $0.2188 |

New tests · existing tests. Both must pass in full. 3/3 selected tasks graded in both runs (2.78% of 108). Inference excludes hosting. This targeted CLI check gives no official rank or hosted product score.

On the two tasks also graded for H166.1 (FastAPI and Bandit), H166.2 solved 1/2 in 363 calls versus 0/2 in 304. Clack had no H166.1 verdict. H166.2 used 243 calls on FastAPI alone, versus 127 for the SDK. It still had 11 open checks on Clack, including 10 tied to older revisions. Those counters describe the final state and do not establish why a test failed.

[Counters](bench/campaign/random20/diagnostic1662.json) · [Job](https://huggingface.co/jobs/adubrou/6b2a6a0d1ba84414f28a8c96) · [Tested revision](https://github.com/dubrouarthur/Bird-Harness/commit/0b6c0c87dc39b41c4d9ddd01ee114465013437b8)

### DeepSWE 1.1 · H166.1 CLI diagnostic

| First attempts on the same tasks | H166 research SDK | H166.1 CLI |
|---|---:|---:|
| FastAPI · new / existing tests passed | **137/137 · 3134/3134** | 127/137 · 3134/3134 |
| Bandit · new / existing tests passed | 69/69 · 281/282 | 56/69 · 279/282 |
| Solved · 2 common tasks | **1/2** | 0/2 |
| Calls · inference USD | 242 · $0.2502 | 304 · $0.1054 |

Qwen4-35B-A3B, high effort, Pearl, loopback only. Clack stopped during CLI setup before the model ran. It is excluded from both columns. Two of three selected tasks received verdicts (2/108 of DeepSWE). Both test groups must pass in full. Totals exclude hosting. This compares different runners, so the difference cannot be attributed to the controller alone. This diagnostic gives no AskBird score or official rank.

[Verified counters](bench/campaign/random20/diagnostic1661.json) · [Job](https://huggingface.co/jobs/adubrou/6b2a2c801ba84414f28a3877) · [Tested revision](https://github.com/dubrouarthur/Bird-Harness/commit/b1cd5777266a4b5336af71a24e7e9e0f289d0f5b)

### H166 research snapshot · Qwen4-35B-A3B · high effort

First attempts graded independently via Pearl. Only graded trials contribute to totals. The research runner differs from the CLI. No official rank.

| Benchmark | Graded / drawn | Coverage | Solved | Calls | Inference USD |
|---|---:|---:|---:|---:|---:|
| DeepSWE 1.1 | 4/11 | 4/108 | **3/4** | 537 | 0.4422 |
| Terminal-Bench 2.1 | 6/9 | 6/87 | **6/6** | 239 | 0.1046 |

[DeepSWE · loopback](bench/campaign/random20/snapshot166-ds11.json) · [Terminal · online](bench/campaign/random20/snapshot166-tb9.json) · [SDK](https://github.com/dubrouarthur/Bird-Harness/tree/142e21e25a78531afe7a9837e33f32e70a381088)

### Earlier experiments

<!-- bird-progress -->
**DeepSeek-V4.1-Flash-1017 · OVHcloud** · One attempt per task. Success rate above estimated inference USD per task, excluding hosting. Only tasks graded for all three enter each row.

#### Public benchmark

| Benchmark | Shared / planned | Bird H162 | Bird H161 | mini-swe-agent 2.4.6 |
|---|:---:|:---:|:---:|:---:|
| [DeepSWE 1.1](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/ovh159/ds162.md) | 2/11 | **100.0% (2/2)**<br>*$3.746* | 50.0% (1/2)<br>*$4.678* | 50.0% (1/2)<br>*$3.181* |
| ↳ FastAPI | 3/3 grades | **Pass** | Fail | **Pass** |
| ↳ kgateway | 3/3 grades | **Pass** | **Pass** | Fail |
| ↳ Bandit | 2/3 grades | — | Fail | Fail |
| ↳ Clack | 1/3 grades | — | — | Fail |

— No verdict. The sample covers 11 of 108 tasks (10.2%).

#### Local experiments with Bird's own instructions

| Benchmark | Shared / planned | Bird H162 | Bird H161 | mini-swe-agent 2.4.6 |
|---|:---:|:---:|:---:|:---:|
| [Git](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/ovh159/local162.md) | 16/18 | **100.0% (16/16)**<br>*$0.029* | 93.8% (15/16)<br>*$0.031* | **100.0% (16/16)**<br>*$0.036* |
| [Python](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/ovh159/local162.md) | 31/32 | 51.6% (16/31)<br>*$0.046* | **58.1% (18/31)**<br>*$0.061* | 54.8% (17/31)<br>*$0.039* |

Development results only. The Git and Python panels use Bird's own instructions. DeepSWE uses mini's instructions and Bash schema for H162 and mini. At the time of this earlier experiment, the CLI used H117. No official rank.

[H162](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/ovh159/port162.md) · [OpenHands vs mini](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/ovh159/contrast162.md) · [Qwen4-35B-A3B](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/ovh159/results.md)

<details><summary>Earlier measurements and other cohorts</summary>

**DeepSeek-V4.1-Flash-1017** · Matched tasks only (bird-on and mini-on). Each cell shows the success rate and estimated mean inference cost per task in USD. Bold marks the higher score and the lower cost.

| Benchmark | Graded pairs / planned | Bird H161 | mini-swe-agent v2.4.6 |
|---|:---:|:---:|:---:|
| [Git](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/ovh159/ovh161.md) | 16/18 | 93.8% (15/16)<br>***$0.031*** | **100.0% (16/16)**<br>*$0.036* |
| [Python](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/ovh159/ovh161.md) | 31/32 | **58.1% (18/31)**<br>*$0.061* | 54.8% (17/31)<br>***$0.039*** |
| [DeepSWE 1.1](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/ovh159/ds161.md) | 3/11 | 33.3% (1/3)<br>*$4.462* | 33.3% (1/3)<br>***$3.162*** |

Across all 18 synthetic Git tasks, Bird solved **17/18** in **182 model calls**. Small samples. No official rank.

</details>

![Bird revisions on the same 18 Git tasks · successes and model calls](bench/campaign/ovh159/git161-en.svg)

**[H159 · DeepSWE 1.1 · Qwen4-35B-A3B](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh159)** · 11/108 tasks drawn (10.19%). 7/11 graded. 0/7 solved among graded trials. Experimental build. No official rank. [Trend](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh159/progress.svg) · [Task results](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh159/results.md) · [Same-provider audit](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh159/provider.md) · [H160 terminal experiment](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh159/diagnostic.md)

<details><summary>Previous panels and local rankings</summary>

**DeepSeek V4.1 Flash · OVH.** Accepted deliveries on the same Git tasks, model calls in parentheses. H117 5/8 (164) · H156 5/8 (108) · H157 4/8 (81) · H158 5/8 (101) · mini* 7/8 (75). [* Adapted mini-swe-agent. Outside Harness Hub. Costs and exclusions](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh157).

[DeepSWE · matched calls and failed deliveries](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh157/deepswe.md) · [Earlier Git trials](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh155) · [Python](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh154)

### H147 · Qwen4-35B-A3B · High effort

Shared first attempts only. H147 totals and differences against H117 then H139. Inference USD excludes hosting and ungraded attempts. No official rank.

| Suite | H147 graded | Shared | H117 | H139 | H147 | OpenHands SDK | Calls (Δ) | USD (Δ) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Terminal-Bench 2.1 | 8/87 (9.20%) | 8/87 | 3/8 | 3/8 | 2/8 | 4/8 | 685 (+119 / +277) | 0.2189 (+0.0750 / +0.0655) |
| DeepSWE 1.1 | 10/108 (9.26%) | 10/108 | 4/10 | 3/10 | 1/10 | 9/10 | 2323 (-366 / -194) | 0.9032 (-0.5640 / -0.2567) |

**Provisional ranking · 18/195 shared tasks.** Each suite weighs 50%. Each Bird revision faces the same 25 public harnesses separately. Only H147 represents Bird in the public rows. = marks an exact tie.

| Harness | Solved | Macro | Local rank | Calls | Total USD |
|---|---:|---:|---:|---:|---:|
| H117 | 7/18 | 38.8% | =23/26 | 3255 | 1.6112 |
| H139 | 6/18 | 33.8% | 24/26 | 2925 | 1.3134 |
| H147 | 3/18 | 17.5% | 26/26 | 3008 | 1.1222 |
| OpenHands SDK | 13/18 | 70.0% | 2/26 | 1379 | 0.5353 |
| Qwen Code | 13/18 | 73.8% | 1/26 | 1209 | 0.7602 |

Totals cover these shared first attempts. Bird uses provider rates and public rows use Hub pricing. Hosting is excluded. H147 submitted empty patches on 3/10 DeepSWE tasks (974 calls included above). [Paired results and run-to-run variation](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/random20/method150.md)

H147 finished with 18/195 graded tasks (9.23%). Two provider stops had no verdict. Their $0.0145 in observed inference is excluded above.

**Offline experiments, no Qwen4 verdicts.** [H148](https://github.com/dubrouarthur/Bird-Harness/blob/6b089ddc7ac13eaa645af39c02c534787c40cb2b/bench/campaign/random20/audit148.md) changes the tool menu after a refusal. [H149](https://github.com/dubrouarthur/Bird-Harness/blob/29187f59dcaf67716c1d760c935850a15b142c1f/tests/test_behavior149.py) and [H150](https://github.com/dubrouarthur/Bird-Harness/blob/f20b4303762a328050f0947e8804df825c7d1d80/bench/campaign/random20/audit150.md) track which checks apply to the latest revision. [H151](https://github.com/dubrouarthur/Bird-Harness/blob/3d32e1ca9591c18f8b871e4fd694b34ea9d958ea/bench/campaign/random20/audit151.md) reduces simulated calls from 12 to 10 on one repeated-test case. That case remains unsolved. [H152](https://github.com/dubrouarthur/Bird-Harness/blob/297807a742b994800b8ddf0ce8e59ea9511e9146/bench/campaign/random20/audit152.md) lets two scripted repairs finish, at the cost of two extra calls on each of two dead ends. [216 public action traces on six tasks](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/random20/actions152.md). H117 remains stable.

### Qwen4-35B-A3B · High effort · 19 shared tasks

Local comparison with 25 public harnesses. The draw covers 20/195 tasks (10.26%). 19/195 (9.74%) have a first verdict for all three revisions. Slot 3 is excluded for everyone. DeepSWE (10 tasks) and Terminal-Bench (9) each weigh 50%.

| Bird | Solved | Macro | Local rank | Gains / losses vs H117 | Calls | Inference USD |
|---|---:|---:|---:|---:|---:|---:|
| H117 | 8/19 | 42.2% | =16/26 | — | 3306 | 1.6348 |
| H120 | 4/19 | 21.7% | 26/26 | 0 / 4 | 3261 | 1.2590 |
| H139 | 6/19 | 31.7% | 24/26 | 2 / 4 | 3061 | 1.3553 |

**OpenHands SDK leads this sample at 72.8%.** Costs cover graded attempts only, excluding hosting. Bird has no official rank. [H145 offline checks and public action study](bench/campaign/random20/audit145.md).

[H147 · editing in sequence](bench/campaign/random20/audit147.md) · 24 → 18 tool actions on three scripted local cases. Batched control unchanged at 12. No Qwen score inferred.

[Six DeepSWE losses](bench/campaign/random20/calls146-en.svg) · H139 used 1,733 calls and OpenHands SDK 814. [Trace audit and H146 offline checks](bench/campaign/random20/audit146.md). No H146 benchmark verdict yet.

### DeepSWE 1.1 · Experimental results

[H126 vs. H124](bench/campaign/random20/audit126.md) · [720 public trajectories](bench/campaign/random20/study121.md) · [Test scope](bench/campaign/random20/audit124.md) · [Paired data](bench/campaign/random20/pairs121.md)

Qwen4-35B-A3B, high effort. First attempts with a verdict. The fixed draw covers 11/108 tasks (10.2%). H115 is a targeted diagnostic. Each row uses its own tasks. Ranks compare Bird with 25 public controls on those same slots, not the full leaderboard.

| Version | Graded | Coverage | Solved | Local rank | Best public | Calls | Model USD |
|---|---:|---:|---:|---:|---:|---:|---:|
| [H114](https://github.com/dubrouarthur/Bird-Harness/tree/d274ce742e997efac857a0493574cca661123b67) | 11/11 | 10.2% | 1/11 | =25/26 | 10/11 | 3061 | 1.3407 |
| [H115](https://github.com/dubrouarthur/Bird-Harness/tree/c02048c4297095897fffba5998c2f04b84615cf9) | 3/3 | 2.8% | 2/3 | =4/26 | 3/3 | 663 | 0.2543 |
| [H116](https://github.com/dubrouarthur/Bird-Harness/tree/dbe127e45d7767b3ad42ffb0682b89cb0a0e61d9) | 10/11 | 9.3% | 1/10 | =25/26 | 10/10 | 1821 | 0.7887 |
| [H117](https://github.com/dubrouarthur/Bird-Harness/tree/06e45ea12e91f2983c06eac7454f66e09a5588fa) | 10/11 | 9.3% | 4/10 | =17/26 | 9/10 | 2689 | 1.4673 |
| [H118](https://github.com/dubrouarthur/Bird-Harness/tree/2ef567a92e8104d07662a935ae322a5f917f5bb1) | 10/11 | 9.3% | 4/10 | =22/26 | 9/10 | 2438 | 1.0297 |
| [H119](https://github.com/dubrouarthur/Bird-Harness/tree/afb246f8f5c07801cd3d7697d2a7079b1fe1395e) | 11/11 | 10.2% | 4/11 | 23/26 | 10/11 | 3288 | 1.6296 |
| [H120](https://github.com/dubrouarthur/Bird-Harness/tree/0d9c53b8ca40648e802adb2fe405e78b411ef922) | 11/11 | 10.2% | 1/11 | =25/26 | 10/11 | 3117 | 1.3502 |
| [H124](https://github.com/dubrouarthur/Bird-Harness/tree/e44525e166771130e62de7dfcccda4d399b77aaf) | 7/11 | 6.5% | 1/7 | =25/26 | 6/7 | 1302 | 0.6904 |
| [H139](https://github.com/dubrouarthur/Bird-Harness/tree/66055fb660dad1cf83d36e94d4e1349ce421bc76) | 10/11 | 9.3% | 3/10 | =23/26 | 9/10 | 2517 | 1.1599 |
| [H147](https://github.com/dubrouarthur/Bird-Harness/tree/2b09ee94d5cd4220e6b00b65e1c66ade2f92f4ab) | 10/11 | 9.3% | 1/10 | =25/26 | 9/10 | 2323 | 0.9032 |

![Same tasks, first attempts · H86 0/7 · H117 4/7 · H118 4/7 · H119 2/7 · H120 1/7 · H124 1/7](bench/campaign/random20/paired119-en.svg)

### Terminal-Bench 2.1 · Experimental results

Internet enabled. First attempts with verifier results on the fixed draw of 9/87 tasks. Provisional local ranks use only the tasks graded in that row. A tie on a single task gives no overall ranking.

| Version | Graded | Coverage | Solved | Local rank | Best public | Calls | Model USD |
|---|---:|---:|---:|---:|---:|---:|---:|
| [H117](https://github.com/dubrouarthur/Bird-Harness/tree/06e45ea12e91f2983c06eac7454f66e09a5588fa) | 9/9 | 10.3% | 4/9 | =11/26 | 7/9 | 617 | 0.1676 |
| [H120](https://github.com/dubrouarthur/Bird-Harness/tree/0d9c53b8ca40648e802adb2fe405e78b411ef922) | 9/9 | 10.3% | 3/9 | =21/26 | 7/9 | 888 | 0.3380 |
| [H124](https://github.com/dubrouarthur/Bird-Harness/tree/e44525e166771130e62de7dfcccda4d399b77aaf) | 7/9 | 8.0% | 3/7 | =15/26 | 6/7 | 522 | 0.1716 |
| [H126](https://github.com/dubrouarthur/Bird-Harness/tree/65e760b2d16ba9690f69ea2176034367af066861) | 2/9 | 2.3% | 2/2 | =1/26 | 2/2 | 117 | 0.0395 |
| [H139](https://github.com/dubrouarthur/Bird-Harness/tree/66055fb660dad1cf83d36e94d4e1349ce421bc76) | 9/9 | 10.3% | 3/9 | =21/26 | 7/9 | 544 | 0.1953 |
| [H147](https://github.com/dubrouarthur/Bird-Harness/tree/2b09ee94d5cd4220e6b00b65e1c66ade2f92f4ab) | 8/9 | 9.2% | 2/8 | 25/26 | 7/8 | 685 | 0.2189 |

**H126 is incomplete.** Only 2/20 first attempts have a verdict. [Provider interruption and H127–H128 tests](bench/campaign/random20/audit126.md). No official Bird rank.

**[Full 11-task comparison](bench/campaign/random20/draw138-en.svg)** · H119 solved 4/11 in 3,288 calls against 10/11 in 1,336 calls for OpenHands SDK. Earlier interruptions across 14 jobs through H126 add at least $0.4702 of unranked inference.

**[H139 · 19/20 graded tasks](bench/campaign/random20/audit144.md)** · USD 1.3553 graded and USD 0.1273 for 330 calls before a 401 error. Observed inference totals USD 1.4826 excluding hosting. The interruption has no score. H140–H146 have local tests only. H117 remains stable.

![Bird against H117 on the same first attempts](bench/campaign/random20/progress141-en.svg)

[H143 review](bench/campaign/random20/audit143.md) · [H139 reader replay](bench/campaign/random20/audit139.md) · [Code and action audit](bench/campaign/random20/audit141.md)

Earlier local studies · [Regression checks and logs](bench/campaign/random20/audit131.md) · [Launcher parity](bench/campaign/random20/audit133.md) · [Reading and editing](bench/campaign/random20/audit135.md) · [Line edits and test detection](bench/campaign/random20/audit137.md) · [Test execution](bench/campaign/random20/audit138.md)

### Each candidate vs. stable H117

Same first attempts within each row. Scores show tasks solved and, for DeepSWE, new checks passed. Changes in existing checks passed and calls are candidate minus H117. Partial checks never count as a solved task.

| Suite | Revision | H117 | Candidate | Δ existing | Δ calls |
|---|---|---:|---:|---:|---:|
| Terminal-Bench 2.1 | H120 | 4/9 | 3/9 | — | +271 |
| Terminal-Bench 2.1 | H124 | 3/7 | 3/7 | — | +22 |
| Terminal-Bench 2.1 | H126 | 1/2 | 2/2 | — | -77 |
| Terminal-Bench 2.1 | H139 | 4/9 | 3/9 | — | -73 |
| Terminal-Bench 2.1 | H147 | 3/8 | 2/8 | — | +119 |
| DeepSWE 1.1 | H118 | 4/9 · 435/503 | 4/9 · 459/503 | 0 | +100 |
| DeepSWE 1.1 | H119 | 4/10 · 435/541 | 3/10 · 452/541 | -35 | -110 |
| DeepSWE 1.1 | H120 | 4/10 · 435/541 | 1/10 · 445/541 | +1 | -316 |
| DeepSWE 1.1 | H124 | 4/7 · 322/371 | 1/7 · 167/371 | +1 | +36 |
| DeepSWE 1.1 | H139 | 4/10 · 435/541 | 3/10 · 453/541 | 0 | -172 |
| DeepSWE 1.1 | H147 | 4/10 · 435/541 | 1/10 · 375/541 | +1 | -366 |

### Stability on kgateway

Targeted after H119 passed and H117 and H120 failed. Each cell gives new and existing checks passed. These repetitions do not change the first-attempt ranks. A dash means no verdict.

| Version | Attempt 1 | Attempt 2 | Attempt 3 | Solved | Calls | Inference USD |
|---|---:|---:|---:|---:|---:|---:|
| H117 | 0/2 · 214/214 | 2/2 · 214/214 | 0/2 · 214/214 | 1/3 | 308 | 0.1053 |
| H119 | 2/2 · 214/214 | 0/2 · 214/214 | 2/2 · 214/214 | 2/3 | 443 | 0.1546 |
| H120 | 0/2 · 214/214 | 0/2 · 214/214 | 0/2 · 214/214 | 0/3 | 491 | 0.1621 |

[Read the action audit and compare first attempts](bench/campaign/random20/trace118.md) · [H107 vs H114](bench/campaign/random20/matched118.svg)

[Task verdicts and analysis of 165 public trajectories](bench/campaign/random20/coverage116.md). Compare revisions on the same tasks only. Inference excludes compute.

### DeepSWE 1.1 · H114 experiment

First attempts graded **11/11** on the 11/108 draw (10.2%). H107 and H114 share 9 comparable tasks. [All grades and exclusions](bench/campaign/random20/diagnostic114.md). Trials without a grade and repeated attempts do not count here.

| Same tasks | Solved | New tests | Calls | Inference USD | Local rank |
|---|---:|---:|---:|---:|---:|
| H107 | 2/9 | 337/497 | 2758 | 1.2024 | =24/26 |
| H114 | 0/9 | 391/497 | 2457 | 1.1217 | 26/26 |

Best observed on these tasks **8/9** (openhands-sdk). Each Bird revision is compared separately with the 25 public controls. Bird uses Pearl, the Hub uses a pinned FP8 endpoint. No official rank.

### Bird 107 · DeepSWE first attempts

The same 11 tasks as Bird 86. Only independent verdicts count. The detailed log identifies each separate attempt. Do not extrapolate a subset to the leaderboard.

**Network audit.** Raw first attempts 2/10. Exclude ofetch and eicrud for every harness in this comparison. The first sandbox blocked local TCP. Historical tables and plots below retain the original readings, including affected runs. Repeats never replace initial failures.

| Graded | Coverage | Bird 107 | Bird 86 | Best of 25 | Local rank · ties with Bird 107 | Excluded or pending |
|---:|---:|---:|---:|---:|---:|---:|
| 9/11 | 9/108 · 8.3% | 2/9 | 0/9 | 8/9 | 24/26 · 1/25 | 2 |

[Delivery, tool calls and 25 matched controls](bench/campaign/random20/audit110.md) · The second Go attempt failed, 19/20 new tests. The first attempt passed. Bird 108 solved Python but missed Go and FastAPI. The ofetch rerun passed 46/47 new and 13/13 existing tests, still a failure.

[Bird 111 · Go experiment](bench/campaign/random20/audit110.md) · 20/20 new tests without turn continuity, 19/20 with it. These two runs are separate from the ranked comparison. [Error analysis and Bird 113](bench/campaign/random20/errors113.md)

[H114 · Diagnosis and live evaluation snapshot](bench/campaign/random20/diagnostic114.md) · On a separate eicrud rerun, H113 submitted a patch and passed 10/14 new tests and 168/168 existing tests. The task still failed.

## Qwen4-35B-A3B · First attempt on all 20 sampled tasks

20/195 tasks (10.26%) · 20/585 attempts (3.42%) per version shown. Local comparison with 25 public controls. The macro score gives equal weight to the two suites. Different providers. No official rank.

| Version | Suite | Tasks | Solved | Score | Local rank | Public leader |
|---|---|---:|---:|---:|---:|---|
| Bird 86 | Terminal-Bench 2.1 | 9/87 | 5/9 | 55.6% | =7/26 | qwen-code · 77.8% |
| Bird 86 | DeepSWE 1.1 | 11/108 | 0/11 | 0.0% | 26/26 | openhands-sdk · 90.9% |
| Bird 86 | Macro | 20/195 | 5/20 | 27.8% | 25/26 | openhands-sdk · 73.2% |
| Bird 120 | Terminal-Bench 2.1 | 9/87 | 3/9 | 33.3% | =21/26 | qwen-code · 77.8% |
| Bird 120 | DeepSWE 1.1 | 11/108 | 1/11 | 9.1% | =25/26 | openhands-sdk · 90.9% |
| Bird 120 | Macro | 20/195 | 4/20 | 21.2% | 26/26 | openhands-sdk · 73.2% |

Bird 86 · 3527 model calls · 1.2631 USD for inference on these 20 attempts only.
Bird 120 · 4005 model calls · 1.6882 USD for inference on these 20 attempts only.

## Bird 86 → 87 · Paired trials · Qwen4-35B-A3B

**18/195 tasks observed (9.23%) · 3/195 complete (1.54%) · 24/585 trials per version.** Local snapshot. No official rank.

The development panel targets 20 tasks × 3 attempts. 24/60 pairs have verdicts, including 3/20 tasks with all three attempts.

| Suite | Tasks | Bird 86 · score · rank | Bird 87 · score · rank | Best public score here |
|---|---:|---:|---:|---:|
| Terminal-Bench 2.1 | 9/87 | 55.6% · =6/26 | 33.3% · =22/26 | 77.8% |
| DeepSWE 1.1 | 9/108 | 0.0% · =25/26 | 0.0% · =25/26 | 88.9% |
| Macro | 18/195 | 27.8% · 25/26 | 16.7% · 26/26 | 70.4% |

Each version faces 25 public harnesses on the same trials. = indicates a tie. 11 → 7 passes. 2444 → 2636 model calls. Bird uses a different provider. Tasks receive equal weight within each suite.

[Results, ties and costs](bench/campaign/random20/paired88.md) · [Code audit](bench/campaign/random20/competitors88.md) · [DeepSWE delivery and difficulty](bench/campaign/random20/deepswe99.md) · [Trace replay](bench/campaign/random20/trajectories100.md)

![Paired scores and DeepSWE history](bench/campaign/random20/paired88.svg)

[Go graph export](bench/campaign/random20/go102.svg) · New tests passed · Bird 99 0/20 · Bird 100 19/20 · Bird 101 0/20 · Bird 102 17/20 · Bird 105 19/20 · Bird 106 19/20 · Bird 107 20/20 · Bird 108 19/20 · Bird 109 18/20 · Bird 114 19/20 · Bird 115 20/20 · Bird 116 19/20 · Bird 117 20/20 · Bird 118 20/20 · Bird 119 20/20 · Bird 120 17/20 · Bird 124 17/20 · Bird 139 20/20 · Bird 147 0/20. Fully solved first attempts 6/19.

### Exploratory runs · raw

Graded attempts only. Different subsets. Compare each row with Bird 86 and 25 public controls on its own slots. Local ranks use equal task weights and include ties. Passes count trials. The percentage weights each task equally, even when it has multiple attempts.

| Version | Suite | Tasks | Passes | Calls | Bird 86 | Calls 86 | Local rank | Best public |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [Bird 89](https://github.com/dubrouarthur/Bird-Harness/tree/dddfe16859a2c077dad92f8adb2c336b1f3637cd) | Terminal-Bench 2.1 | 3/87 · 3.4% | 3/3 · 100.0% | 138 | 3/3 | 67 | =1/26 | 100.0% |
| [Bird 89](https://github.com/dubrouarthur/Bird-Harness/tree/dddfe16859a2c077dad92f8adb2c336b1f3637cd) | DeepSWE 1.1 | 2/108 · 1.9% | 0/3 · 0.0% | 1143 | 0/3 | 912 | =21/26 | 100.0% |
| [Bird 90](https://github.com/dubrouarthur/Bird-Harness/tree/107d6fb2d50fde265ebb4198a84a4756efce925e) | DeepSWE 1.1 | 2/108 · 1.9% | 0/2 · 0.0% | 390 | 0/2 | 267 | =19/26 | 100.0% |
| [Bird 91](https://github.com/dubrouarthur/Bird-Harness/tree/9f88e563bf97ce106d905b967e40f7829f5e9fda) | DeepSWE 1.1 | 2/108 · 1.9% | 0/2 · 0.0% | 501 | 0/2 | 403 | =21/26 | 100.0% |
| [Bird 92](https://github.com/dubrouarthur/Bird-Harness/tree/513b101a908ee91b6f16e16b575c9c25aa9c62d2) | DeepSWE 1.1 | 5/108 · 4.6% | 0/5 · 0.0% | 1482 | 0/5 | 631 | =25/26 | 80.0% |
| [Bird 93](https://github.com/dubrouarthur/Bird-Harness/tree/67f5b41060133125ff333125caddb27a69e1d810) | DeepSWE 1.1 | 5/108 · 4.6% | 0/5 · 0.0% | 847 | 0/5 | 631 | =25/26 | 80.0% |
| [Bird 94](https://github.com/dubrouarthur/Bird-Harness/tree/0baece829f60b6ece3b83e2a845a6da0b51f1f30) | Terminal-Bench 2.1 | 3/87 · 3.4% | 2/3 · 66.7% | 87 | 3/3 | 67 | =3/26 | 100.0% |
| [Bird 94](https://github.com/dubrouarthur/Bird-Harness/tree/0baece829f60b6ece3b83e2a845a6da0b51f1f30) | DeepSWE 1.1 | 5/108 · 4.6% | 0/5 · 0.0% | 1062 | 0/5 | 631 | =25/26 | 80.0% |
| [Bird 95](https://github.com/dubrouarthur/Bird-Harness/tree/c5143475c6f02167c2ca53de2b032a7dbc8fa75a) | DeepSWE 1.1 | 3/108 · 2.8% | 0/3 · 0.0% | 565 | 0/3 | 444 | =22/26 | 100.0% |
| [Bird 96](https://github.com/dubrouarthur/Bird-Harness/tree/345f6785dd04d23f915d7413bd1d1b3430c13e19) | DeepSWE 1.1 | 3/108 · 2.8% | 0/3 · 0.0% | 1084 | 0/3 | 444 | =22/26 | 100.0% |
| [Bird 97](https://github.com/dubrouarthur/Bird-Harness/tree/147aa007902fccfc2aa5ff9435998efcba2fff39) | DeepSWE 1.1 | 3/108 · 2.8% | 0/3 · 0.0% | 1123 | 0/3 | 444 | =22/26 | 100.0% |
| [Bird 98](https://github.com/dubrouarthur/Bird-Harness/tree/08032bbd9790cb35d2ec58642a29fea3054fe1ed) | DeepSWE 1.1 | 1/108 · 0.9% | 0/1 · 0.0% | 452 | 0/1 | 41 | =6/26 | 100.0% |
| [Bird 99](https://github.com/dubrouarthur/Bird-Harness/tree/f4bca7d539e5dad64399cdb52cad5e0309eeab67) | DeepSWE 1.1 | 1/108 · 0.9% | 0/1 · 0.0% | 214 | 0/1 | 958 | =22/26 | 100.0% |
| [Bird 100](https://github.com/dubrouarthur/Bird-Harness/tree/dc5f01d93907b690c97b99af37446b1877ea8c12) | DeepSWE 1.1 | 2/108 · 1.9% | 0/2 · 0.0% | 1027 | 0/2 | 1090 | =24/26 | 100.0% |
| [Bird 101](https://github.com/dubrouarthur/Bird-Harness/tree/67c2b5a625f0d6a1d841a01b0ee56ecfd9eb9d9f) | DeepSWE 1.1 | 1/108 · 0.9% | 0/1 · 0.0% | 39 | 0/1 | 958 | =22/26 | 100.0% |
| [Bird 102](https://github.com/dubrouarthur/Bird-Harness/tree/bfc9a958e6172aeb90321c9d9ff4611dc4b8992f) | DeepSWE 1.1 | 1/108 · 0.9% | 0/1 · 0.0% | 108 | 0/1 | 958 | =22/26 | 100.0% |
| [Bird 105](https://github.com/dubrouarthur/Bird-Harness/tree/2d0e917bb76413b5af4e3148a81ab7d17cc9e917) | DeepSWE 1.1 | 2/108 · 1.9% | 0/2 · 0.0% | 357 | 0/2 | 1080 | =24/26 | 100.0% |
| [Bird 106](https://github.com/dubrouarthur/Bird-Harness/tree/2674608bf2c817c08e30b7239d24f2ddfff3fa8e) | DeepSWE 1.1 | 2/108 · 1.9% | 0/2 · 0.0% | 415 | 0/2 | 1080 | =24/26 | 100.0% |
| [Bird 107](https://github.com/dubrouarthur/Bird-Harness/tree/81c4a029d3c9694d92ef9defbf726e01bbb5bcc7) | DeepSWE 1.1 | 11/108 · 10.2% | 2/13 · 13.6% | 3555 | — | — | 26/26 | 90.9% |
| [Bird 108](https://github.com/dubrouarthur/Bird-Harness/tree/06b8f62f271abfb0f4bdd1934070584ffa0abcea) | DeepSWE 1.1 | 3/108 · 2.8% | 1/3 · 33.3% | 1033 | 0/3 | 1225 | =16/26 | 100.0% |
| [Bird 109](https://github.com/dubrouarthur/Bird-Harness/tree/1c32aec976f3f18f7216efee6cd9895c2d8d865e) | DeepSWE 1.1 | 1/108 · 0.9% | 0/1 · 0.0% | 117 | 0/1 | 958 | =22/26 | 100.0% |
| [Bird 112](https://github.com/dubrouarthur/Bird-Harness/tree/8f62021846584238496f84fe01b374a7e4b21ca4) | DeepSWE 1.1 | 1/108 · 0.9% | 0/1 · 0.0% | 469 | — | — | =18/26 | 100.0% |
| [Bird 113](https://github.com/dubrouarthur/Bird-Harness/tree/c54d7af927f25a40891dbd6c564c9d797e7f4f42) | DeepSWE 1.1 | 1/108 · 0.9% | 0/1 · 0.0% | 158 | — | — | =18/26 | 100.0% |
| [Bird 114](https://github.com/dubrouarthur/Bird-Harness/tree/d274ce742e997efac857a0493574cca661123b67) | DeepSWE 1.1 | 11/108 · 10.2% | 2/12 · 9.1% | 3384 | — | — | 26/26 | 90.9% |
| [Bird 115](https://github.com/dubrouarthur/Bird-Harness/tree/c02048c4297095897fffba5998c2f04b84615cf9) | DeepSWE 1.1 | 3/108 · 2.8% | 2/3 · 66.7% | 663 | 0/3 | 1144 | =4/26 | 100.0% |
| [Bird 116](https://github.com/dubrouarthur/Bird-Harness/tree/dbe127e45d7767b3ad42ffb0682b89cb0a0e61d9) | DeepSWE 1.1 | 10/108 · 9.3% | 1/10 · 10.0% | 1821 | 0/10 | 2928 | =25/26 | 100.0% |
| [Bird 117](https://github.com/dubrouarthur/Bird-Harness/tree/06e45ea12e91f2983c06eac7454f66e09a5588fa) | Terminal-Bench 2.1 | 9/87 · 10.3% | 4/9 · 44.4% | 617 | 5/9 | 551 | =11/26 | 77.8% |
| [Bird 117](https://github.com/dubrouarthur/Bird-Harness/tree/06e45ea12e91f2983c06eac7454f66e09a5588fa) | DeepSWE 1.1 | 10/108 · 9.3% | 5/12 · 43.3% | 2862 | — | — | =19/26 | 86.7% |
| [Bird 118](https://github.com/dubrouarthur/Bird-Harness/tree/2ef567a92e8104d07662a935ae322a5f917f5bb1) | DeepSWE 1.1 | 10/108 · 9.3% | 4/10 · 40.0% | 2438 | 0/10 | 2844 | =22/26 | 90.0% |
| [Bird 119](https://github.com/dubrouarthur/Bird-Harness/tree/afb246f8f5c07801cd3d7697d2a7079b1fe1395e) | DeepSWE 1.1 | 11/108 · 10.2% | 5/13 · 33.3% | 3611 | — | — | 23/26 | 87.9% |
| [Bird 120](https://github.com/dubrouarthur/Bird-Harness/tree/0d9c53b8ca40648e802adb2fe405e78b411ef922) | Terminal-Bench 2.1 | 9/87 · 10.3% | 3/9 · 33.3% | 888 | 5/9 | 551 | =21/26 | 77.8% |
| [Bird 120](https://github.com/dubrouarthur/Bird-Harness/tree/0d9c53b8ca40648e802adb2fe405e78b411ef922) | DeepSWE 1.1 | 11/108 · 10.2% | 1/13 · 9.1% | 3373 | — | — | =25/26 | 87.9% |
| [Bird 124](https://github.com/dubrouarthur/Bird-Harness/tree/e44525e166771130e62de7dfcccda4d399b77aaf) | Terminal-Bench 2.1 | 7/87 · 8.0% | 3/7 · 42.9% | 522 | 4/7 | 507 | =15/26 | 85.7% |
| [Bird 124](https://github.com/dubrouarthur/Bird-Harness/tree/e44525e166771130e62de7dfcccda4d399b77aaf) | DeepSWE 1.1 | 7/108 · 6.5% | 1/7 · 14.3% | 1302 | 0/7 | 2146 | =25/26 | 85.7% |
| [Bird 126](https://github.com/dubrouarthur/Bird-Harness/tree/65e760b2d16ba9690f69ea2176034367af066861) | Terminal-Bench 2.1 | 2/87 · 2.3% | 2/2 · 100.0% | 117 | 1/2 | 180 | =1/26 | 100.0% |
| [Bird 139](https://github.com/dubrouarthur/Bird-Harness/tree/66055fb660dad1cf83d36e94d4e1349ce421bc76) | Terminal-Bench 2.1 | 9/87 · 10.3% | 3/9 · 33.3% | 544 | 5/9 | 551 | =21/26 | 77.8% |
| [Bird 139](https://github.com/dubrouarthur/Bird-Harness/tree/66055fb660dad1cf83d36e94d4e1349ce421bc76) | DeepSWE 1.1 | 10/108 · 9.3% | 3/10 · 30.0% | 2517 | 0/10 | 2671 | =23/26 | 90.0% |
| [Bird 147](https://github.com/dubrouarthur/Bird-Harness/tree/2b09ee94d5cd4220e6b00b65e1c66ade2f92f4ab) | Terminal-Bench 2.1 | 8/87 · 9.2% | 2/8 · 25.0% | 685 | 4/8 | 450 | 25/26 | 87.5% |
| [Bird 147](https://github.com/dubrouarthur/Bird-Harness/tree/2b09ee94d5cd4220e6b00b65e1c66ade2f92f4ab) | DeepSWE 1.1 | 10/108 · 9.3% | 1/10 · 10.0% | 2323 | 0/10 | 2671 | =25/26 | 90.0% |

### DeepSWE · Three common tasks

One attempt per task. The first three columns count new tests passed. Only fully solved tasks count toward the benchmark. Rows require all three verdicts.

| Version | Koota | Clack | sqlite-utils | Existing tests | Diffs | Solved | Calls | Model USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Bird 86 | 0/38 | 0/82 | 53/60 | 1853/1853 | 1/3 | 0/3 | 444 | 0.1283 |
| Bird 87 | 0/38 | 0/82 | 0/60 | 1853/1853 | 0/3 | 0/3 | 405 | 0.1068 |
| Bird 92 | 0/38 | 0/82 | 0/60 | 1853/1853 | 1/3 | 0/3 | 893 | 0.2699 |
| Bird 93 | 0/38 | 0/82 | 0/60 | 1853/1853 | 0/3 | 0/3 | 555 | 0.1276 |
| Bird 94 | 0/38 | 0/82 | 0/60 | 1853/1853 | 0/3 | 0/3 | 404 | 0.1097 |
| Bird 95 | 0/38 | 73/82 | 0/60 | 1853/1853 | 2/3 | 0/3 | 565 | 0.2284 |
| Bird 96 | 31/38 | 81/82 | 50/60 | 1853/1853 | 3/3 | 0/3 | 1084 | 0.5276 |
| Bird 97 | 22/38 | 49/82 | 24/60 | 1827/1853 | 3/3 | 0/3 | 1123 | 0.5548 |
| Bird 107 | 0/38 | 66/82 | 51/60 | 1853/1853 | 3/3 | 0/3 | 1148 | 0.5130 |
| Bird 114 | 24/38 | 65/82 | 42/60 | 1853/1853 | 3/3 | 0/3 | 1126 | 0.6087 |
| Bird 116 | 0/38 | 81/82 | 57/60 | 1853/1853 | 3/3 | 0/3 | 636 | 0.2811 |
| Bird 117 | 0/38 | 38/82 | 54/60 | 1853/1853 | 2/3 | 0/3 | 1297 | 0.8458 |
| Bird 119 | 24/38 | 46/82 | 60/60 | 1827/1853 | 3/3 | 1/3 | 883 | 0.4217 |
| Bird 120 | 0/38 | 79/82 | 54/60 | 1853/1853 | 3/3 | 0/3 | 634 | 0.2806 |
| Bird 139 | 0/38 | 80/82 | 46/60 | 1853/1853 | 2/3 | 0/3 | 728 | 0.3810 |
| Bird 147 | 0/38 | 63/82 | 59/60 | 1853/1853 | 2/3 | 0/3 | 1034 | 0.4202 |

## Bird 85 → 86 · Internal tests

**Bird 86 passed 72/72 cases, up from 64/72, with fewer model calls (−17%).** Each version ran once per synthetic case using Qwen4‑35B‑A3B at high effort.

![Bird 85 → Bird 86. Verified cases 64/72 → 72/72. Verified without a blocked action 64/72 → 70/72. Model calls 276 → 229.](bench/campaign/random20/feedback84/comparison86-en.svg)

The stricter count excludes 2 Bird 86 runs that passed after the test runner blocked an action. These tests cover lookups, JSON edits and Python fixes. Bird 86 has no Harness Hub score.

[Method and costs](bench/campaign/random20/feedback84/) · [First 36 cases](bench/campaign/random20/feedback84/lookup86.csv) · [Next 36 cases](bench/campaign/random20/feedback84/stress86.csv)

<details><summary>See Bird 82–86 and gains by task</summary>

![Separate internal tests. Bird 82–84 · 24/36 → 26/36 → 28/36. Bird 85–86 · 64/72 → 72/72.](bench/campaign/random20/feedback84/versions-en.svg)

Seven of the eight additional passes came from lookups. The other came from a JSON edit.

</details>

### Experimental Bird 87 · Git

[Bird 86 → 87](bench/campaign/random20/feedback84/closing87.md) · **24/24 → 24/24** complete within 36 calls. Calls after overlapping reads fell from 222 to 187. With a fresh start they rose from 176 to 181. One synthetic task, 24 variations. [How Bird compares](bench/campaign/random20/feedback84/leaders87.md). No Hub rank.

## Bird 79 · Local comparison with Harness Hub

Bird 79 passed **3/10** trials and ranked **24/26** on the same tasks as 25 public harnesses. Only 10/60 trials were graded. No official rank.

<details><summary>Results by benchmark and local standings</summary>

| Benchmark | Graded | Bird 79 | Local rank | Tasks with 3 verdicts |
|---|---:|---:|---:|---:|
| Terminal-Bench 2.1 | 5/27 | 3/5 | 4/26 · 9 tied | 0/87 |
| DeepSWE 1.1 | 5/33 | 0/5 | 25/26 · 2 tied | 0/108 |

[10/60 scored attempts](bench/campaign/random20/sessions81.md) · Local macro rank 24/26. On 10 matched attempts, Bird 52 solved 3 and Bird 79 solved 3. Model calls 567 → 1,847. 3 incidents excluded. No official rank.

| Local rank | Harness · matched trials | Score | Calls |
|---:|---|---:|---:|
| 1 | codex, openhands-sdk | 80% | 737–818 |
| 3 | goose, openclaw, qwen-code, reasonix | 70% | 665–778 |
| 24 | **Bird 79**, zcode | 30% | 975–1847 |

Same ten first attempts, 5 per suite. Calls span each tie group. Bird used a different provider. Coverage 10/195 tasks (5.13%), 10/585 trials (1.71%).

</details>

[Earlier results](bench/README.md)

</details>
<!-- /bird-progress -->

## Get started

Use Python 3.12–3.14 on Linux, macOS or WSL. To try the demo without installing a persistent command, run this once.

```bash
uvx --from git+https://github.com/dubrouarthur/Bird-Harness.git@27b7e29db9c559f7388fc834a0404be6231fe048 bird demo
```

The demo compares a Python fix and catches a missing chart in a spreadsheet. It creates and removes its own sample files.

### Fix a file in two turns

Start Docker with Linux containers. In the folder containing your code, run `bird`. On first use, Bird asks before downloading the Python image. If no key is configured, it prompts privately for a [Hugging Face token](https://huggingface.co/settings/tokens) with Inference Providers access.

**Inference can cost money.** The provider receives your requests, attached filenames and tool results, which may contain file contents. Review files for secrets first.

For a file named `app.py` with a broken addition function, enter each line at the Bird prompt. Wait for the next prompt after each request.

```text
/add app.py
/files
Fix add(12, 30) so it returns 42. Run a test.
/diff --patch
Support numeric strings too. Test both cases.
/diff --patch
/quit
```

Both turns use the same sandbox. Each export goes to a new `bird-output-*` folder. Each patch compares the latest export with your working files. The originals stay untouched.

| Try this | What it does |
|---|---|
| `bird setup` | Prepare Docker before your first task |
| `bird doctor --sandbox` | Test file transfer, Python execution and export without inference |
| `bird -a app.py "Add tests and run them"` | Run one request and exit |
| `bird diff bird-output-example --patch` | Inspect an export after leaving Bird. Substitute the printed folder name |

The default model is `Qwen/Qwen4-35B-A3B:pearl-research`. Use `/model` before the first request to check or change it. The offline worker accepts **16 UTF-8 files, 512 KiB total** and exports up to **128 files, 8 MiB total** per turn. [Session limits and troubleshooting](docs/terminal.md#runtime-boundaries)

## Check a saved Office file

```bash
bird check report.xlsx --sheet Summary --sheet Data --charts 2
bird check pitch.pptx --slides 7 --charts 1
bird check brief.docx --tables 2
```

The [local checker](docs/terminal.md#check-an-office-file) reads the saved file and prints JSON. It can flag missing sheets, native charts, slides or tables. Review the layout, calculations and content separately.

## What counts as a verified result?

A passing `pwd` cannot clear a failed test. Bird [tracks checks](birds/canvas/work_evidence.py) by workspace revision and [can rerun selected tests](birds/canvas/work.py) after edits. The [provider adapter](birds/standalone.py) also withholds a malformed tool batch before execution. A failure during execution can still leave earlier changes in the sandbox.

## Reproduce the checks

From a source checkout, run the tests and compare the loop’s decisions with selected checks disabled. Use a fresh output directory for each comparison. The commands below require no model inference.

```bash
uv run --extra test python -m pytest -q tests
python -B -m unittest discover -s bench -p 'test_*.py'
python -B -m unittest discover -s bench/community -p 'test_*.py'
uv run python bench/ablation.py --out local-decisions
```

The [community recipe](bench/community/README.md) covers the separate evaluation adapter. The `--isolated` flag assumes an existing disposable sandbox and a dummy metering key. It creates no OS isolation.

[Earlier pilots](bench/qwen.md) · [Three models](bench/pilot.md) · [Protocol](bench/README.md) · [Prior work](docs/prior-art.md)

[Apache License 2.0](LICENSE)
