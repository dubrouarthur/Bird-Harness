"""One local prompt. Only a submitted task returns control to the model launcher."""
from __future__ import annotations

import os
import re
import shutil
import sys
import textwrap
import unicodedata

_NAME = r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*"
_MODEL = re.compile(rf"(?:{_NAME}/)?{_NAME}(?::{_NAME})?")
_CREDENTIAL = re.compile(r"(?i)(?<![a-z0-9])(?:hf_|gh[pousr]_|github_pat_|sk-|xox[baprs]-)[\w-]{10,}"
                         r"|(?:AKIA|ASIA)[A-Z0-9]{16}")
REOPEN_FAILED = ("Cannot reopen this export. Use a bird-output-* folder here with up to 16 regular "
                 "UTF-8 files (512 KiB total). Check for links, binary files or private data.")

_HELP = (
    ("/add path", "Attach one text file"),
    ("/files", "Review the selected files"),
    ("/remove N", "Unselect a file by number"),
    ("/clear", "Remove all attachments"),
    ("/resume", "Browse recent local exports"),
    ("/model [id]", "Show or change the model"),
    ("/paste", "Write a multiline task"),
    ("/status", "Check this selection"),
    ("/doctor", "Check Docker and key setup"),
    ("/examples", "Show sample requests"),
    ("/demo", "Try Bird offline, no key needed"),
    ("/quit", "Exit without sending"),
)
_TOPICS = {
    "files": "Use /add src/main.py or /add data/May sales.csv. Select up to 16 UTF-8 files, "
             "512 KiB total. Avoid links, hidden files and secrets. Use /files and /remove N to review.",
    "resume": "Use /resume to find local exports, then /resume 1 or /resume bird-output-example. "
              "Only reviewed text files can go into a new sandbox. Chat and keys are never restored. "
              "Use /clear to start fresh.",
    "model": "Use /model to see the current model or /model org/name:provider to change it for this session. "
             "When prompted, enter a Hugging Face key privately. Never paste it into a task.",
    "paste": "Use /paste to enter multiple lines, including blank lines. Finish with /send or "
             "discard with /cancel on its own line.",
}


def _sensitive(text, token=""):
    from birds.terminal import _SENSITIVE_DATA, _contains_basic_auth

    keys = (token, os.getenv("HF_TOKEN", "").strip(), os.getenv("BIRD_API_KEY", "").strip())
    return bool(re.search(r"[\x00-\x08\x0b\x0e-\x1f\x7f-\x9f]", text)
                or any(key and key in text for key in keys)
                or _CREDENTIAL.search(text) or _SENSITIVE_DATA.search(text) or _contains_basic_auth(text))


def _valid_model(model):
    return bool(model and len(model) <= 256 and ".." not in model and _MODEL.fullmatch(model)
                and not _sensitive(model))


def _width():
    return max(16, min(88, shutil.get_terminal_size().columns))


def _fit(text, width):
    """Truncate only the displayed identifier, accounting for wide characters."""
    def cells(c):
        return 2 if unicodedata.east_asian_width(c) in ("W", "F") else 1

    if sum(map(cells, text)) <= width:
        return text
    used = 0
    for i, char in enumerate(text):
        used += cells(char)
        if used >= width:
            return text[:i] + "…"
    return text


def say(text):
    """Wrap trusted interface copy. Never reflow user or model text."""
    width = _width()
    for line in text.split("\n"):
        print(textwrap.fill(line, width=width, break_on_hyphens=False))


def filename(name, number=None):
    """Keep distinct file names distinguishable, even on narrow terminals."""
    prefix = f"  {number}. " if number is not None else "  "
    indent = " " * len(prefix)
    cells = len(prefix)
    width = _width()
    line = prefix
    for char in name:
        size = 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1
        if cells + size > width:
            print(line)
            line, cells = indent, len(indent)
        line += char
        cells += size
    print(line)


def commands(rows):
    width = _width()
    pad = max(len(option) for option, _ in rows)
    for option, hint in rows:
        if width >= pad + 23:
            prefix = f"  {option:<{pad}}  "
            print(textwrap.fill(hint, width, initial_indent=prefix, subsequent_indent=" " * len(prefix)))
        else:
            say(option)
            print(textwrap.fill(hint, width, initial_indent="  ", subsequent_indent="  "))


def discard_pending():
    """Prevent pasted trailing lines from submitting or authorizing another action."""
    if sys.stdin is not sys.__stdin__ or not sys.stdin.isatty() or os.name != "posix":
        return
    try:
        import termios
    except ImportError:
        raise EOFError from None
    try:
        termios.tcflush(sys.stdin, termios.TCIFLUSH)
    except (termios.error, OSError, ValueError):
        raise EOFError from None


def paste(plain, accent):
    say("Multiline task · /send to submit or /cancel to discard on its own line.")
    lines = []
    while True:
        line = input(accent("… ", plain))
        if line in ("/cancel", "/send"):
            discard_pending()
        if line == "/cancel":
            say("Draft discarded.")
            return ""
        if line == "/send":
            task = "\n".join(lines)
            if task.strip():
                return task
            say("Empty draft. Nothing sent.")
            return ""
        lines.append(line)


