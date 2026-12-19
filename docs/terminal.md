# Bird from an IDE terminal

Use the **standalone** distribution with Python 3.11+ and Docker running Linux containers. In VS Code, choose **Terminal → New Terminal**. In the directory containing the standalone distribution’s `pyproject.toml`, run the following in Bash.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
docker pull python:3.12-slim
read -rsp 'Hugging Face token: ' HF_TOKEN && export HF_TOKEN
printf '\n'
bird doctor
bird start
```

In PowerShell 7.1+, use `py -m venv .venv`, `.\.venv\Scripts\Activate.ps1` and `$env:HF_TOKEN = Read-Host 'Hugging Face token' -MaskInput` in place of the Bash environment setup. Keep the token out of project files and terminal history. For a terminal already configured with `BIRD_API_KEY` or `HF_TOKEN`, skip the token prompt.

**First request.** Press Enter for the default model or type a Hugging Face model ID with an optional provider suffix. Try “Create a small Python CSV validator, add unit tests using unittest, run them and report what passed.” The provider can charge for inference. `bird doctor` only checks the local setup and the presence of the credential variable. It does not validate the token or call a model.

For scripts, supply a model and a single request or a UTF-8 task file.

```bash
bird start --model Qwen/Qwen4-35B-A3B:pearl-research "Write hello.py and test it with unittest."
bird start --task-file request.txt
bird --version
```

Each `start` opens an empty, temporary workspace. The agent has no access to the project open in the IDE. Docker uses a non-root user, a read-only system image, private temporary storage, a 512 MiB memory limit and no external network. Bird sends the request and tool results to the model provider from the host. Include only content you may share. The launcher never pulls the image automatically.

After a completed request, use VS Code’s Explorer to inspect the new `bird-output-*` directory in the terminal’s working directory. Bird exports up to 128 regular files and 8 MiB total. It excludes links, special files, hidden entries, dependency caches and unsafe names. Excluded files disappear with the worker. Cancellation and failures can discard the workspace. Review generated code before running it.

**Existing disposable container.** For a prepared project, the original CLI accepts `bird --container my-worker --task-file request.txt`. This worker must already be running with Python 3 and a safe working directory. Use a disposable worker without secrets, host bind mounts or network access. The caller manages isolation, retrieval and removal in this mode. Reserve `--isolated` for the Harbor evaluation adapter.

[VS Code integrated terminal](https://code.visualstudio.com/docs/terminal/basics) · [Docker run options](https://docs.docker.com/reference/cli/docker/container/run/)
