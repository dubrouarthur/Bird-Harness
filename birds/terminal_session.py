"""One interactive process, one offline Docker workspace. No saved credentials or transcripts."""
from __future__ import annotations

import contextlib
import getpass
import io
import re
import subprocess
import sys
import time
import warnings

import httpx

from birds import standalone
from birds.terminal_welcome import discard_pending


def interactive():
    return sys.stdin.isatty() and sys.stdout.isatty() and sys.stderr.isatty()


def prepare():
    """Only offer to pull a known missing image, never on a silent/noninteractive start."""
    from birds import terminal

    try:
        terminal._docker("info", "--format", "{{.ServerVersion}}")
    except FileNotFoundError:
        return terminal._failure("Install Docker Desktop or Docker Engine. Try 'bird demo' offline.")
    except (OSError, subprocess.SubprocessError):
        return terminal._failure("Start Docker, then run 'bird setup' again.")
    try:
        terminal._docker("image", "inspect", "--format", "{{.Id}}", terminal.IMAGE)
    except subprocess.CalledProcessError:
        if not interactive():
            return terminal._failure(f"Run 'docker pull {terminal.IMAGE}' or open 'bird setup' in a terminal.")
        discard_pending()
        if input(f"Download {terminal.IMAGE} from Docker Hub? [y/N] ").strip().lower() not in ("y", "yes", "o", "oui"):
            return terminal._failure("No download. Run 'bird setup' when ready.")
        print("Preparing the sandbox image…", flush=True)
        try:
            subprocess.run(["docker", "pull", terminal.IMAGE], check=True, timeout=300,
                           stdin=subprocess.DEVNULL, capture_output=True)
            terminal._docker("image", "inspect", "--format", "{{.Id}}", terminal.IMAGE)
        except (OSError, subprocess.SubprocessError):
            return terminal._failure(f"Image unavailable. Check 'docker pull {terminal.IMAGE}'.")
    except (OSError, subprocess.SubprocessError):
        return terminal._failure("Could not inspect the image. Check 'docker info'.")
    return 0


def key():
    """Do not put a prompted key into the process environment or command line."""
    from birds import terminal

    if terminal._ready():
        return standalone._resolve_auth(standalone.HF_ROUTER, isolated=False)[1]
    if not interactive():
        raise ValueError
    discard_pending()
    print("Use a Hugging Face token with Inference Providers access.\n"
          "https://huggingface.co/settings/tokens  ·  This session only.")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        token = getpass.getpass("HF token (hidden, Enter cancels) › ").strip()
    if token and not re.fullmatch(r"[!-~]+", token):
        raise ValueError
    return token


def _remember(text):
    if len(text) > 2500:
        return text[:1250] + "\n[Earlier message shortened]\n" + text[-1250:]
    return text