def prompt(*, plain: bool, model: str, attachments: list[str], doctor, validate, accent,
           exports=None, browse=False) -> tuple[str, str, list[str]] | None:
    """Only explicit tasks reach the launcher. Local commands never trigger inference."""
    def checked(paths):
        try:
            if any(not p.isprintable() or _sensitive(p) for p in paths):
                raise ValueError
            validate(paths)
        except (ValueError, OSError):
            say("Attachment refused. Check for changes or private data. Use /clear to reset.")
            return False
        return True

    def count():
        return f"{len(files)} file" + ("" if len(files) == 1 else "s") + " selected"

    def review():
        if not files:
            say("No files selected. Use /add path.")
        elif checked(files):
            for i, path in enumerate(files, 1):
                filename(path, i)
            say(count() + " · /remove N or /clear")

    def restored():
        say("New sandbox · files only. No chat or keys restored. Review before sending.")
        review()

    def recent():
        try:
            options = exports.browse() if exports is not None else []
        except OSError:
            say("Cannot list local exports. Check folder access.")
            return
        if not options:
            say("No recent exports here. Use /clear to start fresh.")
            return
        say("Local exports · newest first")
        for i, name in enumerate(options, 1):
            filename(name, i)
        say("Use /resume 1 to review the first export.")

    def reset():
        nonlocal browse
        files.clear()
        if exports is not None:
            exports.clear()
        browse = False

    files = list(attachments)
    valid = _valid_model(model)
    if valid and len(model) + 9 <= _width():
        print(accent("Bird", plain) + "  ·  " + model)
    else:
        print(accent("Bird", plain))
        if valid:
            print(_fit(model, _width()))
        else:
            say("Choose a model with /model id.")
    say("Docker tools run offline. Exports stay here in bird-output-* folders.")
    say("Your provider receives the task, names and tool output, including any file data it contains. "
        "Inference may incur charges.")
    if exports is not None and not any(os.getenv(k, "").strip() for k in ("BIRD_API_KEY", "HF_TOKEN")):
        say("No key yet? Use /demo or enter one privately after your task.")
    print()
    if exports is not None and exports.folder:
        restored()
    elif browse:
        recent()
    elif files and checked(files):
        say(count() + " · /files to review")
    else:
        say("Try /add main.py or /resume for past work.")
    say("Type a task · /help · Enter cancels")
    while True:
        line = input(accent("› ", plain)).strip()
        if line != "/paste" or browse:
            discard_pending()
        if not line:
            return None
        if not line.startswith("/") or line == "/paste":
            if browse:
                say("Choose /resume N first or /clear to start fresh.")
                continue
            if line == "/paste":
                line = paste(plain, accent)
                if not line:
                    continue
            if not valid:
                say("Choose a model with /model org/name:provider.")
            elif _sensitive(line):
                say("Remove possible keys before sending a task.")
            elif not files or checked(files):
                return line, model, files
            continue

        command, *args = line.split(maxsplit=1)
        if command in ("/help", "/?"):
            if args:
                say(_TOPICS.get(args[0].lstrip("/"), "Try /help files, /help model, /help resume or /help paste."))
            else:
                commands(_HELP)
                say("Use /help files, /help model or /help resume for details. Try bird demo in your shell without a key.")
        elif command == "/model":
            if args:
                if not _valid_model(args[0]):
                    say("Invalid model. Try /model org/name:provider.")
                    continue
                model, valid = args[0], True
            if valid:
                print(_fit(model, _width()))
            else:
                say("Choose a model with /model org/name:provider.")
        elif command == "/add":
            if browse or (exports is not None and exports.folder):
                say("Use /clear before attaching files from another folder.")
                continue
            if not args:
                say("Use /add path, e.g. /add data/May sales.csv")
                continue
            path = args[0]
            if len(path) >= 2 and path[0] == path[-1] and path[0] in ('"', "'"):
                path = path[1:-1]
            if checked([*files, path]):
                files.append(path)
                say(count())
        elif command == "/remove":
            if not args or not re.fullmatch(r"[1-9][0-9]?", args[0]) or int(args[0]) > len(files):
                say("Use /files, then /remove N with a file number.")
                continue
            files.pop(int(args[0])-1)
            if not files:
                reset()
            say(count())
        elif command == "/resume" and exports is not None:
            if files:
                say("Use /clear before switching to an export.")
            elif not args:
                browse = True
                recent()
            else:
                try:
                    files = exports.select(args[0])
                except (ValueError, OSError):
                    browse = True
                    say(REOPEN_FAILED)
                    continue
                browse = False
                restored()
        elif args:
            say("Unexpected argument. See /help.")
        elif command == "/files":
            review()
        elif command == "/clear":
            reset()
            say("Selection cleared. Files on disk are intact.")
        elif command == "/doctor":
            doctor()
        elif command == "/demo":
            from birds import terminal_local

            terminal_local.demo([], plain)
        elif command == "/examples":
            say("Write a CSV validator and test missing columns.\n"
                "Review the attached code and fix one failing test.")
        elif command == "/status":
            if valid:
                print(_fit(model, _width()))
            say(count() + " · no task sent")
            say("Key configured locally. Access untested." if any(
                os.getenv(k, "").strip() for k in ("BIRD_API_KEY", "HF_TOKEN"))
                else "Enter a key privately when prompted.")
        elif command in ("/quit", "/exit"):
            return None
        else:
            say("Unknown command. See /help.")
