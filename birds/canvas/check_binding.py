"""Bounded negative signals on changed Python files. Never attest a pass or run code."""

from __future__ import annotations

import ast
import hashlib
import re
from pathlib import PurePosixPath

_FUNCS = (ast.FunctionDef, ast.AsyncFunctionDef)
_TEST_COMMAND = re.compile(
    r"(?:(?:python[0-9.]*) (?:-B )?-m )?(?:pytest|unittest(?: discover)?)"
    r"(?: (?:-q|-v|-vv|--quiet|--verbose|--disable-warnings))*"
)
_LOCAL = (
    "The requested tests remain unverified. A saved test calls a local definition "
    "with the same name as a changed function. Verify the behavior through the real "
    "module. Preserve the expected result and any intentional reference implementation."
)


def full_python_command(command, directory):
    """Classify root suite scope independently of permission to repeat the command."""
    return directory in (None, "", ".") and bool(_TEST_COMMAND.fullmatch(command or ""))


def _full_python_row(row):
    return row.get("full_python") is True or full_python_command(row.get("command"), row.get("directory"))


def _fingerprint(name):
    return hashlib.sha256(name.encode("utf-8")).digest()


def _overlap_names(source, test):
    """Match only direct calls inside a Python assertion or a unittest assertion."""
    if (
        not isinstance(source, str)
        or not source
        or len(source) > 32768
        or source.count("\n") > 1000
        or source.count("def ") > 96
        or sum(not c.isalnum() and not c.isspace() for c in source) > 2000
    ):
        return set()
    try:
        tree = ast.parse(source)
    except (ValueError, SyntaxError, RecursionError, OverflowError):
        return set()
    declared = {
        x.name
        for x in tree.body
        if isinstance(x, _FUNCS)
        and not (x.decorator_list or x.name.startswith(("test", "_")))
    }
    if not test:
        return {_fingerprint(x) for x in declared}
    if not declared:
        return set()
    # Mixed reference/production tests, dynamic lookups and mocks need review
    # by the model. Do not infer substitution from the same identifier alone.
    for node in ast.walk(tree):
        if isinstance(node, (ast.Global, ast.Nonlocal)) or (
            isinstance(node, ast.Name)
            and node.id in {"globals", "locals", "vars", "exec", "eval", "__import__"}
        ):
            return set()
        if isinstance(node, ast.ImportFrom) and (
            node.level or node.module not in ("unittest", "pytest", "__future__")
        ):
            return set()
        if isinstance(node, ast.Import) and any(
            x.name not in ("unittest", "pytest") for x in node.names
        ):
            return set()
        if (
            isinstance(node, ast.Name)
            and node.id in declared
            and not isinstance(node.ctx, ast.Load)
        ):
            return set()
        if isinstance(node, ast.arg) and node.arg in declared:
            return set()
    invoked = set()
    for entry in tree.body:
        for unit in entry.body if isinstance(entry, ast.ClassDef) else [entry]:
            if (
                not isinstance(unit, _FUNCS)
                or not unit.name.startswith("test")
                or unit.decorator_list
            ):
                continue
            for stmt in unit.body:
                if isinstance(stmt, ast.Assert):
                    expr = stmt.test
                elif (
                    isinstance(stmt, ast.Expr)
                    and isinstance(stmt.value, ast.Call)
                    and isinstance(stmt.value.func, ast.Attribute)
                    and isinstance(stmt.value.func.value, ast.Name)
                    and stmt.value.func.value.id == "self"
                    and stmt.value.func.attr.startswith("assert")
                ):
                    expr = stmt.value
                else:
                    continue
                for call in ast.walk(expr):
                    if (
                        isinstance(call, ast.Call)
                        and isinstance(call.func, ast.Name)
                        and call.func.id in declared
                    ):
                        invoked.add(_fingerprint(call.func.id))
    return invoked


class BindingReview:
    """Short-lived hints. Only retain hashes. A new session starts empty."""

    def __init__(self):
        self._by_file = {}
        self._revision = None
        self._warned = False

    def observe(self, before, head, *, saved=None):
        if not head or self._revision != before or (head != before and not saved):
            self._by_file.clear()
        self._revision = head
        if not head or not saved:
            return
        key, path, source = saved
        self._by_file.pop(key, None)
        leaf = PurePosixPath(path).name
        if not leaf.endswith(".py") or len(self._by_file) >= 64:
            return
        test = leaf.startswith("test") or leaf.endswith("_test.py")
        names = _overlap_names(source, test)
        if names:
            self._by_file[key] = (test, names)

    def issue(self, head, row):
        if (
            not head
            or self._revision != head
            or row.get("head") != head
            or row.get("confirmed_summary") is not True
            or row.get("status") != "ok"
            or not _full_python_row(row)
        ):
            return ""
        return _LOCAL if self._collision() else ""

    def _collision(self):
        source, test = set(), set()
        for is_test, names in self._by_file.values():
            (test if is_test else source).update(names)
        return bool(source & test)

    def save_hint(self):
        """One observation on an existing save. Never schedule an additional action."""
        if self._warned or not self._collision():
            return ""
        self._warned = True
        return (
            "A test calls its own function with the same name as a changed function. "
            "Check whether the assertion exercises the actual implementation. "
            "Preserve intentional test doubles and the expected value."
        )


def full_requested(text):
    """Only direct requests for a complete suite. No execution instructions."""
    return bool(
        re.search(
            r"(?:^|[.!?;] |\b(?:and|puis|et|then) )"
            r"(?:(?:please )?(?:run|rerun|execute) (?:all (?:the )?|(?:the )?(?:full|entire|complete) )"
            r"(?:(?:pytest|unittest)(?: tests?| suite| test suite)?|tests?|test suite)"
            r"|(?:lance|exécute|relance) (?:tous les tests|toute la suite de tests|la suite complète)"
            r"(?: (?:pytest|unittest))?)"
            r"(?=$|[.!?;,]| (?:and|then|et|puis) )",
            " ".join(text.lower().replace(chr(96), "").split()),
        )
    )


def selection_gap(rows):
    """A narrow Python invocation cannot alone establish an explicit full-suite request."""
    if (
        rows
        and all(row.get("runner", "").endswith(("pytest", "unittest")) for row in rows)
        and not any(_full_python_row(row) for row in rows)
    ):
        return (
            "The requested tests remain unverified. Only a selected or unconfirmed Python test scope "
            "was observed. Verify the full requested suite if permitted, or report its missing coverage."
        )
    return ""