def _next(folder, token, plain, *, model, turn, started, incomplete):
    from birds import terminal
    from birds.terminal_welcome import _fit, _sensitive, _width, commands, filename, paste, say

    def files():
        if not folder:
            say("There were no files in the latest export.")
            return
        try:
            names = terminal._export_names(folder.name)
            if any(_sensitive(name, token) for name in names):
                raise ValueError
        except (ValueError, OSError, AttributeError, NotImplementedError):
            say("Cannot show this export safely. Review the local folder.")
            return
        say("Latest local export")
        for name in names:
            filename(name)

    discard_pending()
    print()
    if incomplete:
        say("Use /continue to request another turn. It may incur charges.")
    say("Same sandbox · /diff · /help · Enter to finish")
    while True:
        try:
            line = input(terminal._accent("› ", plain)).strip()
            draft = line == "/paste"
            if draft:
                line = paste(plain, terminal._accent)
                if not line:
                    continue
            else:
                discard_pending()
        except EOFError:
            return ""
        if draft or (line and not line.startswith("/")):
            if _sensitive(line, token):
                say("Remove possible keys before sending a task.")
                continue
            return line
        if line in ("", "/quit", "/exit"):
            return ""
        if line in ("/diff", "/diff --patch"):
            if folder:
                with contextlib.redirect_stdout(io.StringIO()) as review:
                    terminal._diff([folder.name] + (["--patch"] if line.endswith("--patch") else []))
                print(terminal._clean(review.getvalue(), token), end="")
            else:
                say("There were no files in the latest export.")
        elif line == "/files":
            files()
        elif line == "/status":
            remaining = max(0, int(started + 1750 - time.monotonic()))
            print(_fit(terminal._clean(model, token), _width()))
            say(f"Turn {turn} · " + ("incomplete" if incomplete else "reply received"))
            say(f"Sandbox time left · {remaining // 60}m {remaining % 60:02d}s" if remaining >= 30
                else "Sandbox time is up. Reopen an export with bird resume.")
            if folder:
                say("Reopen the text files later · bird resume " + folder.name)
        elif line == "/continue":
            if incomplete:
                return ("Continue the unfinished task in the current workspace. Inspect the files first, "
                        "avoid repeating completed actions and verify the result.")
            say("No unfinished turn. Type your next request.")
        elif line in ("/help", "/?"):
            say("Type a follow-up to work with the same files. Inference may incur charges.")
            options = [
                ("/status", "Show the model and time left"),
                ("/files", "List the latest local export"),
                ("/diff", "Compare it with this folder"),
                ("/diff --patch", "Inspect changed lines locally"),
                ("/paste", "Write a multiline request"),
            ]
            if incomplete:
                options.append(("/continue", "Request another turn on the unfinished task"))
            commands([*options, ("/quit", "Close the sandbox and keep local exports")])
            say("Use bird resume after closing to work from a text export.")
        elif line in ("/model", "/resume", "/add") or line.startswith(("/model ", "/resume ", "/add ")):
            say("Use /quit and start a new session to change the model or the files.")
        else:
            say("Unknown command. See /help.")


def run(worker, task, model, token, plain, *, chat, started):
    """Keep approved files in the worker across turns. Export after each explicit request."""
    from birds import terminal
    from birds.harness.guard import ToolError

    prefix = ["docker", "exec", "-i", worker]
    state = {"worker": tuple(prefix), "model": model, "history": []}
    with httpx.Client(headers={"Authorization": "Bearer " + token}, trust_env=False, follow_redirects=False) as http:
        def transport(payload, timeout):
            return standalone._post_completion(http, standalone.HF_ROUTER + "/chat/completions", payload, timeout)

        turn = 0
        while True:
            # Leave time for an export before the worker's fixed 30-minute lifetime.
            remaining = int(started + 1750 - time.monotonic())
            if remaining < 30:
                return terminal._failure("Sandbox expired. Start a new session with the files you exported.")
            turn += 1
            print(terminal._accent("Bird", plain) + f"  Turn {turn} · Working…", file=sys.stderr, flush=True)
            try:
                result = standalone.session(task, model=model, effort="default", transport=transport,
                                            prefix=prefix, seconds=min(1200, remaining), verbose=sys.stderr.isatty(),
                                            conversation=state if chat else None)
            except ToolError:
                return terminal._failure("Sandbox unavailable. Check 'bird doctor --sandbox'.")
            except (httpx.HTTPError, terminal.EndpointError, ValueError) as error:
                # A disconnected provider may leave useful changes in the worker.
                # Preserve them and wait for an explicit new request. Never resend.
                terminal._provider_failure(error)
                text = "Provider interrupted. No automatic retry. Check the current files."
                print(text, file=sys.stderr)
                code = 1
            else:
                text = terminal._clean(result["answer"], token)
                print(text)
                code = int(result["stop"] != "answer" or bool(result["outstanding"]))
            if code:
                print("Task incomplete. Review any exported files.", file=sys.stderr)
            try:
                folder = terminal._save(terminal._docker("exec", worker, "python3", "-IB", "-c", terminal._COLLECT))
            except (OSError, ValueError, TypeError, AttributeError, RecursionError, subprocess.SubprocessError):
                return terminal._failure("Export incomplete. Check free space, folder permissions and Docker.")
            if not chat:
                return code
            state["history"].extend([{"role": "user", "content": _remember(task)},
                                     {"role": "assistant", "content": _remember(text or "Incomplete.")}])
            state["history"] = state["history"][-8:]
            task = _next(folder, token, plain, model=model, turn=turn, started=started, incomplete=bool(code))
            if not task:
                return code
