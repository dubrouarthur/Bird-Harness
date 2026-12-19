# Bird in the terminal

[Overview](../README.md) · [Français](fr.md) · [Office checks](#check-an-office-file) · [Troubleshooting](#troubleshooting)

This guide covers the standalone CLI in v0.1.2. It works in a regular terminal or the integrated terminal of an editor. The launcher runs one task per disposable container.

## Install

Use Python 3.11 or newer, [uv](https://docs.astral.sh/uv/getting-started/installation/) and Git. For `--attach` and `bird diff` use Linux, macOS or WSL. These commands rely on file operations that let Bird open paths without following symbolic links.

```bash
uv tool install git+https://github.com/dubrouarthur/Bird-Harness.git@v0.1.2
bird --version
bird --help
```

If the shell cannot find `bird`, run `uv tool update-shell` and reopen the terminal. To install from a source checkout instead, run `uv tool install .` in the directory containing `pyproject.toml`.

## Set up VS Code

1. Open a trusted project in VS Code. On Windows, use a WSL window for attachments and comparisons.
2. Select **Terminal → New Terminal**. Run `pwd` in Bash to check the working directory. Relative input paths and the output folder start here.
3. For agent tasks, start Docker with Linux containers. Run the following in the same terminal. The token prompt is hidden. Skip it if `HF_TOKEN` is already available.
4. After the run, expand the new `bird-output-*` folder in Explorer. Right-click a source file and choose **Select for Compare**. Right-click its exported counterpart and choose **Compare with Selected**.

```bash
docker pull python:3.12-slim
read -rsp 'Hugging Face token > ' HF_TOKEN && export HF_TOKEN
printf '\n'
bird doctor
```

The token needs Hugging Face Inference Providers access. In PowerShell 7.1 or later, use `$env:HF_TOKEN = Read-Host 'Hugging Face token' -MaskInput`. Keep tokens out of settings, task files, source control and command history. Use `unset HF_TOKEN` in Bash when finished.

[VS Code terminal](https://code.visualstudio.com/docs/terminal/basics) · [VS Code file comparison](https://code.visualstudio.com/docs/editing/codebasics#_compare-files) · [VS Code with WSL](https://code.visualstudio.com/docs/remote/wsl)

## Check the setup

```bash
bird doctor
bird doctor --json
```

These commands check for a credential variable, query the active Docker daemon and inspect its local image. They never pull an image or send a model request. A present key may still lack credit or access to a model.

The JSON output is a single object with `ok`, `version`, `python` and `checks`. Each of `checks.credential`, `checks.docker` and `checks.image` has a `status` and a human-readable `detail`. Use the status for automation. A failed Docker check marks the image check `skipped`.

```bash
if bird doctor --json > bird-doctor.json; then
  printf '%s\n' 'Local prerequisites available'
else
  cat bird-doctor.json
fi
```

Use `bird --no-color doctor` or set `NO_COLOR=1` for plain output. Redirected output and `TERM=dumb` also disable launcher colors.

## Run one task

**Model requests may be billable.** The host sends the task and tool results to the model provider. A sandbox with no external network can still return source code to the host through those results.

```bash
bird start
```

Press Enter at the model prompt for `Qwen/Qwen4-35B-A3B:pearl-research`, or enter a Hugging Face model ID with an optional provider suffix. Leave the task blank to cancel before Docker starts. With an interactive terminal, `bird` opens the same prompt. With redirected input, `bird` shows help.

For scripts, pass a task or the path to a UTF-8 task file. Each command below starts its own run.

```bash
bird start --model Qwen/Qwen4-35B-A3B:pearl-research \
  "Create a Python CLI that sums a column in a CSV file. Test an empty file with unittest."
bird start --task-file request.txt
```

Bird reads the full task file as instructions. Keep private data out of it. The task file does not become a file in the sandbox. Model availability depends on the provider.

## Work on existing files

From your project root, name each file explicitly. The standard image has Python and its standard library. Include the modules and tests needed to reproduce the issue. Choose a prepared worker if the task needs other runtimes or installed dependencies.

```bash
bird start --attach parser.py --attach test_parser.py \
  "Run python -m unittest. Fix the parser, add a case for quoted commas, then rerun the tests."
```

Bird validates the entire list before starting Docker. It reads the originals without writing to them, then copies the bytes to the empty workspace under the same relative paths. The initial request lists the attached names. Tool results may later include their contents. Bird instructs the model to treat the attachments as untrusted data.

| Input rule | Limit |
|---|---|
| Selection | Up to 16 distinct regular files under the current folder |
| Content | UTF-8 text, 512 KiB total across all files |
| Paths | Relative paths, at most 12 components and 240 characters |
| Refused | Hidden or sensitive paths, links, special files, duplicates and some secret patterns |

The filter is heuristic. Review each file yourself. Exclude credentials, private keys, production logs, personal data and anything you lack permission to share. Do not select an untrusted repository wholesale.

## Review a result

When the run returns files, Bird prints an output directory. Stay in its parent folder and replace the example name with that directory. A full path works if the directory is an immediate child.

```bash
bird diff bird-output-example
bird diff bird-output-example --patch
```

The summary compares file bytes against the current working tree, including edits made since the run began. It lists added, modified and identical paths. Files absent from the export are ignored. The summary requires neither Git metadata nor a model key.

`--patch` asks Git to compare checked, temporary snapshots. External diff drivers, text conversion and inherited Git repository settings are disabled. The output omits recognized binary and sensitive content. It can still expose source text. Review it in a private terminal. The command never stages, applies, commits or deletes changes.

| `bird diff` exit | Meaning |
|---|---|
| `0` | All compared files are identical |
| `1` | At least one file is new or modified |
| `2` | The export is empty, unsafe, invalid, over the limits or unavailable, or patch generation failed |

A change is an expected result. Account for exit `1` in scripts using `set -e`. Compare at most 128 exported files and 8 MiB per side. Exported work may include unchanged copies of input files. Inspect new code and run your own tests before accepting edits.

## Check an Office file

```bash
bird check report.xlsx --sheet Summary --sheet Detail --charts 2
bird check presentation.pptx
bird check proposal.docx
```

`bird-check` is an equivalent entry point. The checker reads a local XLSX, PPTX or DOCX up to 20 MiB and prints one JSON result with `ok`, `format`, `code` and `message`. It checks package integrity and supported visible content, without sending the file to a provider. It does not execute embedded scripts.

For Excel, repeat `--sheet` for each required worksheet and use `--charts` for a minimum number of native charts containing a series. A screenshot of a chart cannot meet that requirement. Visual overlap, factual accuracy, spreadsheet arithmetic and translation quality still require separate review.

## Runtime boundaries

| Area | Default `bird start` behavior |
|---|---|
| Isolation | Non-root Linux user, read-only system image, dropped capabilities, no host project mount |
| Network | Docker network disabled for tools. The host contacts the model provider |
| Resources | 1 CPU, 512 MiB RAM, 128 processes, 128 MiB temporary workspace and 64 MiB temporary directory |
| Shell | 60 seconds by default, up to 300 seconds per command |
| Session | 40 model steps and a nominal 20-minute limit. Docker worker lifetime capped at 30 minutes |
| Export | Up to 128 regular files, 8 MiB combined. Hidden entries, links, special files and unsafe names are skipped |

The worker is disposable. Cancellation, transfer errors or a failed request can leave no export. Files skipped during export disappear when the worker is removed. If cleanup cannot be confirmed, inspect `docker ps` for the reported container ID. The launcher never pulls the image automatically.

## Troubleshooting

| Symptom | Next step |
|---|---|
| Missing or unreachable Docker | Run `docker info` and check the active Docker context. Use Linux containers. |
| Image unavailable | Run `docker pull python:3.12-slim` in the same Docker context. |
| Attachment refused | Check file types, permissions, names, links, combined byte size and potentially sensitive content. |
| HTTP 401 or 403 | Check the token scope and access to the selected model. |
| HTTP 402 or 429 | Check the provider balance or quota before retrying. |
| Request timed out | Check provider usage. The previous request may have been billed. |
| Export incomplete | Check disk space and folder permissions. Inspect any files that made it to disk. |
| `bird check` fails | Read the JSON code and inspect the saved file. Check required sheets and chart counts. |

`bird doctor` and `bird check` return `0` for success, `1` for a failed check and `2` for invalid arguments. `bird start` can return `1` for an unfinished run, `2` for usage errors and `130` for interruption. Read the report before using the files.

## Prepared containers and evaluation

```bash
bird --container my-worker --task-file request.txt
bird --container my-worker --help
```

The direct adapter expects an existing, disposable worker with Python 3 and a safe working directory. The caller manages isolation, inputs, outputs and cleanup. Avoid host mounts, secrets and external network access. The automatic export and `--attach` workflow belong to `bird start`.

For custom HTTPS endpoints use the direct adapter with `--base-url` and a dedicated `BIRD_API_KEY`. The official Hugging Face router uses `HF_TOKEN` preferentially. Keep each credential bound to the intended service.

Reserve `--isolated` for a pre-isolated evaluation worker with a dummy metering key. This mode runs tools in the process environment and creates no sandbox. Never use it in a normal development shell. The [community recipe](../bench/community/README.md) describes the external supervisor, proxy and trial limits.

[Docker container options](https://docs.docker.com/reference/cli/docker/container/run/) · [Evaluation protocol](../bench/README.md) · [Prior work and method](prior-art.md)
