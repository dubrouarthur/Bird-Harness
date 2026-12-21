"""Recognize small groups of independent inspections for serial dispatch.

This checks proposal syntax only. The worker must still enforce permissions,
resolve paths and run each call under the normal sandbox and tool policies.
"""

import re

_FIXED = {"pwd", "ls", "git status", "git status --short", "git diff --stat", "git diff --check"}
_PATH = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]*(?:/[A-Za-z0-9_][A-Za-z0-9_.-]*)*")
_SENSITIVE = re.compile(
    r"secret|credential|password|passwd|passphrase|token|private[-_]?key|api[-_]?key|access[-_]?key"
    r"|(?:^|[./_-])(?:env|auth|ssh|aws|netrc|pem|p12|pfx|key|keyfile|keystore|kubeconfig|"
    r"id_(?:rsa|dsa|ecdsa|ed25519)|prompt|evaluator)(?:[./_-]|$)",
    re.IGNORECASE,
)
_WORDS = re.compile(r"[A-Za-z0-9_]+(?: [A-Za-z0-9_]+)*")
_LINES = re.compile(r"([1-9][0-9]{0,5})(?:,([1-9][0-9]{0,5}))?p")


def _path(value):
    return (type(value) is str and 0 < len(value) <= 160 and ".." not in value
            and _PATH.fullmatch(value) is not None and not _SENSITIVE.search(value))


def _words(value):
    return (type(value) is str and 0 < len(value) <= 128
            and _WORDS.fullmatch(value) is not None and not _SENSITIVE.search(value))


def _command(command):
    if type(command) is not str or len(command) > 320:
        return False
    if command in _FIXED:
        return True
    # Match the original spelling. A general shell parser could normalize
    # escapes or substitutions that the worker's shell would still interpret.
    prefix, _, path = command.rpartition(" ")
    if not _path(path):
        return False
    if prefix in ("ls", "cat"):
        return True
    if re.fullmatch(r"(?:head|tail) -n [1-9][0-9]{0,4}", prefix):
        return True
    op, sep, argument = prefix.partition(" -n ")
    if not sep or op not in ("sed", "rg", "grep"):
        return False
    if len(argument) >= 2 and argument[0] in ("'", '"') and argument[-1] == argument[0]:
        argument = argument[1:-1]
    elif " " in argument:
        return False
    if op == "sed":
        span = _LINES.fullmatch(argument)
        return bool(span and (span[2] is None or int(span[1]) <= int(span[2])))
    return _words(argument)


def _inspection(call):
    if type(call) is not dict or set(call) != {"name", "arguments"}:
        return False
    args = call["arguments"]
    if type(args) is not dict:
        return False
    if call["name"] == "project_run":
        return set(args) == {"command"} and _command(args["command"])
    if call["name"] != "project_read" or set(args) - {"path", "start", "to_line", "find"}:
        return False
    start = args.get("start", 1)
    end = args.get("to_line", start)
    return (_path(args.get("path")) and type(start) is int and type(end) is int
            and 1 <= start <= end and ("find" not in args or _words(args["find"])))


def inspection_batch(admitted):
    """Return True only when the entire validated proposal fits the grammar."""
    return (type(admitted) is list and 2 <= len(admitted) <= 3
            and all(_inspection(call) for call in admitted)
            and all(call not in admitted[:i] for i, call in enumerate(admitted)))
