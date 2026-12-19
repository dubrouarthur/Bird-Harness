# Bird in the terminal

[Overview](../README.md) · [Français](fr.md) · [Office checks](#check-an-office-file) · [Troubleshooting](#troubleshooting)

## Install

Use [uv](https://docs.astral.sh/uv/getting-started/installation/), Git and Python 3.11+. For attachments and comparisons, use Linux, macOS or WSL.

```bash
uv tool install git+https://github.com/dubrouarthur/Bird-Harness.git@v0.1.4
bird demo
```

The demo compares sample code and checks a workbook locally. It needs no Docker or API key. To try it without installing a persistent command, run the following.

```bash
uvx --from git+https://github.com/dubrouarthur/Bird-Harness.git@v0.1.4 bird demo
```

If your shell cannot find `bird`, run `uv tool update-shell` and reopen the terminal.

## Start a conversation

Start Docker with Linux containers. In a trusted project folder, run `bird`. You can also launch a session with `uvx --from git+https://github.com/dubrouarthur/Bird-Harness.git@v0.1.4 bird`.

**Inference may incur charges.** Tools run offline in Docker. The host sends requests, filenames and tool results to the model provider. Those results may contain file contents. Keep credentials, private logs and sensitive data out of prompts and attachments.

On the first request, Bird offers to download `python:3.12-slim` if needed. If no key is configured, enter a [Hugging Face token](https://huggingface.co/settings/tokens) with Inference Providers access at the hidden prompt. Bird keeps the prompted token in memory for the session. Press Enter there to cancel.

For example, if `app.py` subtracts instead of adding, type one line at a time in Bird.

```text
/add app.py
/files
Fix add(12, 30) so it returns 42. Run a test.
/diff --patch
Support numeric strings too. Test both cases.
/diff --patch
/quit
```

| When | Available commands |
|---|---|
| Before the first request | `/add path`, `/files`, `/clear` to remove all attachments, `/doctor`, `/model` or `/model org/name:provider` |
| After a reply | Type a follow-up in the same sandbox. Use `/diff` for a summary or `/diff --patch` for changed lines |
| At either prompt | `/help` for commands, `/quit` or an empty line to exit |

The default model is `Qwen/Qwen4-35B-A3B:pearl-research`. Start another session to change models or attach more files. Bird keeps the last four request and reply pairs in memory, shortening long messages. Files in the sandbox carry over between turns. Exiting removes the sandbox and leaves completed exports on disk.

## Review a result

Each reply with files creates a separate `bird-output-*` folder. Both diff commands compare **only exported paths** against the current working files. The second patch includes earlier edits if they still differ from the originals. A missing file never triggers a deletion.

From the original folder, substitute the name Bird printed.

```bash
bird diff bird-output-example
bird diff bird-output-example --patch
```

The summary works without a Git repository. The patch uses Git on temporary copies and may display sensitive code. Neither command changes files or stages anything. Exit codes are `0` for identical, `1` for differences and `2` for comparison failure. Review the export before applying or running changes.

**In VS Code**, start Bird in **Terminal → New Terminal**. In Explorer, right-click the original and choose **Select for Compare**. Right-click the exported copy and choose **Compare with Selected**.

## Run one task

```bash
bird "Create a CSV validator using Python's standard library. Run unittest."
bird -a parser.py -a test_parser.py "Fix the parser and rerun the tests."
```

Each command runs once in a fresh sandbox. In scripts, prepare the image with `bird setup` first and supply `HF_TOKEN` through your secret manager. Use `bird start --task-file request.txt` for a multiline request. Bird sends the entire UTF-8 task file as instructions. Use `-a` for files the tools should read. See `bird start --help` for model and attachment options.

## Check an Office file

```bash
bird check report.xlsx --sheet Summary --sheet Detail --charts 2
bird check presentation.pptx --slides 7 --charts 1
bird check proposal.docx --tables 2
```

`bird check` and `bird-check` inspect a saved file up to 20 MiB locally and print JSON. Use `--sheet` for each required worksheet, `--slides` for the exact slide count and `--tables` for a minimum number of native body tables containing text. `--charts` requires native charts with series, including numeric data in PowerPoint. Pictures of charts do not count. Check layout, calculations and factual accuracy separately.

## Runtime boundaries

| Area | Default Docker session |
|---|---|
| Attachments | Up to 16 distinct regular UTF-8 files, 512 KiB combined. Relative paths up to 240 characters and 12 components |
| Isolation | No project mount or external tool network. Non-root user, read-only system image, dropped capabilities |
| Resources | 1 CPU, 512 MiB RAM, 128 processes, 128 MiB workspace, 64 MiB temporary directory |
| Time | Up to 40 model steps per turn, nominally 20 minutes per turn, 30 minutes per container including time at prompts |
| Export | Up to 128 regular files and 8 MiB total per reply. Hidden entries, links, special files and unsafe paths may be skipped |

Attachment filters catch some secrets, hidden paths and links. Review selected files yourself. The standard image includes Python and its standard library. Tools cannot fetch dependencies. Interruptions and expiry can prevent export. Skipped files disappear when the container closes.

## Troubleshooting

| Symptom | Next step |
|---|---|
| Docker or image missing | Check `docker info` and run `bird setup` to prepare the image |
| Unsure whether tools work | Run `bird doctor --sandbox` to copy test files, run Python and verify the export without inference |
| Missing key in `bird doctor --json` | Check `checks.credential` separately. The sandbox test can pass even when the overall check fails for a missing key. Run `bird` for the hidden prompt |
| HTTP 401, 403, 402 or 429 | Check token scope, access to the selected model, balance and quota |
| Request timed out | Check provider usage before retrying. The previous request may have been billed |
| Export or cleanup incomplete | Check disk space and permissions. If Bird reports a container ID, inspect `docker ps` |

`bird doctor` never pulls an image or verifies provider access. Add `--json` to `bird doctor --sandbox` to inspect `checks.sandbox.status`. Diagnostics and Office checks return `0` on success, `1` on a failed check and `2` for invalid arguments.

## Prepared containers and evaluation

`bird --container my-worker --task-file request.txt` uses an existing disposable Python worker. You manage isolation, files, exports and cleanup. Avoid host mounts, secrets and external network access. For a custom HTTPS endpoint, use `--base-url` and a dedicated `BIRD_API_KEY` in a separate environment.

Reserve `--isolated` for a pre-isolated evaluation worker with a dummy metering key. This mode creates no sandbox. Never use it in a normal development shell.

[Community recipe](../bench/community/README.md) · [Evaluation protocol](../bench/README.md) · [Prior work](prior-art.md)
