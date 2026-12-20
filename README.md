![Bird Harness. Run code in isolation. Review every change.](docs/banner.svg)

**Bird Harness** edits and tests a copy of your code in Docker. Review each change before applying it. [Français](docs/fr.md) · [Terminal & VS Code](docs/terminal.md) · [Results](bench/campaign/random20/scores.md)

[Install Bird](install.sh) on Linux, macOS or WSL

```sh
curl -qfsSL --proto '=https' https://raw.githubusercontent.com/dubrouarthur/Bird-Harness/main/install.sh | sh
```

Try `bird demo` offline without Docker or a key. If needed, run `export PATH="$HOME/.local/bin:$PATH"`. For live tasks, start Docker and run `bird`. Inference may incur charges. [Quick start](#get-started)

Use `/paste` for several lines, then `/send` to submit or `/cancel` to discard. To [pick up earlier work](docs/terminal.md#reopen-an-export), run `bird resume`, select an export and review the files before sending a new task.

<!-- bird-progress -->
## Qwen4‑35B‑A3B · Leaderboard and results

### Bird 79 · partial results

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

### [Bird 85 → 86 · paired diagnostics](bench/campaign/random20/feedback84/)

![Verified cases per version on three separate sets](bench/campaign/random20/feedback84/trend-en.svg)

| Trial set | Bird | Verified | No refusals and verified | Calls | Inference USD |
|---|---:|---:|---:|---:|---:|
| [Fresh cases](bench/campaign/random20/feedback84/lookup86.csv) | 85 | 33/36 | 33/36 | 131 | 0.00971 |
| [Fresh cases](bench/campaign/random20/feedback84/lookup86.csv) | 86 | 36/36 | 34/36 | 118 | 0.00823 |
| [Extra matches + edits](bench/campaign/random20/feedback84/stress86.csv) | 85 | 31/36 | 31/36 | 145 | 0.01091 |
| [Extra matches + edits](bench/campaign/random20/feedback84/stress86.csv) | 86 | 36/36 | 36/36 | 111 | 0.00852 |

Synthetic tests with Qwen4‑35B‑A3B high. Three templates, one trial per case. Bird 86 has no official rank. No deployment.

### [Bird 82 → 84 · internal checks](bench/campaign/random20/feedback84/)

| Bird | Verified / 36 | Lookup | JSON | Python | Calls | Inference USD |
|---|---:|---:|---:|---:|---:|---:|
| 82 | 24/36 | 0/12 | 12/12 | 12/12 | 214 | 0.01701 |
| 83 | 26/36 | 3/12 | 11/12 | 12/12 | 170 | 0.01311 |
| 84 | 28/36 | 4/12 | 12/12 | 12/12 | 154 | 0.01273 |

Qwen4‑35B‑A3B high. Three synthetic task families, one trial per case. No Hub score or production release.

[Bird 84 → 85 · isolated Git tasks](bench/campaign/random20/feedback84/git85.csv) · Correct commits 12/12 → 12/12 · Completed within 18 calls 10/12 → 10/12 · Calls 194 → 179. Separate synthetic test.

### Bird 52 · random evaluation

| Benchmark | Drawn | Completed tasks | Graded trials | Bird | Rank | Leader on this draw |
|---|---:|---:|---:|---:|---:|---|
| Terminal-Bench 2.1 | 9/87 · 10.34 % | 8/87 · 9.20 % | 26/27 | 11/26 · 42.31 % | Bounds 17–19/26 | Cline, goose · 66.67 % |
| DeepSWE 1.1 | 11/108 · 10.19 % | 9/108 · 8.33 % | 31/33 | 0/31 · 0.00 % | Fixed 26/26 | DeepSeek Harness · 72.73 % |
| **Overall** | 20/195 · 10.26 % | 17/195 · 8.72 % | 57/60 | — | Fixed 26/26 | goose · 65.15 % |

Rank bounds assume every missing trial succeeds or every missing trial fails. These are limits on this sample, not a forecast. Each reference has three trials per task.

A task requires three verdicts, including failures. A final score requires all 60 grades. The final score weights both suites equally. Series closed at 57/60 grades. [Technical incidents](bench/campaign/random20/incidents52.csv) · 20 retries, 3 missing verdicts after controller loss. No further reruns. Inference charges are incomplete. No cost or combined ranking.

[Comparison](bench/campaign/random20/scores.md) · [Git audit and pilots](bench/campaign/random20/experiments.md) · [Frozen draw](bench/campaign/random20/) · [40-task plan](bench/campaign/random40/) · [Bird 52 receipts](bench/campaign/random20/trials52.csv) · Independent runs on Hugging Face. No official rank.

**Bird 35 → 52 on matched trials**

| Suite | Solved | Gained | Lost | Inference USD per solve |
|---|---:|---:|---:|---:|
| Terminal-Bench | 12/25 → 10/25 | 3 | 5 | 0.0595 → 0.0630 |
| DeepSWE | 1/31 → 0/31 | 0 | 1 | 2.1281 → — |

Same task and attempt number with two grades. Cost includes failed trials. Hosting and technical incidents are excluded. A dash means no success or an unsettled charge.

On the 16 tasks with all three grades for both versions, the two-suite mean for Bird 35 → 52 is 28.04 % · 26/26 → 19.05 % · 26/26. Best reference on these tasks · DeepSeek Harness 67.99 %. Incomplete tasks are excluded from this diagnostic only.

[Three wins out of three](bench/campaign/random20/scores.md#regularite) · Bird 35 → 52 · 14.29 % → 7.14 %. Mean score change -8.99 pp, paired 95% interval [-20.90, +2.38] pp.

[DeepSWE sampling](bench/campaign/rotation/difficulty.md) · Bird 52 solved 0/31 scored attempts, with two infrastructure gaps. The Hub's 25 harnesses average 52.97% on those 11 tasks and 51.99% on all 108. [Eight harnesses, 264 public traces](bench/campaign/random20/sessions76.md) · [Offline 77 → 78](bench/campaign/random20/sessions78.md) · 123 → 10 simulated requests on a repeated search. [Offline 78 → 79](bench/campaign/random20/sessions79.md) · 27.26% fewer estimated input tokens over 12 scripted paths. No new Qwen score.

[Experiments 72 and 73](bench/campaign/random20/sessions73.md) · Qwen passed three synthetic Git checks in 42 calls. In scripted sessions, Bird 73 recognized 5/5 positive reports, up from 0/5. No new leaderboard score.

[Equal weight per task](bench/campaign/random20/method72.md) · Terminal 40.74 % across 9 tasks, DeepSWE 0% across 11. Descriptive macro 20.37 % with missing trials. Bird 52 scored 19.05% on the 16 complete matched tasks. No official rank. Prototype 72 is evaluated separately.

[Offline · 70 → 71](bench/campaign/random20/idle-review.md) · Five targeted reminders in simulation. [Fixed Git tests](bench/campaign/random20/controls71.csv) · 32/32 branch decisions unchanged. [69 → 70](bench/campaign/random20/read-index.md) · 7.20% fewer local input tokens over 444 paired sends. No new Qwen verdicts.

[Verification · 67 → 68 → 69](bench/campaign/random20/verification.md) · Incorrect claims without a caveat fell from 8 to 4 to 4 out of 12 scripted partial fixes. All three builds still committed 8/12. No new Qwen score.

[DeepSWE delivery](bench/campaign/random20/delivery-comparison.md) · On nine complete tasks, Bird 52 solved 0/27 trials (26/26), DeepSeek Harness 20/27. Local comparison.

[Qwen pilots, outside the draw](bench/campaign/random20/pilot-comparison.md) · Bird 52 and 57 each solved 0/3 matched DeepSWE trials. Inference cost rose from $0.0365 to $0.6676. Three other 57 trials had infrastructure issues.

[Qwen Git checks · 58 → 67](bench/campaign/random20/pilot-comparison.md) · 3/3 → 3/3, 52 → 47 model calls on three synthetic tasks. [Offline tests and limitations](bench/campaign/random20/experiments.md). The four interrupted DeepSWE runs for 58 and 67 have no grades.

### Development pilot · same tasks for both versions

| Bird | Terminal coverage | Full coverage | Passed | Score | Calls | Inference USD |
|---|---:|---:|---:|---:|---:|---:|
| 0.1.3 | 8/87 · 9.20 % | 8/195 · 4.10 % | 17/24 | 70.8 % | 714 | 0.31140 |
| 0.1.4 | 8/87 · 9.20 % | 8/195 · 4.10 % | 18/24 | 75.0 % | 557 | 0.28008 |

Only settled usage is shown. Unconfirmed reservations for requests at timeout · 0.1.3 · 0.17 USD, 0.1.4 · 0.17 USD. Cost rankings are pending.

[Task scores and positions](bench/campaign/round35/expanded.md) · Three attempts per task. The pilot and random draw are separate.

### Evolution on three shared tasks

![Scores and positions](bench/campaign/trends/score-en.svg)

Nine local trials per point. We selected the three tasks common to every series shown. The 70/30 index uses the same 25 public controls. Output limits changed in #34. Missing scores stay blank.

[All iterations](bench/campaign/trends/history.md) · [Data](bench/campaign/trends/fixed_score.csv) · [Office results](bench/campaign/trends/README.md) · [Harness Hub comparison](bench/campaign/twelve/leaderboard.md)

<details><summary>Four-task pilot and earlier reference tables</summary>

**Stable → Bird 35 · 8/12 → 10/12.** Four tasks × three attempts per version. 421 → 264 calls, 0.2011 → 0.1305 USD in total per arm. [Local pilot and positions](bench/campaign/round35/report.md).

| Local pilot · 4 tasks | Stable | Position | Bird 35 | Position | Best public result |
|---|---:|---:|---:|---:|---|
| Passes out of 12 | 8 | =24/26 | 10 | =8/26 | 12 · Copilot CLI, ZCode, mini-swe-agent |
| Tasks at 3/3 | 25.0 % | =24/26 | 75.0 % | =4/26 | 100.0 % · Copilot CLI, ZCode, mini-swe-agent |
| Simulated USD/trial | 0.00512 | 25/26 | 0.00326 | 18/26 | 0.00163 · pi |
| Simulated USD/solve | 0.00768 | 26/26 | 0.00391 | 17/26 | 0.00177 · pi |
| Simulated 70/30 | 56.19 | 26/26 | 73.29 | 15/26 | 94.17 · pi |
| Calls/trial | 35.1 | 26/26 | 22.0 | 25/26 | 8.9 · Crush |
| Seconds/trial | 219.0 | 10/26 | 143.0 | 2/26 | 142.7 · oppi |

Each Bird version is compared separately with 25 public results. = indicates a tie. Different runners and stopping rules. **No official Bird rank.**

[9 Office exports](bench/campaign/round35/office/README.md) · [16 injected recovery faults](bench/campaign/round35/concurrency/README.md) · [Git and retry experiments](bench/campaign/round35/followup.md). Scored separately.

**Bird 33 → 34 · 23/27 → 22/27** on 9 shared terminal tasks, 694 → 1190 calls. Local repository checks 0/8. Candidate withheld. [Results, comparison and exclusions](bench/campaign/round34/report.md).

**Bird #33 · 24/36 locally (66.7%).** Copilot CLI, mini-swe-agent each scored 29/36 on the same 12 Terminal-Bench tasks under Harbor. Bird recorded 5 fewer passes. Local bill **0.02161 USD/trial**.

| 12 terminal tasks | Bird #33 · local | Position¹ | Best of 25 · Harbor |
|---|---:|---:|---|
| Resolution | **24/36** | =14/26 | 29/36 · Copilot CLI, mini-swe-agent |
| All 3 attempts passed | **50.0 %** | =11/26 | 75.0 % · Copilot CLI |
| Overall 70/30² | **71.09** | 13/26 | 88.58 · Copilot CLI |
| USD per trial² | **0.00623** | 8/26 | 0.00273 · Mistral Vibe |
| USD per solve² | **0.00934** | 7/26 | 0.00546 · Mistral Vibe |
| Calls per trial | **31.2** | 26/26 | 12.1 · Mistral Vibe |
| Seconds per trial³ | **274.0** | 1/26 | 328.2 · Copilot CLI |

¹ Bird inserted among 25 public results on the same tasks. = means an exact tie. Descriptive order only. Different runners and stopping rules. **No official Bird rank.**

² [Estimated at board prices](bench/campaign/next24/comparison.md) using local token counts. The 70/30 index is normalized on these 26 observations. ³ Times use different clocks and machines. No speed advantage can be inferred.

[What would it take to lead?](bench/campaign/round34/frontier.md) At Bird #33’s simulated unit cost, 32/36 would lead on this slice. At 30/36, aim below $0.00504 per trial. [21 Git delivery fixtures](bench/campaign/round34/delivery/README.md) test the grader separately.

[Experiment 35 · finding missing tests](bench/campaign/round35/contrast/README.md) Two inputs separate three pairs of competing patches on synthetic fixtures. No model score.

<details><summary>Full Harness Hub · 195 tasks</summary>

| Harness Hub · 195 tasks | Bird | Best observed value | Harness |
|---|---|---:|---|
| Resolution | Unranked | 61.86 % | Claude Code |
| Overall 70/30 | Unranked | 93.08 | mini-swe-agent |
| Cost per trial | Not measured | 0.01945 USD | pi |

High effort · 585 trials per harness · 18 harnesses tied in the first resolution group · 0.1.19.

</details>

| Bird · local trials | Passed | Total USD | Seconds/trial |
|---|---:|---:|---:|
| #32 · original six | 17/18 | 0.23658 | 191.5 |
| #33 · same six | 15/18 | 0.20111 | 151.7 |
| #33 · six additions | 9/18 | 0.57675 | 396.3 |
| **#33 · all twelve** | 24/36 | 0.77786 | 274.0 |

**Expanded reference · 24 tasks.** OpenHands SDK led this development subset with 56/72 across Terminal-Bench and DeepSWE. Bird has no comparable 72-trial result.

CLI 0.1.6 flags regressions after edits and scopes an anonymous Git identity to explicit local commits in isolated repositories. Series 35 measures 0.1.4. No ranking is inferred for 0.1.6.

[25 harnesses and task scores](bench/campaign/twelve/leaderboard.md) · [Trends by benchmark](bench/campaign/trends/README.md) · [24 tasks and 25 harnesses](bench/campaign/next24/comparison.md) · [Iteration 34](bench/campaign/diagnostics34/README.md) · [Costs and method](bench/campaign/twelve/README.md) · [36 attempts](bench/campaign/twelve/trials.csv) · [Git fix](bench/campaign/git-review/README.md) · [History and Office](bench/campaign/README.md)


</details>
<!-- /bird-progress -->

## Get started

Use Python 3.11+ on Linux, macOS or WSL. To try the demo without installing a persistent command, run this once.

```bash
uvx --from git+https://github.com/dubrouarthur/Bird-Harness.git@v0.1.6 bird demo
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
