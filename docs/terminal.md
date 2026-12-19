# Bird in the terminal

[Overview](../README.md) · [Français](fr.md) · [Multiline tasks](#write-a-multiline-task) · [Resume](#reopen-an-export) · [Office checks](#check-an-office-file) · [Troubleshooting](#troubleshooting)

## Install

On Linux, macOS or WSL, review the [installer](../install.sh), then run this line in your shell.

```sh
curl -qfsSL --proto '=https' https://raw.githubusercontent.com/dubrouarthur/Bird-Harness/main/install.sh | sh
```

If your shell cannot find `bird`, run `export PATH="$HOME/.local/bin:$PATH"`. Check the installed version and try the offline demo.

```sh
bird --version
bird demo
```

The demo shows a Python fix and catches a missing chart in a workbook. It removes its sample files when done. You need neither Docker nor a key. At the initial Bird prompt, `/demo` runs the same check.

The installer selects a tagged release. Run `bird --help` to check which commands your version supports. If `resume` is missing, check the installed version and the [latest installer](../install.sh) before updating.

## Start a conversation

Start Docker with Linux containers. In a trusted project folder, run `bird`. Commands starting with `/` belong at the Bird prompt. Use `/help` to see the commands available now, or `/examples` for ideas before your first task.

**Inference may incur charges.** Tools run offline in Docker. The host sends requests, filenames and tool results to the model provider. Those results may contain file contents. Keep credentials, private logs and sensitive data out of prompts and attachments.

On the first request, Bird offers to download `python:3.12-slim` if needed. If no key is configured, enter a [Hugging Face token](https://huggingface.co/settings/tokens) with Inference Providers access at the hidden prompt. Bird keeps the prompted token in memory for the session. Press Enter there to cancel.

If `app.py` subtracts instead of adding, try this example. Wait for a new prompt before typing each line. Bird leaves the originals in place.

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
| Before the first request | `/add path` selects a file, `/files` lists the selection, `/remove 2` unselects file 2, `/clear` resets the selection. `/resume` lists local exports. |
| Before the first request | `/doctor` checks local setup. `/model` shows the model. `/model org/name:provider` selects one. Try `/help files`, `/help model`, `/help paste` or `/help resume`. |
| After a reply | `/files` lists the latest export. `/diff` summarizes changes and `/diff --patch` shows changed lines. Type a follow-up to keep working in the same sandbox. |
| At either prompt | `/status` shows the current selection or the turn and sandbox time left. `/paste` starts a multiline draft. `/quit` or an empty line outside a draft ends the session. |

The default model is `Qwen/Qwen4-35B-A3B:pearl-research`. Start another session to change models or attach more files. Bird keeps the last four request and reply pairs in memory, shortening long messages. Files in the sandbox carry over between turns. Exiting removes the sandbox and leaves completed exports on disk.

## Write a multiline task

Enter `/paste` first. Paste your instructions at the draft prompt. Blank lines are preserved. On a line of its own, type `/send` to submit or `/cancel` to discard.

```text
/paste
Create a CSV validator with Python's standard library.

Test a missing column and an empty file.
Show the test results.
/send
```

In a draft, a line containing only `/send` or `/cancel` ends the draft immediately. If the task itself contains these lines, use a [task file](#run-one-task). Wait for the next prompt before entering a follow-up. Bird can discard trailing lines from the same paste.

## Continue an unfinished task

If the provider disconnects or returns an invalid reply, Bird tries to export available files before closing the sandbox. An interrupted request may have been billed. Check usage and inspect `/files` or `/diff` first.

While the conversation is open, `/status` shows the state of the last turn. When Bird offers `/continue`, entering it **requests another model turn** in the same sandbox. You can also give a more specific instruction or use `/quit` to stop. If the session has ended, use a saved export.

## Reopen an export

In the original project folder, run this in an interactive terminal.

```sh
bird resume
```

1. Choose from up to eight recent local exports. Type `/resume 1` for the first entry. You can also run `bird resume bird-output-example` from your shell with the exact folder name.
2. Check the names with `/files` and review the actual files in your editor. Use `/remove 2` to exclude file 2 or `/clear` to start fresh. The selection stays local. Neither command deletes files.
3. **Send a new instruction to confirm.** For example, type “Check the existing parser, finish the missing tests and report the results.” Bird copies the selected files into a fresh sandbox. To leave without submitting anything, type `/quit`.

Only the selected text files carry over. The previous chat, keys and running processes are not restored. Bird checks the whole export against the [attachment limits](#runtime-boundaries) before selection and checks selected files again before submission. If a file changed, clear the selection and review it again. For a mixed or oversized export, start `bird` in the export folder and use `/add` for specific eligible files.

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

Each command runs once in a fresh sandbox. In scripts, prepare the image with `bird setup` first and supply `HF_TOKEN` through your secret manager. Use `bird start --task-file request.txt` for a multiline request. Bird sends the entire regular UTF-8 task file as instructions. Avoid links and credentials. Use `-a` for files the tools should read. See `bird start --help` for model and attachment options.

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
