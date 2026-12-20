![Bird Harness. Run code in isolation. Review every change.](docs/banner.svg)

**Bird Harness** edits and tests a copy of your code in Docker. Review each change before applying it. [Français](docs/fr.md) · [Terminal & VS Code](docs/terminal.md) · [Results](bench/campaign/random20/scores.md)

[Install Bird 0.1.7](install.sh) on Linux, macOS or WSL

```sh
curl -qfsSL --proto '=https' https://raw.githubusercontent.com/dubrouarthur/Bird-Harness/main/install.sh | sh
```

Try `bird demo` offline without Docker or a key. If needed, run `export PATH="$HOME/.local/bin:$PATH"`. For live tasks, start Docker and run `bird`. Inference may incur charges. [Quick start](#get-started)

Use `/paste` for several lines, then `/send` to submit or `/cancel` to discard. To [pick up earlier work](docs/terminal.md#reopen-an-export), run `bird resume`, select an export and review the files before sending a new task.

<!-- bird-progress -->
## Bird 86 → 87 · Paired trials · Qwen4-35B-A3B

**10/195 tasks observed (5.13%) · 3/195 complete (1.54%) · 16/585 trials per version.** Local snapshot. No official rank.

The development panel targets 20 tasks × 3 attempts. 16/60 pairs have verdicts, including 3/20 tasks with all three attempts.

| Suite | Tasks | Bird 86 · score · rank | Bird 87 · score · rank | Best public score here |
|---|---:|---:|---:|---:|
| Terminal-Bench 2.1 | 5/87 | 80.0% · =1/26 | 40.0% · =14/26 | 80.0% |
| DeepSWE 1.1 | 5/108 | 0.0% · =23/26 | 0.0% · =23/26 | 80.0% |
| Macro | 10/195 | 40.0% · =10/26 | 20.0% · =25/26 | 73.3% |

Each version faces 25 public harnesses on the same trials. = indicates a tie. 10 → 6 passes. 1094 → 1388 model calls. Bird uses a different provider. Tasks receive equal weight within each suite.

[Results, ties and costs](bench/campaign/random20/paired88.md) · [Code audit](bench/campaign/random20/competitors88.md)

<details><summary>Paired chart</summary>

![Paired scores](bench/campaign/random20/paired88.svg)

</details>

### Exploratory runs

Graded attempts only. Different subsets, no ranking. Bird 90 tests an optional offline branch policy. The baseline uses the same slots where available.

| Version | Suite | Passes | Calls | Bird 86 on paired slots | Calls 86 |
|---|---|---:|---:|---:|---:|
| [Bird 89](https://github.com/dubrouarthur/Bird-Harness/tree/dddfe16859a2c077dad92f8adb2c336b1f3637cd) | Terminal-Bench 2.1 | 3/3 | 138 | 3/3 | 67 |
| [Bird 89](https://github.com/dubrouarthur/Bird-Harness/tree/dddfe16859a2c077dad92f8adb2c336b1f3637cd) | DeepSWE 1.1 | 0/2 | 660 | — | — |
| [Bird 90](https://github.com/dubrouarthur/Bird-Harness/tree/107d6fb2d50fde265ebb4198a84a4756efce925e) | DeepSWE 1.1 | 0/2 | 390 | 0/2 | 267 |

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
<!-- /bird-progress -->

## Get started

Use Python 3.11+ on Linux, macOS or WSL. To try the demo without installing a persistent command, run this once.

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
