"""Small, turn-local ledger for the classic project_run loop.

A command's exit code is a process observation, not a proof of correctness.
Only the same foreground suite, in the same directory, can retire a failed
observation. A change of revision makes every earlier pass stale. Keep this
outside the transcript so context reduction cannot silently lose a failure.
"""

from __future__ import annotations

import hashlib
import json
import re
import shlex

from .check_binding import full_python_command

MAX_CHECKS = 12
# Allow one footer inside the 384-entry per-generation read fingerprint bound.
MAX_NATIVE_ROWS = 383
# A long, isolated repository session can observe additional scopes. The
# extra slots are metadata only. They cannot acquire command replay authority.
REPOSITORY_CHECKS = 128
# Recognition is deliberately wider than automatic replay. Store no output,
# command arguments or path for commands outside the small replay grammar.
_SUITE = re.compile(
    r"^(?:[\w./-]+/)?(?P<runner>(?:python[\d.]*\s+(?:-[BIq]+\s+)*-m\s+)?(?:pytest|unittest)|"
    r"node\s+--test|(?:npm|pnpm|yarn|bun)\s+(?:run\s+)?test(?::unit)?|"
    r"(?:(?:npx|pnpm\s+exec|yarn)\s+)?(?:jest|vitest|mocha)|"
    r"(?:go|cargo|dotnet|deno|make)\s+test|python3?\s+(?:test|check)\.py)(?=\s|$)")
# Only an optional env and unquoted literal assignments or a simple reference.
# No shell evaluation, no value lookup. An expansion needs additional evidence.
_KEY = r"[A-Za-z_][A-Za-z0-9_]*"
_ASSIGN = rf"{_KEY}=(?:[A-Za-z0-9_./:+,@%-]*|\$(?:{_KEY}|\{{{_KEY}\}}))[ \t]+"
_ENV = re.compile(rf"^(?:env[ \t]+(?:{_ASSIGN})*|(?:{_ASSIGN})+)")
# Observe a literal directory prefix only. Never convert it to an executable
# receipt or merge it with a directory argument (shell CDPATH may differ).
_CD_SUITE = re.compile(
    r"""^cd[ \t]+(?:--[ \t]+)?(?P<path>[\w./-]{1,256}|'[\w ./-]{1,256}'|"[\w ./-]{1,256}")[ \t]*&&[ \t]*""")
_POS_PYTEST = re.compile(r"(?m)^[ \t=]*[1-9]\d* passed(?:, [1-9]\d* (?:warnings?|skipped|deselected|xfailed))*"
                         r"(?: in [\d.]+s)?[ \t=]*\r?$")
_POS_NODE = re.compile(r"(?m)^#[ \t]+pass[ \t]+[1-9]\d*[ \t]*\r?$")
_NEGATIVE = re.compile(r"(?im)(?:\b[1-9]\d* (?:failed|errors?)\b|^(?:not ok\b|#\s+fail\s+[1-9]|Traceback \())")


def _positive_summary(runner: str, output: str) -> bool:
    if _NEGATIVE.search(output):
        return False
    if runner.endswith("pytest"):
        return bool(_POS_PYTEST.search(output))
    return runner == "node --test" and bool(_POS_NODE.search(output))


_ENV_PLAIN = re.compile(r"[A-Za-z0-9_./:+,@%= \t-]+")
_DISCOVERY = re.compile(r"(?:^|\s)(?:--(?:version|help|collect-?only|co|fixtures|markers|setup-plan|"
                        r"showConfig|listTests|list|dry-run|no-run|if-present)|-[hV])(?=\s|$)")
# Same negative evidence as the separate Qwen CLI path, without importing its runtime.
_EMPTY = re.compile(r"(?:\b(?:ran 0 tests|no test(?:s| files) (?:found|ran|to run)|collected 0 items|"
                    r"0 passing|tests:[ \t]+0 total)|(?:#|ℹ) tests 0)\b", re.I)

# Only literal test invocations in the isolated project runner. Preserve an optional
# literal diagnostic prefix. No interpolations, writes, arbitrary scripts, custom
# plugins, arbitrary flags, package-manager tasks or shell pipelines. The original
# tool's budgets, permissions and sandbox still apply to every generated request.
_LITERAL = r"(?:[\w./-]+|'[\w .:/-]+')"
_PREFIX = rf"(?:(?:echo|printf '%s') +{_LITERAL} +&& +)?"
_CHECK = re.compile(
    _PREFIX + r"(?:(?:python3? -m )?(?:pytest|unittest)(?: +(?:-[qvx]+|-p no:cacheprovider|"
    r"(?:[\w.-]+/)*[\w.-]+\.py))*|node --test(?: +(?:[\w.-]+/)*[\w.-]+\.[cm]?js)*|"
    rf"python3? check\.py|grep -q +{_LITERAL} +[\w./-]+)")


def _literal(cmd: str, cwd: str) -> bool:
    return bool(len(cmd) <= 512 and len(cwd) <= 128 and not cwd.startswith("/")
                and ".." not in cmd and ".." not in cwd and re.fullmatch(r"[\w./-]*", cwd)
                and _CHECK.fullmatch(cmd))


def replayable(receipt: dict) -> bool:
    """Only allowlisted checks with a complete foreground receipt, in the existing sandbox."""
    return bool(receipt.get("head") and receipt.get("complete") is True and not receipt.get("unverified")
                and not receipt.get("timed_out") and not receipt.get("changed_during_run")
                and type(receipt.get("exit")) is int
                and not receipt.get("background") and not receipt.get("empty_suite") and not receipt.get("suite_issue")
                and _literal(receipt.get("command") or "", receipt.get("directory") or ""))


# Ad hoc scripts have no stable test-suite identity. Keep a single advisory
# for a Python traceback or uncaught Node.js exception, separately from a pass.
_PYTHON = re.compile(r"(?:^|[\s;&|/])python(?:[23](?:\.\d+)?)?(?=[ \t])")
_TRACE = re.compile(r"(?m)^Traceback \(most recent call last\):[ \t]*\r?$")
_EXCEPTION = re.compile(r"(?m)^[\w.]{0,80}(?:Error|Exception)(?::|\r?$)")
_COMPILE_ERROR = re.compile(
    r'(?m)^  File "[^"\r\n]+", line \d+\r?\n(?:[ \t]+[^\n]*\n){0,3}(?:SyntaxError|IndentationError|TabError):')


# Only direct Node scripts, never tools printing logs or test reporters. Require both
# a runtime frame and Node's crash footer: logging a caught Error also prints a stack.
_NODE = re.compile(r"^(?:cd[ \t]+[\w./-]+[ \t]*(?:&&|;)[ \t]*)?(?:[\w./-]+/)?node(?:js)?[ \t]+")
_NODE_TEST = re.compile(r"(?:^|\s)--test(?:[-=\s]|$)")
_NODE_ERROR = re.compile(r"(?m)^[\w.]{0,80}(?:Error|Exception)(?: \[\w+\])?(?::|\r?$)")
_NODE_FRAME = re.compile(r"(?m)^[ \t]+at [^\r\n]{0,300}(?:node:internal/[\w./-]+|\.[cm]?js|\[(?:eval|stdin)\]):\d+:\d+")
_NODE_FOOTER = re.compile(r"(?m)^Node\.js v\d+\.\d+\.\d+\r?$")


def _observe_script(project, key, receipt, output, node):
    if (receipt.get("complete") is not True or receipt.get("unverified")
            or receipt.get("timed_out") or type(receipt.get("exit")) is not int or not receipt.get("head")):
        return
    if node:
        trace = _NODE_ERROR.search(output)
        frame = trace and _NODE_FRAME.search(output, trace.end(), trace.end() + 4096)
        failed = frame and _NODE_FOOTER.search(output, frame.end(), frame.end() + 4096)
    else:
        trace = _TRACE.search(output)
        failed = (trace and _EXCEPTION.search(output, trace.end())) or _COMPILE_ERROR.search(output)
    if failed:
        project["script_diagnostic"] = {"key": key, "head": receipt["head"], "masked": receipt["exit"] == 0}
        if node:
            project["script_diagnostic"]["runtime"] = "Node.js"
    elif (receipt["exit"] == 0 and receipt.get("ok") and not trace
          and (project.get("script_diagnostic") or {}).get("key") == key):
        project.pop("script_diagnostic", None)


def diagnostic(project, lang):
    """Report a historical observation, never infer a verified failure or authorize replay."""
    previous = project.get("script_diagnostic")
    if not previous:
        return ""
    runtime = "JavaScript (Node.js)" if previous.get("runtime") == "Node.js" else "Python"
    if lang == "fr":
        return (f"Un script {runtime} a affiché une exception" +
                (" malgré un code de sortie nul" if previous["masked"] else "") +
                ". Vérifie le résultat concerné ou explique si cette exception était attendue.")
    return (f"A {runtime} script reported an exception" +
            (" despite a zero exit status" if previous["masked"] else "") +
            ". Check the affected behavior or explain if the exception was expected.")


# A process can explicitly return 0 after a test runner reported a failure,
# or when every test was skipped. Treat structured negative evidence as a
# reason to keep the check open. Output can never grant a permission or a pass.
_COLOR = re.compile(r"\x1b\[[0-9;]{0,40}m")
_PY_COUNTS = re.compile(r"[^\n]{1,512}\.py: [0-9]{1,9}")
_PY_COLLECT = re.compile(
    r"(?:[0-9]{1,9}/)?[0-9]{1,9} tests? collected(?: \([0-9]{1,9} deselected\))?"
    r"(?:, [0-9]{1,9} warnings?)? in [0-9.]+s(?: \([\d:]+\))?")
_PY_SKIP = re.compile(r"^[1-9]\d* skipped(?:, \d+ (?:deselected|warnings?))*(?: in [\d.]+s(?: \([\d:]+\))?)?$")
_PY_ERROR = re.compile(r"^(?:\d+ (?:passed|failed|skipped|errors?|xfailed|xpassed|deselected|warnings?), )*"
                       r"[1-9]\d* (?:failed|errors?)(?:, \d+ [a-z]+)*(?: in [\d.]+s(?: \([\d:]+\))?)?$")
_PY_RESULT = re.compile(r"^[1-9]\d* (?:passed|xpassed|xfailed)(?:, \d+ (?:passed|warnings?|skipped|deselected|xfailed|xpassed))*"
                        r"(?: in [\d.]+s(?: \([\d:]+\))?)?$")
_UNIT_RUN = re.compile(r"(?m)^Ran \d+ tests? in [\d.]+s$")
_UNIT_SKIP = re.compile(r"(?m)^Ran ([1-9]\d{0,8}) tests? in [\d.]+s\n\s*OK \(skipped=\1\)$")
_UNIT_FAIL = re.compile(r"(?m)^FAILED \((?:[a-zA-Z ]+=\d+, )*(?:failures|errors|unexpected successes)=[1-9]\d*(?:, [a-zA-Z ]+=\d+)*\)$")
_NODE_SELECT = re.compile(r"(?:^|\s)--test[-_](?:only|(?:name|skip)[-_]pattern)(?=[=\s]|$)")
_NODE_CASE = re.compile(
    r"(?m)^[ \t]*(?:✔ ([^\n]+?) \([0-9.]+ms\)|ok [0-9]+ - ([^\n]+?))[ \t]*$")
_NODE_TOTAL = re.compile(r"(?m)^(?:#|ℹ) (tests|pass|fail|skipped|todo|cancelled) (\d{1,9})[ \t]*$")


_JS_COUNTS = re.compile(r"(\d{1,9}) (passed|failed|skipped|todo|pending|errors?|obsolete)")
_JEST_TOTAL = re.compile(r"(Test Suites|Tests|Snapshots):\s+(.+?, )?(\d{1,9}) total")
_VITEST_TOTAL = re.compile(r"(Test Files|Tests)\s+(.+?) \((\d{1,9})\)")
_RUST_TOTAL = re.compile(r"test result: (ok|FAILED)\. (\d{1,9}) passed; (\d{1,9}) failed; (\d{1,9}) ignored;"
                        r" \d+ measured; \d+ filtered out;(?: finished in [\d.]+s)?")


# Extra summaries can corroborate an observed run, never authorize one. Restrict
# the exact command, reject omitted output and parse the report from end to end.
_JS_VERIFY = re.compile(
    r"(?:(?:npx|pnpm exec|yarn) |(?:\./)?node_modules/\.bin/)?"
    r"(?:(jest)(?: --(?:runInBand|ci|silent|no-cache|no-color|colors=false))*|"
    r"vitest (?:run|--run)(?: --(?:silent|no-color|color=false|globals|no-file-parallelism|maxWorkers=[1-9][0-9]{0,2}))*)")
_INCOMPLETE = re.compile(
    r"(?i)\b(?:fail(?:ed|ure|ures)?|errors?|panic|truncated|omitted|clipped|skipped|todo|"
    r"pending|cancelled|aborted|interrupted|échecs?|erreurs?|tronqué[es]*|omis)\b")
_RUST_OK = re.compile(
    r"test result: ok\. ([0-9]{1,9}) passed; 0 failed; 0 ignored; 0 measured; 0 filtered out;"
    r" finished in [0-9]+(?:\.[0-9]+)?s")


def _runner_command(command):
    # Identity remains the full observed command. These literal launchers are
    # matched for interpreting their output only, not for automatic reruns.
    for entry, name in (("node node_modules/jest/bin/jest.js", "jest"),
                        ("node node_modules/vitest/vitest.mjs", "vitest")):
        if command == entry or command.startswith(entry + " "):
            return name + command[len(entry):]
    return command


def _js_pass(lines, jest):
    """Match both independent totals, an intact footer, and only compatible progress rows."""
    size = 5 if jest else 4
    if len(lines) < size:
        return False
    progress, footer = lines[:-size], lines[-size:]
    if jest:
        suites = re.fullmatch(r"Test Suites:\s+([1-9][0-9]{0,8}) passed, \1 total", footer[0])
        tests = re.fullmatch(r"Tests:\s+([1-9][0-9]{0,8}) passed, \1 total", footer[1])
        if (not re.fullmatch(r"Snapshots:\s+(?:0 total|([1-9][0-9]{0,8}) passed, \1 total)", footer[2])
                or not re.fullmatch(r"Time:\s+[0-9]+(?:\.[0-9]+)?\s*s(?:, estimated [0-9]+ s)?", footer[3])
                or footer[4] != "Ran all test suites."):
            return False
        files = cases = 0
        for line in progress:
            if re.fullmatch(r"PASS\s+.+", line):
                files += 1
            elif files and re.fullmatch(r"✓\s+.+", line):
                cases += 1
            else:
                return False
        if (suites and progress and files != int(suites[1])) or (tests and cases and cases != int(tests[1])):
            return False
    else:
        suites = re.fullmatch(r"Test Files\s+([1-9][0-9]{0,8}) passed \(\1\)", footer[0])
        tests = re.fullmatch(r"Tests\s+([1-9][0-9]{0,8}) passed \(\1\)", footer[1])
        if (not re.fullmatch(r"Start at\s+[0-9]{2}:[0-9]{2}:[0-9]{2}", footer[2])
                or not re.fullmatch(r"Duration\s+[0-9]+(?:\.[0-9]+)?(?:ms|s)(?: \([^()]*\))?", footer[3])):
            return False
        if progress and re.fullmatch(r"RUN\s+v[0-9][\w.-]*\s+.+", progress[0]):
            progress = progress[1:]
        counts = [re.fullmatch(r"✓\s+.+ \(([1-9][0-9]{0,8}) tests?\)\s+[0-9.]+(?:ms|s)", s) for s in progress]
        if (progress and suites and tests and (not all(counts) or len(counts) != int(suites[1])
                or sum(int(c[1]) for c in counts) != int(tests[1]))):
            return False
    return bool(suites and tests and int(suites[1]) <= int(tests[1]))


def _cargo_pass(lines):
    expected = None
    total = passed = 0
    for line in lines:
        if expected is None and line.startswith(("Finished ", "Running ", "Doc-tests ", "Compiling ")):
            continue
        if expected is None and (start := re.fullmatch(r"running ([0-9]{1,9}) tests?", line)):
            expected = int(start[1])
            passed = 0
        elif expected is not None and re.fullmatch(r"test .+ \.\.\. ok", line):
            passed += 1
        elif (summary := _RUST_OK.fullmatch(line)) and passed == expected == int(summary[1]):
            # A final empty doctest binary is allowed only alongside real passes.
            total += passed
            expected = None
        else:
            return False
    return bool(total and expected is None and _RUST_OK.fullmatch(lines[-1]))


def _go_pass(lines):
    """A plain 'ok module' may describe a cached run or exclusively skipped tests."""
    running, passed = set(), set()
    final = False
    packages = set()
    for line in lines:
        if final:
            result = re.fullmatch(r"ok\s+([\w./-]+)\s+[0-9]+(?:\.[0-9]+)?s", line)
            if not result or result[1] in packages:
                return False
            packages.add(result[1])
            running.clear()
            passed.clear()
            final = False
        elif case := re.fullmatch(r"=== RUN\s+(Test[\w./#-]+)", line):
            if case[1] in running:
                return False
            running.add(case[1])
        elif case := re.fullmatch(r"--- PASS: (Test[\w./#-]+) \([0-9]+(?:\.[0-9]+)?s\)", line):
            if case[1] not in running or case[1] in passed:
                return False
            passed.add(case[1])
        elif line == "PASS" and passed and passed == running:
            final = True
        else:
            return False
    return bool(packages and not running and not final)


def _npm_node_pass(lines):
    """Match the entire default npm banner and a flat Node spec or TAP report."""
    if (len(lines) < 11 or lines[1] != "> node --test"
            or not re.fullmatch(r"> (?:(?:@[\w.-]+/)?[\w.-]+@[0-9][\w.+-]* )?test", lines[0], re.ASCII)):
        return False
    progress, footer = lines[2:-8], lines[-8:]
    tap = progress[0] == "TAP version 13"
    prefix = "# " if tap else "ℹ "
    total = re.fullmatch(prefix + r"tests ([1-9][0-9]{0,3})", footer[0])
    if not total or not re.fullmatch(prefix + r"duration_ms [0-9]+(?:\.[0-9]+)?", footer[-1]):
        return False
    count = int(total[1])
    expected = ["suites 0", f"pass {count}", "fail 0", "cancelled 0", "skipped 0", "todo 0"]
    if footer[1:-1] != [prefix + line for line in expected] or any(_INCOMPLETE.search(s) for s in progress):
        return False
    if not tap:
        return len(progress) == count and all(re.fullmatch(r"✔ .+ \([0-9]+(?:\.[0-9]+)?ms\)", s)
                                              for s in progress)
    if progress[-1] != f"1..{count}":
        return False
    i = 1
    for number in range(1, count + 1):
        title = progress[i].removeprefix("# Subtest: ")
        if (not title or title == progress[i] or i + 4 >= len(progress) - 1
                or progress[i + 1:i + 3] != [f"ok {number} - {title}", "---"]
                or not re.fullmatch(r"duration_ms: [0-9]+(?:\.[0-9]+)?", progress[i + 3])):
            return False
        i += 4
        if progress[i] == "type: 'test'":
            i += 1
        if progress[i] != "...":
            return False
        i += 1
    return i == len(progress) - 1


def _local_pytest_pass(lines):
    """Require a full quiet run with one success dot per reported test."""
    footer = re.fullmatch(r"([1-9][0-9]{0,3}) passed in [0-9]+\.[0-9]+s", lines[-1])
    if not footer or len(lines) < 2:
        return False
    total = int(footer[1])
    seen = 0
    for line in lines[:-1]:
        bar = re.fullmatch(r"(\.+) +\[ *([0-9]{1,3})%\]", line)
        if not bar:
            return False
        seen += len(bar[1])
        if int(bar[2]) != 100 * seen // total:
            return False
    return seen == total


_GO_SUITE = re.compile(r"go test(?: -(?:race|count=1))* -v(?: -(?:race|count=1))*(?: [\w.][\w./-]*)*")


def _other_pass(cmd, output, receipt):
    if (len(cmd) > 512 or len(output) > 8192 or receipt.get("ok") is not True
            or any(receipt.get(k) for k in ("suite_issue", "truncated", "clipped", "omitted", "error"))):
        return False
    js = _JS_VERIFY.fullmatch(_runner_command(cmd))
    cargo = re.fullmatch(r"cargo test(?: --(?:workspace|lib|bins|tests|locked|offline|release|all-features))*", cmd)
    go = _GO_SUITE.fullmatch(cmd)
    npm = cmd == "npm test"
    local = re.fullmatch(r"(?:env )?PYTHONPATH=\. (?:python3? -m )?pytest -q", cmd)
    if (npm or local) and (receipt.get("directory") not in (None, "", ".") or receipt.get("capture_incomplete")):
        return False
    if not (js or cargo or go or npm or local):
        return False
    text = _COLOR.sub("", output).replace("\r\n", "\n")
    if any(not c.isprintable() and c not in "\t\n" for c in text):
        return False
    text = text.strip().removeprefix("exit 0\n").removesuffix("\n[exit code 0]")
    lines = [s.strip() for s in text.splitlines() if s.strip()]
    if not lines or any(len(s) > 512 for s in lines):
        return False
    if npm:
        return _npm_node_pass(lines)
    if local:
        return _local_pytest_pass(lines)
    if cargo:
        return _cargo_pass(lines) and not any(_INCOMPLETE.search(s) and not _RUST_OK.fullmatch(s) for s in lines)
    if _INCOMPLETE.search(text):
        return False
    return _js_pass(lines, bool(js[1])) if js else _go_pass(lines)


def _other_issue(runner: str, text: str) -> str:
    """Conservative footer checks for common JS runners and Rust test binaries."""
    if runner == "go test":
        return "conflict" if re.search(r"(?m)^(?:[ \t]*(?:--- FAIL:|FAIL(?:[ \t]|$)|panic:)|[^\n]*\[build failed\]$)", text) else ""
    rust = runner == "cargo test"
    if not rust and not (runner.endswith(("jest", "vitest")) or runner.startswith(("npm ", "yarn ", "pnpm ", "bun "))):
        return ""
    skipped = passed = 0
    for raw in text.splitlines():
        line = raw.strip()
        if len(line) > 320:
            continue
        if rust:
            # Cargo runs multiple binaries. A final empty doctest is not an empty project.
            row = _RUST_TOTAL.fullmatch(line)
            if row:
                if row[1] == "FAILED" or int(row[3]):
                    return "conflict"
                passed += int(row[2])
                skipped += int(row[4])
            continue
        if re.fullmatch(r"Errors\s+[1-9]\d{0,8} errors?", line):
            return "conflict"
        row = _JEST_TOTAL.fullmatch(line) or _VITEST_TOTAL.fullmatch(line)
        if not row or not row[2]:
            continue
        parts = re.split(r"\s*[,|]\s*", row[2].removesuffix(", "))
        counts = {}
        for part in parts:
            match = _JS_COUNTS.fullmatch(part)
            if not match or match[2] in counts:
                break
            counts[match[2]] = int(match[1])
        else:
            if counts.get("failed") or counts.get("error") or counts.get("errors"):
                return "conflict"
            if row[1] == "Tests" and sum(counts.values()) == int(row[3]):
                passed += counts.get("passed", 0)
                skipped += sum(counts.get(k, 0) for k in ("skipped", "todo", "pending"))
    return "skipped" if skipped and not passed else ""


def _suite_issue(runner: str, output: str, suite: str = "") -> str:
    """Inspect footer lines only. Never retain test names, paths, or exception text."""
    text = _COLOR.sub("", output[-8192:]).replace("\r\n", "\n")
    if runner.endswith("pytest"):
        # With -qq, collection can print only per-file counts. This is
        # ambiguous. Never call a count alone an executed test or a failure.
        if len(output) <= 8192:
            body = text.strip().removeprefix("exit 0\n").removesuffix("\n[exit code 0]").strip()
            if body and all(_PY_COUNTS.fullmatch(line) for line in body.splitlines()):
                return "unproven"
        for line in reversed(text.splitlines()[-12:]):
            footer = line.strip(" =\t")
            if len(footer) > 256:
                continue
            if _PY_ERROR.fullmatch(footer):
                return "conflict"
            # A project's pytest.ini can turn an ordinary invocation into
            # collection only. Do not confuse the "collected N items" preamble
            # with the final discovery report.
            if _PY_COLLECT.fullmatch(footer):
                return "collection"
            if _PY_SKIP.fullmatch(footer):
                return "skipped"
            if _PY_RESULT.fullmatch(footer):
                return ""
    elif runner.endswith("unittest"):
        # A test may itself run a failing suite. Only inspect the outer summary.
        last_run = next(reversed(list(_UNIT_RUN.finditer(text))), None)
        if last_run:
            text = text[last_run.start():]
        if _UNIT_FAIL.search(text):
            return "conflict"
        if _UNIT_SKIP.search(text):
            return "skipped"
    elif runner == "node --test":
        counts = {}
        for label, amount in _NODE_TOTAL.findall(text):
            if label == "tests":
                counts = {}
            counts[label] = int(amount)
        if counts.get("fail") or counts.get("cancelled"):
            return "conflict"
        if (counts.get("pass") == 0 and counts.get("fail") == 0 and counts.get("tests")
                and counts.get("skipped", 0) + counts.get("todo", 0) == counts["tests"]):
            return "skipped"
        # Node 22+ may count each loaded file as a success when no named test
        # matched. A file can also contain top-level assertions, so keep this
        # inconclusive and only apply the guard to a filtered invocation.
        if _NODE_SELECT.search(suite) and counts.get("pass"):
            # Do not borrow a test case from an earlier completed report.
            block = list(re.finditer(r"(?m)^(?:#|ℹ) tests [0-9]{1,9}[ \t]*$", text))
            latest = text[block[-2].end():] if len(block) >= 2 else text
            files = 0
            for spec, tap in _NODE_CASE.findall(latest):
                label = spec or tap
                if tap and re.search(r" # (?:SKIP|TODO)\b", tap, re.IGNORECASE):
                    continue
                if not re.search(r"\.[cm]?[jt]s$", label):
                    break
                files += 1
            else:
                # The bounded tail may contain totals only. Never turn a
                # missing case name into a claim that the filter matched.
                return "selection" if files == counts["pass"] else "unproven"
    else:
        # npm can report a zero exit even when its script masks a failing
        # node --test process. Only carry over negative evidence here.
        if (runner == "npm test" and (script := re.search(r"(?m)^> node --test(?:[ \t][^\n]*)?$", text))
                and (issue := _suite_issue("node --test", text, script[0]))):
            return issue
        return _other_issue(runner, text)
    return ""


def command_issue(command: str, output: str) -> str:
    """Classify only negative reports from the final suite, before a UI clips its output.

    The caller must independently verify a successful, foreground test invocation.
    Never interpret a shell string as authorization to run or retry anything.
    """
    if not isinstance(command, str) or len(command) > 20_000:
        return ""
    suite = command.strip().rstrip(";").rsplit("&&", 1)[-1].strip()
    wrapper = _ENV.match(suite)
    if wrapper:
        suite = suite[wrapper.end():]
    match = _SUITE.match(_runner_command(suite))
    if not match or _DISCOVERY.search(suite) or re.search(r"[;|\n&<>`]", suite):
        return ""
    return _suite_issue(" ".join(match["runner"].split()), output, suite)


def suite_notice(receipt: dict, lang: str) -> str:
    issue = receipt.get("suite_issue")
    if issue == "unproven":
        return ("exécution à confirmer. Vérifier le bilan des tests sélectionnés" if lang == "fr" else
                "execution unconfirmed. Check the selected test results")
    if issue == "collection":
        return ("tests recensés uniquement. Vérifier les options de collecte de pytest" if lang == "fr" else
                "tests collected only. Check pytest discovery options")
    if issue == "selection":
        return ("seuls des fichiers sont signalés comme réussis. Vérifier les cas sélectionnés par le filtre Node"
                if lang == "fr" else
                "only file-level passes reported. Check which cases the Node filter selected")
    if issue == "coverage":
        return ("couverture non rétablie après un échec. Vérifier la sélection et les tests ignorés"
                if lang == "fr" else
                "test coverage not restored after a failure. Check test selection and skipped cases")
    if issue == "skipped":
        return "tous les tests ont été ignorés" if lang == "fr" else "all tests were skipped"
    if issue == "conflict":
        return ("le bilan signale un échec malgré un code de sortie nul" if lang == "fr" else
                "test report indicates failure despite exit code zero")
    return ""


def _scope(cwd: str) -> str:
    """Only collapse obvious aliases of a relative directory. Never resolve a parent or a symlink."""
    if (not isinstance(cwd, str) or len(cwd) > 128 or cwd.startswith("/") or ".." in cwd.split("/")
            or not re.fullmatch(r"[\w./-]*", cwd)):
        return cwd
    return "/".join(part for part in cwd.split("/") if part and part != ".")


def _scoped_suite(cmd: str) -> str:
    prefix = _CD_SUITE.match(cmd)
    if prefix:
        path = prefix["path"].strip("\"'")
        if not path.startswith(("/", "-")) and ".." not in path.split("/"):
            return cmd[prefix.end():]
    return cmd


def _chain_suffix(cmd):
    """A plain build/test chain. Only the dedicated cd rules may interpret directory changes."""
    if "&&" not in cmd or len(cmd) > 2048:
        return ""
    *prefixes, suffix = (part.strip(" \t") for part in cmd.split("&&"))
    if not _ENV_PLAIN.fullmatch(suffix):
        return ""
    for part in prefixes:
        if not _ENV_PLAIN.fullmatch(part) or part.split()[0] == "cd":
            return ""
    return suffix


def _root_suite(command):
    """Match the worker's literal root-prefix grammar. Never resolve a model path on the host."""
    m = re.fullmatch(r"cd (/[A-Za-z0-9_./-]{1,255}) && ([A-Za-z0-9_./:+,@%= \t-]{1,768})", command)
    if not m or set(m[1].split("/")[1:]) & {"", ".", ".."} or not _SUITE.match(_runner_command(m[2])):
        return ""
    return m[2]


def _pytest_coverage(output, code):
    """Count executed and excluded cases in one final pytest summary, never a verdict."""
    text = _COLOR.sub("", output[-8192:]).replace("\r\n", "\n").strip()
    text = text.removesuffix(f"\n[exit code {code}]").strip()
    if not text:
        return None
    footer = text.splitlines()[-1].strip(" =\t")
    if len(footer) > 256 or not (_PY_ERROR if code else _PY_RESULT).fullmatch(footer):
        return None
    counts = {}
    for entry in footer.partition(" in ")[0].split(", "):
        value, _, label = entry.partition(" ")
        if not label or len(value) > 9 or label in counts:
            return None
        counts[label] = int(value)
    if not counts.get("failed" if code else "passed"):
        return None
    return (counts.get("failed", 0) + counts.get("passed", 0),
            sum(counts.get(k, 0) for k in ("deselected", "skipped", "xfailed")))


def _failed_cases(runner, output):
    """Minimum cases for a matching recheck, even when the first run was red.

    Only flat, complete reports without skips. A count can disprove coverage,
    never identify a case, prove a repair or make a command replayable.
    """
    if not (runner.endswith("unittest") or runner == "node --test") or len(output) > 8192:
        return 0
    body = _COLOR.sub("", output).replace("\r\n", "\n").strip().removesuffix("\n[exit code 1]").strip()
    if runner.endswith("unittest"):
        # Errors can be discovery/setup failures. Subtests can also report
        # more failures than top-level cases. Leave ambiguous counts alone.
        if len(_UNIT_RUN.findall(body)) == 1 and (m := re.search(
                r"(?m)^Ran ([1-9][0-9]{0,8}) tests? in [0-9]+(?:\.[0-9]+)?s\n\n?"
                r"FAILED \(failures=([1-9][0-9]{0,8})\)\Z", body)):
            if int(m[2]) <= int(m[1]):
                return int(m[1])
    elif len(_NODE_TOTAL.findall(body)) == 6:
        # Spec repeats diagnostics after the totals. TAP ends at duration.
        m = re.search(
            r"(?m)^(#|ℹ) tests ([1-9][0-9]{0,8})\n\1 suites 0\n"
            r"\1 pass ([0-9]{1,9})\n\1 fail ([1-9][0-9]{0,8})\n"
            r"\1 cancelled 0\n\1 skipped 0\n\1 todo 0\n\1 duration_ms [0-9]+(?:\.[0-9]+)?"
            r"(?=\Z|\n\n✖ failing tests:\n)", body)
        if m and int(m[2]) == int(m[3]) + int(m[4]):
            return int(m[2])
    return 0


def _contrast_count(runner, output, receipt):
    """Conservative counts for guidance only. No authorization or test verdict."""
    if (len(output) > 8192 or receipt.get("ok") is not True or receipt.get("capture_incomplete")
            or any(receipt.get(k) for k in ("error", "suite_issue", "truncated", "clipped", "omitted"))):
        return 0
    body = _COLOR.sub("", output).replace("\r\n", "\n").strip()
    body = body.removeprefix("exit 0\n").removesuffix("\n[exit code 0]").strip()
    if (not body or _NEGATIVE.search(body) or any(not c.isprintable() and c not in "\t\n" for c in body)
            or re.search(r"(?i)\b(?:omitted|truncated|clipped|deselected|xfailed|xpassed|cut)\b", body)):
        return 0
    if runner.endswith("pytest"):
        if len(_POS_PYTEST.findall(body)) == 1 and not re.search(r"\bskipped\b", body):
            if m := re.fullmatch(r"([1-9][0-9]{0,8}) passed(?:, [1-9][0-9]* warnings?)? in [0-9.]+s",
                                 body.splitlines()[-1].strip(" \t=")):
                return int(m[1])
    elif runner.endswith("unittest"):
        if len(_UNIT_RUN.findall(body)) == 1 and not (_UNIT_FAIL.search(body) or _UNIT_SKIP.search(body)):
            if m := re.search(r"(?m)^Ran ([1-9][0-9]{0,8}) tests? in [0-9.]+s\n\s*OK\Z", body):
                return int(m[1])
    elif runner == "node --test":
        items = _NODE_TOTAL.findall(body)
        counts = dict(items)
        other = ("fail", "skipped", "todo", "cancelled")
        if (len(items) == len(counts) == 6 and counts.get("tests") == counts.get("pass")
                and all(counts.get(k) == "0" for k in other)
                and re.fullmatch(r"(?:#|ℹ) (?:duration_ms [0-9.]+|(?:todo|cancelled) 0)", body.splitlines()[-1])):
            return int(counts["pass"])
    else:
        # Use the same command and full-report grammar as confirmed_summary.
        # This is a count for guidance. It neither records a new pass nor
        # makes a command replayable. Never store case names or raw output.
        cmd = receipt.get("command")
        if not isinstance(cmd, str) or not _other_pass(cmd, output, receipt):
            return 0
        lines = [s.strip() for s in body.splitlines() if s.strip()]
        if runner == "go test":
            return sum(s.startswith("--- PASS: ") for s in lines)
        if runner == "cargo test":
            return sum(int(m[1]) for line in lines if (m := _RUST_OK.fullmatch(line)))
        if runner == "npm test":
            return int(lines[-8].split()[-1])
        if js := _JS_VERIFY.fullmatch(_runner_command(cmd)):
            footer = _JEST_TOTAL.fullmatch(lines[-4]) if js[1] else _VITEST_TOTAL.fullmatch(lines[-3])
            if footer and footer[1] == "Tests":
                return int(footer[3])
    return 0


def _contrast(project: dict, lang: str):
    """Describe only direct observations. Equal counts do not imply equal tests."""
    head = project.get("head")
    if (not project.get("made") or project["made"][-1] != head or not current_test(project, head)
            or (project.get("last_run") or {}).get("error")):
        return "", ""
    rows = list(project["check_evidence"].values())
    same = 0
    for row in rows:
        before, after = row.get("contrast_before"), row.get("contrast_after")
        if (not row.get("confirmed_summary") or not row.get("baseline") or row["baseline"] == head
                or row.get("no_replay") or not all(type(n) is int and 0 < n < 10**9 for n in (before, after))):
            continue
        if after < before:
            return "drop", (f"La même commande a réussi {after} test{'s' if after != 1 else ''} contre {before} avant les modifications. "
                    "Vérifier la sélection des tests." if lang == "fr" else
                    f"One command reports {after} passing test{'s' if after != 1 else ''}, down from {before} before the edits. "
                    "Check test discovery and selection.")
        same += int(before == after)
    if same and same == len(rows):
        if lang == "fr":
            return "same", ("Ces vérifications réussissaient déjà avant les modifications. "
                    "Le nombre de tests réussis est inchangé.")
        msg = ("This check already passed before the edits." if same == 1 else
               "These checks already passed before the edits.")
        return "same", msg + " The number of passing tests is unchanged."
    return "", ""


def contrast_note(project: dict, lang: str) -> str:
    return _contrast(project, lang)[1]


def contrast_prompt(project, mem, lang):
    kind, note = _contrast(project, lang)
    if not note:
        return ""
    if mem.get("contrast_" + kind):
        return ""
    mem["contrast_" + kind] = True
    return note + (" Pour chaque comportement demandé, vérifie un cas concret avec son résultat attendu. "
                   "Pour une correction, choisis un cas où le code initial échouerait. Vérifie aussi une limite ou "
                   "une entrée invalide via le point d’entrée public. Garde les tests existants."
                   if lang == "fr" else
                   " For each requested behavior, check a concrete input and its expected result. "
                   "For a fix, choose a case the original code would fail. Include one boundary or negative input. "
                   "Check the actual result through the public entry point. Preserve existing tests.")


def _red_baseline(row, receipt, output):
    """Recognize a narrow pre-edit failure report, never a successful repair."""
    if (row.get("assertion_failed") is not True or row.get("status") != "failed"
            or receipt.get("ok") is not False or len(output) > 8192
            or any(receipt.get(k) for k in ("empty_suite", "suite_issue", "truncated", "clipped", "omitted"))):
        return False
    report = _COLOR.sub("", output).replace("\r\n", "\n").strip().removesuffix("\n[exit code 1]").strip()
    if (not report or _EMPTY.search(report) or _POS_PYTEST.search(report)
            or re.search(r"(?i)\b(?:truncated|omitted|clipped|deselected|skipped|xfailed|xpassed|"
                         r"ImportError|ModuleNotFoundError|ERROR collecting|interrupted)\b", report)):
        return False
    if row["runner"].endswith("pytest"):
        return bool(re.search(r"(?m)^E[ \t]+(?:assert\b|AssertionError\b)", report)
                    and re.fullmatch(r"[1-9][0-9]{0,8} failed(?:, [1-9][0-9]{0,8} passed)?"
                                     r"(?:, [1-9][0-9]{0,8} warnings?)? in [0-9]+(?:\.[0-9]+)?s",
                                     report.splitlines()[-1].strip(" \t=")))
    return bool(row["runner"].endswith("unittest") and re.search(r"(?m)^AssertionError\b", report)
                and len(_UNIT_RUN.findall(report)) == 1
                and re.search(r"(?m)^FAILED \(failures=[1-9][0-9]{0,8}\)\Z", report))


def red_baseline_prompt(project, mem, lang):
    """Remind once about a stale failure. Never replay, authorize, or attest to a fix."""
    head = project.get("head")
    origins = project.get("red_origin")
    if (not head or not origins or not project.get("made") or project["made"][-1] != head
            or project.get("check_overflow") or project.get("script_diagnostic")
            or any(mem.get(k) for k in ("red_baseline_told", "steer_pending", "steer_seen", "partial",
                                         "resuming_empty", "delivered_at_limit"))):
        return ""
    checks = project.get("check_evidence") or {}
    if any(r.get("head") == head and r.get("status") != "ok" for r in checks.values()):
        return ""
    for key, original in origins.items():
        row = checks.get(key) or {}
        if (original and original != head and row.get("head") == original
                and row.get("status") == "failed" and row.get("assertion_failed") is True
                and not row.get("no_replay")):
            mem["red_baseline_told"] = True
            return ("Avant les modifications, une assertion a échoué. Vérifie le même cas avec la même "
                    "commande et le même dossier sur le code actuel, si autorisé. Conserve les tests et "
                    "leur sélection. Si le contrôle est impossible, indique ce qui reste à vérifier."
                    if lang == "fr" else
                    "A pre-edit assertion failed. If permitted, recheck that case on the saved changes "
                    "with the same command and directory. Preserve the tests and their selection. "
                    "If blocked, report what remains unverified.")
    return ""


_GO_DISPLAY = re.compile(
    r"(?P<base>go test(?: [a-zA-Z0-9_./:=,+-]+)*)(?: 2>&1)?[ \t]*\|[ \t]*(?:head|tail)"
    r"(?:[ \t]+-(?:n[ \t]*)?[1-9][0-9]{0,4})?"
)
_GO_ONE_CASE = re.compile(
    r"go test -v -run[ =](Test[A-Za-z0-9_]{1,120})(?: \./[A-Za-z0-9_/-]+)?"
)


def _focused_go_observed(cmd, output):
    """Match one exact, uncached verbose Go case. This is not a full-suite result."""
    if not isinstance(cmd, str) or not isinstance(output, str) or len(cmd) > 512 or len(output) > 8192:
        return False
    case = _GO_ONE_CASE.fullmatch(cmd)
    if not case:
        return False
    text = _COLOR.sub("", output).replace("\r\n", "\n")
    if any(not c.isprintable() and c not in "\t\n" for c in text):
        return False
    text = text.strip().removeprefix("exit 0\n").removesuffix("\n[exit code 0]")
    lines = [s.strip() for s in text.split("\n") if s.strip()]
    if (len(lines) != 4 or any(len(s) > 512 for s in lines)
            or not re.fullmatch(r"=== RUN[ \t]+" + case[1], lines[0]) or not _go_pass(lines)):
        return False
    # A relative package argument must match complete path components in the footer.
    package = cmd.partition(" ./")[2]
    return not package or (all(package.split("/")) and ("/" + lines[-1].split()[1]).endswith("/" + package))


def _go_recheck(project, checks, key, scope, cmd, row, receipt, output, host_go_summary):
    """Retire only an earlier display-only uncertainty, never execute a command.

    The filter gets no result or replay rights. Only an independently observed
    foreground run can discharge it. An explicit focused run is not a full suite.
    """
    if (row["runner"] != "go test" or row["head"] != project.get("head")
            or project.get("check_overflow") or len(cmd) > 512 or not cmd.isascii()
            or receipt.get("ok") is not True or receipt["exit"] != 0
            or (row.get("no_replay") and not row.get("metadata_only"))
            or any(receipt.get(k) for k in ("empty_suite", "changed_during_run", "capture_incomplete",
                                            "suite_issue", "truncated", "clipped", "omitted", "error"))):
        return
    if display := _GO_DISPLAY.fullmatch(cmd):
        row["go_display_of"] = hashlib.sha256(json.dumps([scope, display["base"]]).encode()).hexdigest()[:32]
        return
    targets = (key,)
    # Only the one-use host proof, after all suite checks, may cover a less
    # verbose display of the identical package list. Keep an explicit cache
    # bypass mandatory if the display requested it. Never rewrite a command
    # for replay, strip a selection flag, or retain package names.
    if (host_go_summary and not scope and row.get("confirmed_summary") is True
            and row["status"] == "ok" and not receipt.get("regression")
            and not project.get("script_diagnostic")):
        direct = re.fullmatch(r"go test (?P<flags>-v(?: -count=1)?|-count=1 -v)"
                              r"(?P<packages>(?: [\w.][\w./-]*)*)", cmd)
        if direct and not any(".." in p.split("/") or "//" in p for p in direct["packages"].split()):
            options = ("", " -v")
            if "-count=1" in direct["flags"]:
                options += (" -count=1", " -count=1 -v", " -v -count=1")
            targets += tuple(hashlib.sha256(json.dumps(
                [scope, "go test" + opt + direct["packages"]]).encode()).hexdigest()[:32] for opt in options)
    older = [k for k, item in checks.items() if k != key and item.get("runner") == "go test"
             and item.get("status") == "unknown" and item.get("go_display_of") in targets
             and not item.get("required_passes") and not item.get("assertion_failed")
             and (not item.get("no_replay") or item.get("metadata_only"))
             and (not host_go_summary or item.get("head") == row["head"])]
    if not older or len(output) > 8192:
        return
    if _GO_ONE_CASE.fullmatch(cmd):
        if not _focused_go_observed(cmd, output):
            return
    elif not host_go_summary and not _other_pass(cmd, output, receipt):
        return
    for old in older:
        del checks[old]


_DISPLAY_ONLY = re.compile(
    r"(?P<base>(?:(?:python3? -m )?pytest|cargo test|npm test|"
    r"(?:(?:npx|pnpm exec|yarn) )?(?:jest|vitest))(?: [a-zA-Z0-9_./:=,+@%-]+)*)"
    r"(?: 2>&1)?[ \t]*\|[ \t]*tail(?:[ \t]+-(?:n[ \t]*)?[1-9][0-9]{0,4})?"
)


def _display_recheck(project, checks, key, scope, cmd, row, receipt, output):
    """Match only a clean display followed by its exact, unfiltered verification.

    The filter gets no result and no replay rights. Never match a failed or
    mutated run, another directory, another selection, or a stale revision.
    """
    if (row["head"] != project.get("head") or project.get("check_overflow")
            or project.get("script_diagnostic") or len(cmd) > 512 or not cmd.isascii()
            or receipt.get("ok") is not True or receipt["exit"] != 0
            or (row.get("no_replay") and not row.get("metadata_only"))
            or any(receipt.get(k) for k in ("empty_suite", "changed_during_run", "capture_incomplete",
                                            "suite_issue", "truncated", "clipped", "omitted", "error"))):
        return
    if receipt.get("checked_tail") is True:
        if display := _DISPLAY_ONLY.fullmatch(cmd):
            row["display_of"] = hashlib.sha256(json.dumps([scope, display["base"]]).encode()).hexdigest()[:32]
        return
    if (row.get("status") != "ok" or row.get("confirmed_summary") is not True
            or len(output) > 8192 or not output or (row["runner"].endswith("pytest") and _INCOMPLETE.search(output))):
        return
    older = [k for k, item in checks.items() if k != key and item.get("runner") == row["runner"]
             and item.get("head") == row["head"] and item.get("status") == "unknown"
             and item.get("display_of") == key]
    if not older:
        return
    if row["runner"].endswith("pytest"):
        text = _COLOR.sub("", output).replace("\r\n", "\n").strip().removeprefix("exit 0\n")
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if not lines or not _local_pytest_pass(lines):
            return
    elif not _other_pass(cmd, output, receipt):
        return
    for old in older:
        del checks[old]


def _failure_reference(project, previous, row, receipt):
    # Allocate only on confirmed failures. Keep the same number until the
    # observation is cleared. Ledger order can change during compaction.
    serial = previous.get("check_number")
    if previous.get("status") != "failed" or type(serial) is not int or not 0 < serial < 10**9:
        counter = project.get("check_serial", 0)
        if type(counter) is not int or not 0 <= counter < 10**9 - 1:
            return None
        serial = project["check_serial"] = counter + 1
    row["check_number"] = serial
    if any(receipt.get(k) for k in ("omitted", "truncated", "capture_incomplete", "clipped")):
        row["partial_output"] = True
    return row


def observe(project: dict, args: dict, receipt: dict, output: str = "", *,
            long_repository: bool = False, host_go_summary: bool = False,
            drift_stats: dict | None = None) -> dict | None:
    """Return the live failed row for display only. A lost result revokes a pass."""
    # The host can parse a raw report before the secret filter masks Go's PASS line.
    # Consume this one-shot hint separately. Never let it retire a filtered check.
    go_observed = receipt.pop("focused_go_observed", None)
    receipt.pop("go_probe", None)
    cmd, cwd = str(args.get("command") or "").strip(), args.get("directory") or ""
    if (args.get("background") or receipt.get("background") or not cmd or receipt.get("command") != cmd
            or (receipt.get("directory") or "") != cwd):
        return
    scoped = _scoped_suite(cmd)
    # A worker may have verified an absolute cd to its own root. Never
    # authorize replay, strip a user option, or merge the two identities.
    root = _root_suite(cmd) if not cwd else ""
    if root:
        if receipt.get("root_cd") is True:
            scoped = root
        else:
            # Missing or outdated attestation cannot preserve an earlier pass.
            prev = hashlib.sha256(json.dumps(["", cmd]).encode()).hexdigest()[:32]
            prior = (project.get("check_evidence") or {}).get(prev)
            if prior and prior.get("status") == "ok":
                prior["status"] = "unknown"
                prior.pop("confirmed_summary", None)
    wrapper = _ENV.match(scoped)
    suite = scoped[wrapper.end():] if wrapper else scoped
    match = _SUITE.match(_runner_command(suite))
    node = bool(_NODE.match(suite) and not _NODE_TEST.search(suite))
    # A failed final suite can follow a build step. Keep the whole chain as
    # its identity, never as a replay command or a source of positive proof.
    chained = False
    if (not match and scoped == cmd and (suffix := _chain_suffix(cmd))
            and (candidate := _SUITE.match(_runner_command(suffix)))):
        chained = True
        match, scoped, suite = candidate, suffix, suffix
    if not match and not node and not _PYTHON.search(cmd):
        return
    # Validate the exact transport receipt first. Only the identity of a test
    # uses lexical aliases. Keep the actual directory for any permitted retry.
    scope = _scope(cwd) if match else cwd
    key = hashlib.sha256(json.dumps([scope, cmd]).encode()).hexdigest()[:32]
    if chained and (node or _PYTHON.search(cmd)):
        _observe_script(project, key, receipt, output, node)
    if not match:
        _observe_script(project, key, receipt, output, node)
        return
    if _DISCOVERY.search(suite):
        return
    # A nonzero exit alone might be a short-circuited build. Require
    # independent negative test evidence before opening a new check.
    if (chained and key not in (project.get("check_evidence") or {})
            and _suite_issue(" ".join(match["runner"].split()), output, suite) != "conflict"):
        return
    checks = project.setdefault("check_evidence", {})
    limit = REPOSITORY_CHECKS if long_repository is True else MAX_CHECKS
    if key not in checks and len(checks) >= limit:
        # Never evict outstanding failures, nor silently attest to a larger set.
        project["check_overflow"] = True
        return
    row = {"runner": " ".join(match["runner"].split())[:40], "head": receipt.get("head"), "status": "unknown"}
    # Once a check changed the tree, even a later explicit read-only pass
    # cannot authorize executing it automatically after another edit.
    previous = checks.get(key, {})
    if (chained or receipt.get("changed_during_run")
            or (previous.get("no_replay") and not previous.get("metadata_only"))):
        row["no_replay"] = True
    elif previous.get("metadata_only") or (not previous and len(checks) >= MAX_CHECKS):
        # Capacity restricts storage and replay, not the validity of a complete
        # foreground result. A mutation above permanently supersedes this flag.
        row.update(no_replay=True, metadata_only=True)
    # Track only matching, positive suite evidence from before the first
    # change. Keep no test output or file names. An ambiguous retry never
    # becomes evidence of a regression, nor does it authorize a command.
    if previous.get("baseline"):
        row["baseline"] = previous["baseline"]
    # A missing receipt cannot erase a known regression. Retain only the
    # minimum count for this command and directory, never test identities.
    minimum = previous.get("required_passes")
    if type(minimum) is int and 0 < minimum < 10**9:
        row["required_passes"] = minimum
    # A failing first run has no green baseline. Carry only the selected
    # count and existing exclusions across incomplete retries and handoffs.
    bounds = previous.get("pytest_coverage")
    if (isinstance(bounds, (list, tuple)) and len(bounds) == 2
            and all(type(n) is int and 0 <= n < 10**10 for n in bounds) and bounds[0]):
        row["pytest_coverage"] = bounds
    # Discovery and an observed assertion cannot be resolved by a silent
    # retry. Keep just one bit for the same test scope, including across
    # incomplete receipts. Do not require a summary on opaque script wrappers.
    if (not wrapper and (row["runner"].endswith("pytest") or row["runner"] == "node --test")
            and (previous.get("needs_summary") or previous.get("assertion_failed")
                 or previous.get("status") in ("collection", "selection", "unproven"))):
        row["needs_summary"] = True
    checks[key] = row
    # Any later matching attempt, even an inconclusive one, ends this
    # reminder. The ordinary ledger alone decides what remains outstanding.
    if project.get("red_origin"):
        project["red_origin"].pop(key, None)
    if (receipt.get("complete") is not True or receipt.get("unverified") or receipt.get("timed_out")
            or type(receipt.get("exit")) is not int or not row["head"]):
        return
    # Measure changes at observation time. Later retries may replace a row,
    # including the previous result of this same command. Count only summaries
    # current immediately before the run, never an already stale observation.
    if (drift_stats is not None and receipt.get("changed_during_run") is True
            and project.get("head") and row["head"] != project["head"]):
        lost = sum(r.get("head") == row["head"] and r.get("status") == "ok"
                   and r.get("confirmed_summary") is True for r in (*checks.values(), previous))
        drift_stats["changed_test_runs"] = drift_stats.get("changed_test_runs", 0) + 1
        drift_stats["invalidated_summaries"] = drift_stats.get("invalidated_summaries", 0) + lost
    # This bit arrives out of band from the live host. Ignore similarly named
    # arguments, printed markers, saved receipts and focused-case hints.
    host_go_summary = (host_go_summary is True and long_repository is True and _GO_SUITE.fullmatch(cmd)
                       and receipt is project.get("last_run") and receipt.get("ok") is True
                       and receipt["exit"] == 0 and not receipt.get("checked_tail")
                       and not receipt.get("suite_issue") and not receipt.get("error")
                       and 0 < len(output) <= 8192)
    if scoped == cmd and not wrapper:
        if long_repository is True and not host_go_summary:
            _go_recheck(project, checks, key, scope, cmd, row, receipt, output, False)
        if receipt.get("checked_tail") is True:
            _display_recheck(project, checks, key, scope, cmd, row, receipt, output)
    if receipt.get("checked_tail") is True:
        # Worker observation only. A nonzero status is a pipeline failure, not
        # necessarily an assertion. A filtered success cannot establish a pass.
        if (receipt["exit"] != 0 and receipt.get("ok") is False
                and not receipt.get("changed_during_run") and not receipt.get("capture_incomplete")):
            row["status"] = "failed"
            return _failure_reference(project, previous, row, receipt) if long_repository is True else None
        return
    if (wrapper or scoped != cmd) and not _ENV_PLAIN.fullmatch(suite):
        return  # shell syntax can replace or hide the suite's exit status
    if receipt["exit"] or not receipt.get("ok"):
        row["status"] = "failed"
        if (receipt["exit"] == 1 and receipt.get("ok") is False and not wrapper and scoped == cmd
                and not re.search(r"[;|\n&<>$`]", suite)
                and not any(receipt.get(k) for k in ("changed_during_run", "truncated", "clipped",
                                                      "omitted", "capture_incomplete", "empty_suite", "suite_issue"))
                and (count := _failed_cases(row["runner"], output))):
            row["required_passes"] = max(count, row.get("required_passes", 0))
        # A process error can also be a missing dependency or a launcher issue.
        # Preserve a boolean only for explicit foreground test failure summaries.
        if (type(receipt.get("exit")) is int and receipt["exit"] == 1
                and not receipt.get("changed_during_run") and not wrapper
                and not re.search(r"[;|\n&<>$`]", suite)
                and re.search(r"(?m)^(?:FAILED \(failures=[1-9]\d*(?:, [^\n)]*)?\)"
                              r"|[= ]*[1-9]\d* failed(?:, [^\n]+)? in [0-9.]+s[= ]*)\s*$",
                              _COLOR.sub("", output[-8192:]).replace("\r\n", "\n"))):
            row["assertion_failed"] = True
            if (row["runner"].endswith("pytest") and receipt.get("ok") is False
                    and not any(receipt.get(k) for k in ("truncated", "clipped", "omitted", "capture_incomplete"))
                    and (counts := _pytest_coverage(output, 1))):
                required, excluded = row.get("pytest_coverage", counts)
                row["pytest_coverage"] = (max(required, counts[0]), min(excluded, counts[1]))
    elif any(receipt.get(k) for k in ("truncated", "clipped", "omitted", "capture_incomplete")):
        return  # Do not let a visible success footer hide a missing failure.
    elif wrapper and "$" in wrapper[0] and not _positive_summary(row["runner"], output):
        return  # the variable may expand to multiple words, zero exit alone is insufficient
    elif re.search(r"[;|\n&<>$`]", suite):
        return  # the exit could be another process's
    elif issue := _suite_issue(row["runner"], output, suite):
        # Keep the real process exit and the suite outcome distinct. No automatic replay.
        row["status"] = receipt["suite_issue"] = issue
        return
    elif receipt.get("empty_suite") or _EMPTY.search(output):
        row["status"] = "empty"
    elif receipt.get("changed_during_run"):
        row["status"] = "changed"
    else:
        row["status"] = "ok"
        # Additional evidence only for a bounded reminder, never for a permission.
        # Keep a boolean, never a copy of the test output or a path.
        summary_eligible = not row.get("no_replay") or (
            long_repository is True and row.get("metadata_only") is True
        )
        if (scoped == cmd and row["head"] == project.get("head") and summary_eligible
                and not receipt.get("capture_incomplete") and not project.get("check_overflow")
                and (host_go_summary or _other_pass(cmd, output, receipt))):
            row["confirmed_summary"] = True
        elif not wrapper:
            text = _COLOR.sub("", output[-8192:]).replace("\r\n", "\n")
            runner = row["runner"]
            if (_positive_summary(runner, text)
                    or (runner == "node --test" and re.search(r"(?m)^ℹ pass [1-9]\d{0,8}$", text)
                        and not _NEGATIVE.search(text))
                    or (runner.endswith("unittest") and _UNIT_RUN.search(text)
                        and re.search(r"(?m)^OK$", text) and not _NEGATIVE.search(text))):
                row["confirmed_summary"] = True
        # Bind advice to this exact foreground observation. Keep neither the case name
        # nor the marker in the ledger restored on later turns. Older hosts must supply
        # a fully readable report. A redacted case by itself never establishes a match.
        if (long_repository is True and row["runner"] == "go test" and _GO_ONE_CASE.fullmatch(cmd)
                and row["head"] == project.get("head") and (project.get("made") or [None])[-1] == row["head"]
                and not row.get("no_replay") and previous.get("status", "ok") == "ok"
                and not any(receipt.get(k) for k in ("suite_issue", "error", "regression"))
                and (go_observed is True or (go_observed is None and _focused_go_observed(cmd, output)))):
            receipt["go_probe"] = key
    if row.get("required_passes") and row["status"] == "ok":
        # Exit zero can also mean the failing case was deselected, skipped
        # or no longer discovered. A count is necessary here, never a new
        # source of positive evidence or authority to replay a command.
        restored = (_contrast_count(row["runner"], output, receipt)
                    if row.get("confirmed_summary") and row["head"] == project.get("head") else 0)
        if restored < row["required_passes"]:
            # A missing or ambiguous count is not a measured zero.
            if restored > 0:
                row["recheck_passes"] = restored
            row.pop("confirmed_summary", None)
            row["status"] = receipt["suite_issue"] = "coverage"
            return
    if row.get("needs_summary") and row["status"] == "ok" and not row.get("confirmed_summary"):
        row["status"] = receipt["suite_issue"] = "unproven"
        return
    if row.get("pytest_coverage") and row["status"] == "ok":
        required, excluded = row["pytest_coverage"]
        counts = _pytest_coverage(output, 0) if row.get("confirmed_summary") else None
        if not counts or counts[0] < required or counts[1] > excluded:
            row.pop("confirmed_summary", None)
            row["status"] = receipt["suite_issue"] = "coverage"
            return
    if row["status"] == "ok":
        row.pop("required_passes", None)
        row.pop("needs_summary", None)
        row.pop("pytest_coverage", None)
        if chained:
            # Only a complete, matching retry may retire this warning. Never
            # promote mixed output into a passing observation.
            if row.pop("confirmed_summary", False) or _other_pass(suite, output, receipt):
                del checks[key]
            else:
                row["status"] = "unknown"
            return
        if row.get("confirmed_summary") and full_python_command(cmd, cwd):
            row["full_python"] = True
    if scoped == cmd and not wrapper and row.get("confirmed_summary") is True:
        if host_go_summary:
            _go_recheck(project, checks, key, scope, cmd, row, receipt, output, True)
        _display_recheck(project, checks, key, scope, cmd, row, receipt, output)
    if (scoped == cmd and not wrapper and not row.get("no_replay") and receipt.get("head") == project.get("head")
            and _ENV_PLAIN.fullmatch(cmd) and not project.get("check_overflow")):
        made = project.get("made") or []
        count = _contrast_count(row["runner"], output, receipt) if row.get("confirmed_summary") else 0
        if not made and _red_baseline(row, receipt, output):
            # Private to this run. Keep no test output, paths, or shell text.
            project.setdefault("red_origin", {})[key] = row["head"]
        if not made:
            # This map is private to this run. Never restore it from the terminal conversation.
            original = project.setdefault("contrast_origin", {})
            original.pop(key, None)
            if count and len(original) < MAX_CHECKS:
                original[key] = (row["head"], count)
        elif count and (origin := (project.get("contrast_origin") or {}).get(key)):
            if origin[0] == row.get("baseline") and origin[0] != row["head"]:
                row.update(contrast_before=origin[1], contrast_after=count)
        if not made:
            if row.get("confirmed_summary"):
                row["baseline"] = row["head"]
            else:
                row.pop("baseline", None)
        elif (row.get("baseline") and row["baseline"] != row["head"] and made[-1] == row["head"]
              and row["status"] == "failed" and receipt["exit"] > 0 and receipt.get("ok") is False
              and not receipt.get("empty_suite") and not _EMPTY.search(output)):
            row["regression"] = receipt["regression"] = True
            origin = (project.get("contrast_origin") or {}).get(key)
            if origin and origin[0] == row["baseline"] and type(origin[1]) is int and 0 < origin[1] < 10**9:
                row["required_passes"] = max(origin[1], row.get("required_passes", 0))
    if scoped == cmd and not wrapper and not row.get("no_replay") and replayable(receipt):
        row.update(command=cmd, directory=cwd)
    if long_repository is True and row["status"] == "failed":
        return _failure_reference(project, previous, row, receipt)


def pending(project: dict, head) -> list[dict]:
    rows = (project.get("check_evidence") or {}).values()
    return [row for row in rows if row["status"] != "ok" or row["head"] != head]


def next_check(project, head, lang="en"):
    """Prioritize the current revision. Never schedule work or infer success here."""
    fr = lang == "fr"
    rows = pending(project, head)
    current = [r for r in rows if head and r["head"] == head]
    if any(r["status"] == "failed" for r in current):
        return ("Un contrôle a échoué sur cette version. Distingue une erreur d’exécution d’une "
                "assertion en échec avant de modifier le code. Revérifie le même comportement."
                if fr else
                "An outstanding check failed on this revision. Distinguish an execution failure from "
                "a failed assertion before editing. Verify the same behavior again.")
    if (current or not head or project.get("check_overflow") or project.get("script_diagnostic")
            or any(not r["head"] for r in rows)):
        return ("Le contrôle reste incertain. Vérifie la sélection et la sortie complète avant de "
                "conclure. Signale les limites restantes." if fr else
                "An outstanding check is inconclusive. Verify the selection and complete output "
                "before drawing conclusions. Report remaining gaps.")
    if rows:
        return ("Les résultats en attente concernent une version antérieure. Revérifie le comportement "
                "concerné sur les fichiers actuels avant de décider s’il faut les modifier. Signale les limites restantes."
                if fr else
                "The outstanding checks are from earlier revisions. Recheck the affected behavior "
                "on the current files before deciding whether to edit. Report remaining gaps.")
    return ""


def current_test(project: dict, head) -> bool:
    """A positive summary on this revision and no conflicting or unresolved evidence."""
    last = project.get("last_run") or {}
    return bool(head and head == project.get("head") and head == last.get("head")
                and last.get("complete") is True and last.get("ok") is True
                and type(last.get("exit")) is int and last["exit"] == 0
                and not any(last.get(k) for k in ("unverified", "background", "timed_out", "empty_suite",
                                                 "suite_issue", "changed_during_run"))
                and not project.get("check_overflow") and not pending(project, head)
                and not project.get("script_diagnostic")
                and any(r.get("confirmed_summary") is True for r in (project.get("check_evidence") or {}).values()))


_DIRECT_MODULE = re.compile(
    r"(?:(?:python3? -m )?(?:pytest|unittest)(?P<leading> -[qv])? "
    r"(?P<py>(?:[A-Za-z_]\w*/)*(?:test_\w+|\w+_test)\.py)"
    # Accept a single verbosity flag on either side of the module name.
    r"(?(leading)|(?: -[qv])?)"
    r"|node --test (?P<js>(?:[A-Za-z_]\w*/)*[A-Za-z_]\w*\.(?:spec|test)\.[cm]?js))",
    re.ASCII,
)


def _completed_module(project, head, args):
    cmd = args.get("command")
    last = project.get("last_run") or {}
    if (set(args) != {"command"} or not isinstance(cmd, str)
            or len(cmd) > 512 or last.get("command") != cmd or last.get("directory")
            or any(last.get(k) for k in ("capture_incomplete", "truncated", "clipped", "omitted", "error"))
            or not head or (project.get("made") or [None])[-1] != head
            or any(project.get(k) for k in ("save_uncertain", "save_error"))
            or not current_test(project, head)):
        return None
    match = _DIRECT_MODULE.fullmatch(cmd)
    if not match:
        return None
    key = hashlib.sha256(json.dumps(["", cmd]).encode()).hexdigest()[:32]
    row = (project.get("check_evidence") or {}).get(key) or {}
    if (row.get("command") != cmd or row.get("directory") != "" or row.get("no_replay")
            or row.get("confirmed_summary") is not True or row.get("status") != "ok"
            or row.get("head") != head):
        return None
    return match


_QUIET_UNIT = re.compile(
    r"exit 0\n-{70}\nRan [1-9][0-9]{0,8} tests? in (?P<clock>[0-9]{1,6}\.[0-9]{3})s\n\nOK\n?"
)


def unit_repeat_key(project, head, args, output):
    """Only for the repeat guard. Preserve raw receipts, histories and diagnostics."""
    if len(output) > 160 or not (footer := _QUIET_UNIT.fullmatch(output)):
        return None
    if not _completed_module(project, head, args) or "unittest" not in args["command"].split():
        return None
    return output[:footer.start("clock")] + "<duration>" + output[footer.end("clock"):]


def fresh_test_module(project, head, args, seen):
    """Recognize a *completed* new test selection even when two summaries match.

    No action is created, retried or authorized here. Do not retain command
    arguments, reset a prior refusal or treat one selection as a wider pass.
    """
    if len(seen) >= MAX_CHECKS or not (match := _completed_module(project, head, args)):
        return False
    identity = hashlib.sha256((match["py"] or match["js"]).encode()).digest()
    if identity in seen:
        return False
    seen.add(identity)
    # First module establishes the comparison, never changes the idle decision.
    return len(seen) > 1


def final_suite_available(project: dict, head) -> bool:
    """A previous attempt at this revision, even if inconclusive, already had its turn."""
    if (not head or head != project.get("head") or not project.get("made")
            or project["made"][-1] != head or project.get("check_overflow")):
        return False
    return not any(row.get("head") == head for row in (project.get("check_evidence") or {}).values())


def final_suite(project: dict, args: dict, head) -> bool:
    """Reserve one slot for a requested literal suite, never a shell chain or a repeated check."""
    cmd = args.get("command")
    cwd = args.get("directory") or ""
    if (args.get("background") or not isinstance(cwd, str) or not isinstance(cmd, str) or not _literal(cmd, cwd)
            or not re.fullmatch(r"(?:(?:python3? -m )?(?:pytest|unittest)|node --test)(?: .*)?", cmd)):
        return False
    return final_suite_available(project, head)


def requested_recheck(project, args, head):
    """One previously observed root suite, explicitly proposed before delivery.

    A new focused pass cannot stand in for a different suite from the baseline.
    Never reconstruct the command or run it here. Require the exact previous
    suite and an independent positive check on the final saved files.
    """
    cmd = args.get("command")
    if (not head or project.get("head") != head or not project.get("made")
            or project["made"][-1] != head or project.get("check_overflow")
            or project.get("script_diagnostic") or args.get("directory") or args.get("background")
            or not isinstance(cmd, str) or not cmd.isascii() or not _literal(cmd, "")
            or not re.fullmatch(r"(?:(?:python3? -m )?(?:pytest|unittest)|node --test)(?: .*)?", cmd)):
        return False
    stale = pending(project, head)
    if len(stale) != 1:
        return False
    row = stale[0]
    if (row.get("status") != "ok" or row.get("no_replay") or row.get("confirmed_summary") is not True
            or row.get("command") != cmd or row.get("directory") != ""
            or not row.get("head") or row.get("head") == head or row.get("baseline") != row["head"]):
        return False
    known = project.get("check_evidence") or {}
    key = hashlib.sha256(json.dumps(["", cmd]).encode()).hexdigest()[:32]
    if known.get(key) is not row:
        return False
    current = {k: r for k, r in known.items() if k != key}
    return current_test({**project, "check_evidence": current}, head)


_TEST_FILE = r"(?:[A-Za-z_]\w*/)*(?:test_\w+|\w+_test)\.py"
_FOCUSED = re.compile(
    r"(?:(?P<u>python3? -m unittest(?: -[vq])? (?:[a-zA-Z_]\w*\.){0,16}test_\w+)"
    r"\.[A-Z]\w*\.test\w+|"
    rf"(?P<p>(?:python3? -m )?pytest(?: -[vq])? {_TEST_FILE})(?:::\w+)?::test\w+)", re.ASCII)


def focused_scope(project: dict, head) -> str:
    """Return a scope for exact matching only. Never add a replay or execute it."""
    receipt = project.get("last_run") or {}
    cmd = receipt.get("command")
    rows = project.get("check_evidence") or {}
    if (not isinstance(cmd, str) or not 1 <= len(cmd) <= 512 or receipt.get("directory")
            or not project.get("made") or project["made"][-1] != head
            or len(rows) != 1 or not current_test(project, head)):
        return ""
    match = _FOCUSED.fullmatch(cmd)
    if not match:
        return ""
    key = hashlib.sha256(json.dumps(["", cmd]).encode()).hexdigest()[:32]
    row = rows.get(key) or {}
    if row.get("no_replay") or row.get("confirmed_summary") is not True or row.get("status") != "ok":
        return ""
    return match["u"] or match["p"]


def requested_coverage(project: dict, args: dict, head) -> bool:
    """Allow the model to propose the enclosing module as its next explicit test."""
    cmd = args.get("command")
    return bool(isinstance(cmd, str) and cmd and not args.get("background")
                and not args.get("directory") and cmd == focused_scope(project, head))


def requested_repo_suite(project, args, head):
    """First explicit suite at a verified repository's inactivity boundary.

    The caller enforces all normal caps and permissions. Never used to build a
    replay, add a command to history, or infer a pass. No package scripts,
    downloads, arbitrary options, working-directory changes or shell syntax.
    """
    cmd = args.get("command")
    if (not head or head != project.get("head") or not project.get("made")
            or project["made"][-1] != head or args.get("background") or args.get("directory")
            or not isinstance(cmd, str) or not 1 <= len(cmd) <= 512
            or project.get("check_overflow") or not cmd.isascii()
            or any(r.get("head") == head for r in (project.get("check_evidence") or {}).values())):
        return False
    return bool(re.fullmatch(
        r"(?:python3? -m unittest(?: -[vq])? [a-zA-Z_]\w*(?:\.[a-zA-Z_]\w*)*|"
        r"go test -v(?: -count=1)?(?: \./\.\.\.)?|"
        r"cargo test --locked --offline(?: --(?:workspace|lib|tests))?|"
        r"node node_modules/jest/bin/jest\.js --runInBand|node node_modules/vitest/vitest\.mjs run)", cmd))


def retry(project: dict, head, *, subdirectories: bool) -> dict | None:
    """Prioritize failed observations. A current failure calls for diagnosis, never a blind retry."""
    if not head:
        return None
    rows = pending(project, head)
    if any(r["status"] == "failed" and r["head"] == head for r in rows):
        return None
    for row in sorted(rows, key=lambda r: r["status"] == "ok"):
        if (row.get("command") and row.get("head") and row["head"] != head and row["status"] in ("failed", "ok")
                and (subdirectories or not row["directory"]) and _literal(row["command"], row["directory"])):
            return row
    return None


def check_label(row, lang):
    number = row.get("check_number")
    if type(number) is not int or not 0 < number < 10**9:
        return ""
    return f"Contrôle n°{number}" if lang == "fr" else f"Check #{number}"


def summary(project: dict, head, lang: str) -> str:
    fr = lang == "fr"
    labels = {"failed": "échec" if fr else "failed", "unknown": "sans résultat" if fr else "unconfirmed",
              "changed": "fichiers modifiés pendant le test" if fr else "files changed during the test",
              "empty": "aucun test exécuté" if fr else "no tests run",
              **{i: suite_notice({"suite_issue": i}, lang) for i in (
                  "skipped", "conflict", "coverage", "collection", "selection", "unproven")}}
    lines = []
    outstanding = pending(project, head)
    # Never let stale failures displace a present failure from the four visible rows.
    # Preserve regression priority within each revision class and keep replay order.
    outstanding.sort(key=lambda r: (r["head"] != head, r["status"] != "failed",
                                    not (r.get("regression") or r.get("required_passes"))))
    for row in outstanding[:4]:
        status = labels.get(row["status"], "")
        if row["status"] == "coverage":
            seen, prior = row.get("recheck_passes"), row.get("required_passes")
            if type(seen) is int and type(prior) is int and 0 < seen < prior < 10**9:
                status += (f". Réussites confirmées {seen}, minimum antérieur {prior}. Vérifier le cas initial"
                           if fr else f". Confirmed passes {seen}, previous minimum {prior}. Check the original case")
        if row.get("regression") and row["status"] == "failed":
            status += ", régression possible" if fr else ", possible regression"
        if row["head"] != head and row["status"] != "changed":
            status = (status + ", " if status else "") + ("version antérieure" if fr else "earlier revision")
        line = f"{row['runner']} ({status})"
        if row["status"] == "failed" and (label := check_label(row, lang)):
            line = f"{label} · {line}"
            if row.get("assertion_failed") is True:
                line += " · résumé d’échec observé" if fr else " · failure summary observed"
            else:
                line += " · cause à confirmer" if fr else " · cause unconfirmed"
            if row.get("partial_output") is True:
                line += " · sortie partielle" if fr else " · partial output"
        lines.append(line)
    if len(outstanding) > 4:
        lines.append(f"+{len(outstanding) - 4}")
    if project.get("check_overflow"):
        lines.append("suivi incomplet" if fr else "incomplete tracking")
    if not lines:
        return ""
    return ("Tests à vérifier — " if fr else "Tests to verify — ") + ", ".join(lines) + "."


_REVIEW = re.compile(
    r"(?:git (?:--no-pager )?(?:status(?: (?:-sb|-s|--short|--porcelain(?:=v1)?))?|diff(?: --stat)?)"
    r"|(?:cat|head|tail|nl) (?:-- )?[\w./-]+)")
_PASSED = re.compile(r"[1-9]\d* passed(?:, [1-9]\d* warnings?)?(?: in [\d.]+s(?: \([\d:]+\))?)?")


def reviewed_head(project: dict, args: dict, output: str, prior) -> str:
    """Keep the revision of an observed root test through adjacent read-only checks.

    A hint only. Never authorize a command, change the ledger, mark a
    deliverable complete or skip the final revision and Git checks.
    """
    head = project.get("head")
    last = project.get("last_run") or {}
    cmd = args.get("command")
    if (not isinstance(cmd, str) or len(cmd) > 512 or not isinstance(head, str) or not 0 < len(head) <= 128
            or not project.get("made") or project["made"][-1] != head
            or args.get("background") or (args.get("directory") or "") not in ("", ".")
            or (last.get("directory") or "") != (args.get("directory") or "")
            or last.get("command") != cmd.strip() or not current_test(project, head)):
        return ""
    if prior == head and _REVIEW.fullmatch(cmd.strip()):
        return head
    if not re.fullmatch(r"(?:python3? -m )?pytest(?: -[qvx]+)*", cmd.strip()):
        return ""
    # No selected test, ambiguous status or omitted report earns this exemption.
    if not isinstance(output, str) or len(output) > 16384:
        return ""
    # The web runner appends this footer. Its structured exit and
    # revision were already checked above. Text alone never suffices.
    report = _COLOR.sub("", output).strip().removesuffix("\n[exit code 0]").rstrip()
    if (not report or _NEGATIVE.search(report) or _EMPTY.search(report)
            or re.search(r"(?i)\b(?:skipped|deselected|xfailed|xpassed|omitted|truncated|run-last-failure)\b", report)):
        return ""
    return head if _PASSED.fullmatch(report.splitlines()[-1].strip(" =\t")) else ""


def probe(receipt: dict) -> bool:
    """A display or save operation alone cannot establish that the deliverable works.

    Classify only simple commands. Never execute, authorize or retain them here.
    Ambiguous shell combinations stay outside this advisory.
    """
    cmd = str(receipt.get("command") or "").strip()
    if not cmd or len(cmd) > 1024 or any(c in cmd for c in "\n\r;&|<>$`\\()"):
        return False
    try:
        words = shlex.split(cmd)
    except ValueError:
        return False
    if not words:
        return False
    if words[0] in {"pwd", "true", "ls", "cat", "head", "tail", "nl"} or words[1:] == ["--version"]:
        return True
    if words[:2] == ["sed", "-n"]:
        return len(words) >= 4 and bool(re.fullmatch(r"\d+(?:,\d+)?p", words[2])) and all(
            not path.startswith("-") for path in words[3:])
    if words[0] != "git":
        return False
    args = words[1:]
    if args[:1] == ["--no-pager"]:
        args = args[1:]
    if not args:
        return False
    if args[0] == "branch":
        return args[1:] == ["--show-current"]
    if args[0] in {"diff", "show", "log"}:
        return not any(arg.startswith(("--check", "--exit-code", "--quiet", "--ext-diff")) for arg in args[1:])
    return args[0] in {"status", "add", "commit", "ls-files"}


def review(project: dict, mem: dict, lang: str, step: int, limit: int) -> str:
    """Two bounded reminders, outside tool output. Never evaluate or repeat task code here."""
    if limit < 12:
        return ""
    fr = lang == "fr"
    last = project.get("last_run") or {}
    if step == 3 and not mem.get("acceptance_prompt") and not project.get("made"):
        mem["acceptance_prompt"] = True
        return (
            "Avant de poursuivre les recherches, choisis le contrôle qui pourrait réfuter ta solution. "
            "Si une création est demandée, enregistre une première version exploitable dès maintenant."
            if fr else
            "Pick a check that could falsify the solution. If a file is required, save a working first "
            "version now instead of continuing to explore. Preserve the user's constraints.")
    if limit - step != 5 or mem.get("review_prompt"):
        return ""
    mem["review_prompt"] = True
    if not project.get("made"):
        return (
            "Aucune modification enregistrée. Si une livraison est demandée, produis-la puis vérifie-la."
            if fr else
            "No saved change observed. If a deliverable was requested, produce it first and then verify it.")
    if issue := summary(project, project.get("head"), lang):
        return issue + (" Traite ce point avant de terminer." if fr else " Address this before finishing.")
    if last and not last.get("ok"):
        return (
            "Le dernier appel n’a pas confirmé le résultat. Diagnostique la cause avant un nouvel essai."
            if fr else
            "The last command did not establish success. Diagnose the failure before another attempt.")
    return (
        "Vérifie le livrable enregistré du point de vue du destinataire, avec un cas limite. "
        "Après une correction, répète le contrôle. Si les exigences sont satisfaites, termine."
        if fr else
        "Review the saved deliverable from the recipient's perspective. Try a boundary case against the actual "
        "file. After a fix, repeat the check. Once the requirements hold, finish instead of polishing further.")


def _delivery_paths(items, touched, shell_digest=""):
    """Literal repository-relative paths only. No pathspec magic or options."""
    if (not items or len(items) != len(set(items)) or any(
            not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_./-]*", path)
            or set(path.split("/")).intersection({"", ".", "..", ".git"}) for path in items)):
        return False
    if shell_digest:
        return hashlib.sha256("\0".join(sorted(items)).encode()).hexdigest() == shell_digest
    return all(path in touched for path in items)


def local_delivery(project, mem, head, args=None, *, shell_digest=""):
    """One user-requested, model-proposed local commit after checking the tested diff.

    This only affects the no-progress heuristic. All regular policy checks
    and metering still apply. It never schedules a command.
    """
    if (mem.get("delivered_at_limit") or mem.get("steer_seen") or mem.get("steer_pending")
            or not head or not project.get("made") or project["made"][-1] != head
            or not current_test(project, head)):
        return False
    last = project["last_run"]
    touched = mem.get("files") or {}
    review = last.get("command")
    if (not (touched or shell_digest) or last.get("directory") or not isinstance(review, str)
            or not (review in ("git diff", "git diff --stat", "git status", "git status --short",
                               "git status -s", "git diff --cached", "git diff --check")
                    or review.startswith("git add -- ") and _delivery_paths(review.split()[3:], touched, shell_digest))):
        return False
    if args is None:
        return True
    cmd = args.get("command")
    if (args.get("directory") or args.get("background") or not isinstance(cmd, str) or len(cmd) > 1024
            or not re.fullmatch(r"""git commit -m (?:[\w.-]+|'[\w .,:/()#+!?-]+'|"[\w .,:/()#+!?'\-]+") -- [a-zA-Z0-9_./ -]+""", cmd)):
        return False
    words = shlex.split(cmd)
    return bool(words[3].strip() and _delivery_paths(words[5:], touched, shell_digest))


def fresh_source(project, mem, head, args, result):
    """Recognize a new source excerpt after execution, never a permission or a test verdict."""
    last = project.get("last_run") or {}
    command = args.get("command")
    if (not head or head != project.get("head") or head != last.get("head")
            or not isinstance(command, str) or not 1 <= len(command) <= 1024
            or last.get("command") != command.strip() or last.get("complete") is not True
            or last.get("ok") is not True or type(last.get("exit")) is not int or last["exit"] != 0
            or any(last.get(k) for k in ("timed_out", "changed_during_run", "background", "unverified"))
            or args.get("background") or any(c in command for c in "\n\r;&|<>$`\\()")
            or not isinstance(result, str)):
        return False
    try:
        parts = shlex.split(command)
    except ValueError:
        return False
    if len(parts) < 2:
        return False
    if not (parts[0] in ("cat", "rg", "grep", "head", "tail", "nl")
            or parts[:2] in (["git", "grep"], ["git", "show"])
            or parts[:2] == ["sed", "-n"] and len(parts) >= 4
            and re.fullmatch(r"[0-9]+(?:,[0-9]+)?p", parts[2])):
        return False
    return _remember_excerpt(mem, result)


def _remember_excerpt(mem, result):
    body = result.removeprefix("exit 0\n").strip()
    if len(body) < 48 or len(body.splitlines()) < 2:
        return False
    # Forget the text. Rewording a command to obtain the same output does
    # not refresh the window, nor does repeating a command with dynamic output.
    digest = hashlib.sha256(body.encode()).hexdigest()
    echoes = mem.setdefault("source_observations", [])
    if digest in echoes:
        return False
    echoes.append(digest)
    if len(echoes) > 256:
        del echoes[:-256]
    return True


NO_LOCAL_COMMIT = "No new committed change since the start of this task."


def current_failure(project, head, args):
    """A narrow pause on Git delivery of a change with a known failing check.

    A repair makes the evidence stale. It still requires a retest to claim
    verification, but does not inherit the old failure as a new observation.
    """
    cmd = args.get("command")
    if (not head or head != project.get("head") or not project.get("made")
            or project["made"][-1] != head or not isinstance(cmd, str)
            or args.get("directory") or args.get("background")
            or not re.match(r"git[ \t]+(?:add|commit)(?:[ \t]|$)", cmd.strip())):
        return False
    return any(r.get("head") == head and r.get("status") == "failed"
               and r.get("assertion_failed") is True
               for r in (project.get("check_evidence") or {}).values())


def review_stalled_change(project, mem, inspect):
    """Use the existing no-progress warning to identify one missing step.

    No workspace strings enter the instruction. Do not infer completeness from
    a single test or a changed file. No change to the execution budget.
    """
    head = project.get("head")
    files = mem.get("files")
    if (not head or not files or not project.get("made") or project["made"][-1] != head
            or not callable(inspect) or project.get("check_overflow") or project.get("script_diagnostic")
            or any(mem.get(flag) for flag in ("steer_seen", "steer_pending", "partial",
                                               "resuming_empty", "delivered_at_limit", "review_nudged"))
            or inspect(head, tuple(files)) is not True):
        return ""
    mem["review_nudged"] = True
    intro = ("Inspection stalled. The requested branch has unstaged edits and no new commit. "
             "Keep the current work. ")
    checks = (project.get("check_evidence") or {}).values()
    if any(row.get("head") == head and row.get("status") == "failed" for row in checks):
        return intro + ("A check failed on this revision. Fix its cause, preserve the test and rerun it. "
                        "If blocked, report the failure.")
    if any(row.get("head") != head for row in checks):
        return intro + ("Earlier results predate these edits. Repeat the affected checks on the saved files. "
                        "If blocked, report which checks are stale.")
    if not current_test(project, head):
        return intro + ("No complete passing test confirmed on these edits. Run a check that can fail "
                        "on the old behavior. If unavailable, report the verification gap.")
    if focused_scope(project, head):
        return intro + ("Only a focused test was confirmed. Check the enclosing module if in scope. "
                        "If blocked, state what remains unverified.")
    return intro + ("Review git diff against each requirement. Check missing cases. If complete, "
                    "use git add -- PATHS then a separate git commit -m 'message' -- PATHS "
                    "for intended changes only. Do not push. If blocked, name the gap.")


class DeliveryClock:
    """Two one-turn reminders based on observed wall time; no execution authority."""

    def __init__(self, now, deadline):
        import math

        self.start = self.last = now
        self.end = (deadline if type(deadline) in (float, int) and now < deadline < 1e15
                    and math.isfinite(deadline) else now)
        self.samples = []
        self.phase = 0

    def due(self, now):
        """Use a short upper quartile of full steps, including tools and host latency."""
        if not self.last < now < self.end or self.phase == 2:
            return False
        self.samples = [*self.samples[-7:], now - self.last]
        self.last = now
        span, left = self.end - self.start, self.end - now
        pace = sorted(self.samples)[(len(self.samples) * 3 - 1) // 4] if len(self.samples) >= 3 else 0
        # Allow time to repair, rerun and review. A single slow tool cannot
        # advance the first reminder into the first half of a fresh session.
        review = min(span / 2, max(span / 3, 10 * pace))
        finish = min(span / 4, max(span / 10, 6 * pace))
        phase = 2 if left <= finish else 1 if left <= review else 0
        if phase <= self.phase:
            return False
        self.phase = phase
        return True

    def reminder(self, now, project, notice):
        """Only fixed guidance; never forward repository or tool text as an instruction."""
        if not self.last <= now < self.end or not notice:
            return ""
        left = int(self.end - now)
        if left <= 0:
            return ""
        header = f"Host time remaining at this check: about {left} seconds. "
        head = project.get("head")
        if notice != NO_LOCAL_COMMIT:
            return header + ("Check local status and the requested branch. Preserve history. "
                             "Resolve or report the Git discrepancy without duplicating a commit.")
        if pending(project, head) or project.get("check_overflow") or project.get("script_diagnostic"):
            return header + ("Checks are unresolved. Address the first failure or stale result, "
                             "repeat the relevant check and report any gap. Do not mask failures.")
        if not project.get("made"):
            return header + ("No new local commit confirmed. Focus on the smallest missing behavior. "
                             "Reproduce it and make a targeted fix if required. Avoid broad exploration.")
        if not current_test(project, head):
            return header + ("Review the saved diff and verify a requested behavior on these files. "
                             "Resolve failures before delivery. Report any remaining uncertainty.")
        return header + ("No new local commit confirmed. Check scope, requirements and test coverage. "
                         "If ready, make the requested local commit now, only for intended paths. "
                         "Verify HEAD and status. Never push or rewrite history.")


_BUILD_PROBE = re.compile(
    r"(?:go (?:run|list|build)|cargo (?:build|check|run)|dotnet (?:build|run)|"
    r"(?:npm|pnpm|yarn) (?:run )?build)(?: [a-zA-Z0-9_./:=,+-]+)*"
)


def _build_hint(project, mem, generation, cmd, last):
    """Fixed advice only. A successful build grants neither credit nor execution."""
    if (mem.get("build_test_hint") or mem.get("demonstration_hint") or project.get("check_evidence")
            or not project.get("made") or project["made"][-1] != project["head"]):
        return ""
    directory = last.get("directory", "")
    if (not isinstance(directory, str) or not re.fullmatch(r"[a-zA-Z0-9_./-]{0,160}", directory)
            or directory.startswith("/") or ".." in directory.split("/")):
        return ""
    prefix = _CD_SUITE.match(cmd)
    scope = prefix["path"] if prefix else ""
    if scope and (scope.startswith("/") or ".." in scope.split("/")
                  or not re.fullmatch(r"[a-zA-Z0-9_./-]{1,160}", scope)):
        return ""
    body = _scoped_suite(cmd)
    if not _BUILD_PROBE.fullmatch(body):
        return ""
    runner = body.split(" ", 1)[0]
    key = [project["head"], directory, scope, runner]
    previous = mem.get("build_probe") or {}
    if previous.get("generation") == generation:
        return ""
    count = previous.get("count", 0) + 1 if previous.get("key") == key else 1
    mem["build_probe"] = {"key": key, "generation": generation, "count": count}
    if count < 3:
        return ""
    mem["build_test_hint"] = 1
    test = {"go": "go test with -run", "cargo": "cargo test", "dotnet": "dotnet test",
            "npm": "npm test", "pnpm": "pnpm test", "yarn": "yarn test"}[runner]
    return ("Several build or inspection commands on this revision and no recorded suite. "
            "Choose one unverified requirement and its expected result. If permitted, run a "
            "focused test (" + test + " where appropriate) directly in the package. "
            "Check that it ran a real case. Fix the first failure, repeat the same test and "
            "then check the affected suite. Respect the user's scope and test restrictions.")


# Classify demonstrations for advice only. A filter may hide a failure, and even
# an unfiltered example has no verification weight. Never retain or replay it.
_DEMONSTRATION = re.compile(
    r"(?:go|cargo|dotnet)[ \t]+run(?:[ \t]+[A-Za-z0-9_./:=,+@%-]+)*"
    r"(?:[ \t]+2>&1)?(?:[ \t]*\|[ \t]*(?:head|tail)(?:[ \t]+-(?:n[ \t]*)?[1-9][0-9]{0,4})?)?"
)


class DemonstrationWatch:
    """One bounded count across edits. A new suite supersedes earlier demos."""

    __slots__ = ("count", "failed_head", "turn")

    def __init__(self):
        self.count = self.turn = 0
        self.failed_head = None

    @staticmethod
    def _eligible(project):
        head = project.get("head")
        last = project.get("last_run") or {}
        directory = last.get("directory") or ""
        cmd = last.get("command")
        return (head and (project.get("made") or [None])[-1] == head
                and not any(project.get(k) for k in ("check_overflow", "script_diagnostic", "save_error",
                                                     "save_uncertain", "external_revision_seen"))
                and last.get("head") == head and last.get("complete") is True
                and last.get("ok") is True and type(last.get("exit")) is int and last["exit"] == 0
                and not any(last.get(k) for k in ("background", "timed_out", "changed_during_run", "truncated",
                                                   "capture_incomplete", "omitted", "clipped", "error", "unverified",
                                                   "suite_issue", "empty_suite", "checked_tail"))
                and isinstance(directory, str) and re.fullmatch(r"[a-zA-Z0-9_./-]{0,160}", directory)
                and not directory.startswith("/") and ".." not in directory.split("/")
                and isinstance(cmd, str) and cmd.isascii() and len(cmd) <= 1024
                and _DEMONSTRATION.fullmatch(_scoped_suite(cmd)))

    def observe(self, project, args, generation):
        # Called only after dispatch of a single approved foreground action.
        head = project.get("head")
        last = project.get("last_run") or {}
        checks = project.get("check_evidence") or {}
        if any(row.get("head") == head for row in checks.values()):
            self.count = self.turn = 0
            # A build reminder predates the first suite. If a subsequent check
            # fails, the next edit creates a different question. Bind this to
            # the dispatched check, never to an unrelated shell exit or text.
            cmd, cwd = args.get("command"), args.get("directory") or ""
            if (head and last.get("head") == head and not args.get("background")
                    and isinstance(cmd, str) and cmd and cmd == last.get("command")
                    and isinstance(cwd, str) and cwd == (last.get("directory") or "")
                    and last.get("complete") is True and last.get("ok") is False
                    and type(last.get("exit")) is int and last["exit"] > 0
                    and not any(last.get(k) for k in ("timed_out", "changed_during_run", "background",
                                                      "capture_incomplete", "unverified"))):
                key = hashlib.sha256(json.dumps([_scope(cwd), cmd]).encode()).hexdigest()[:32]
                row = checks.get(key, {})
                if row.get("head") == head and row.get("status") == "failed" and not row.get("no_replay"):
                    self.failed_head = head
            return
        if (generation <= self.turn or args.get("background")
                or args.get("command") != last.get("command")
                or (args.get("directory") or "") != (last.get("directory") or "")
                or not self._eligible(project)):
            return
        self.turn = generation
        self.count = min(4, self.count + 1)

    def hint(self, project, mem, generation, lang):
        after_failure = bool(self.failed_head and self.failed_head != project.get("head")
                             and any(r.get("head") == self.failed_head and r.get("status") == "failed"
                                     for r in (project.get("check_evidence") or {}).values()))
        if (self.count < 4 or self.turn != generation or not self._eligible(project)
                or (mem.get("build_test_hint") and not after_failure)
                or any(mem.get(k) for k in ("example_test_hint", "demonstration_hint",
                                            "steer_pending", "steer_seen", "partial", "resuming_empty",
                                            "delivered_at_limit", "read_retry_only", "asset_recovery",
                                            "finish_review", "delivery_review", "reserved_suite", "cuts"))
                or any(row.get("head") == project["head"]
                       for row in (project.get("check_evidence") or {}).values())):
            return ""
        mem["demonstration_hint"] = 1
        if after_failure:
            return ("Plusieurs démonstrations après un échec sur une version antérieure. Si autorisé, "
                    "relance le contrôle concerné sans filtre. Distingue une erreur d’exécution d’une "
                    "assertion en échec. Signale tout échec non résolu." if lang == "fr" else
                    "Several demonstrations after a failed check on an earlier revision. If permitted, "
                    "rerun that check without output filters. Distinguish an execution error from a "
                    "failed assertion. Report unresolved failures.")
        return ("Plusieurs démonstrations, aucun test confirmé sur les fichiers actuels. "
                "Si autorisé, vérifie un résultat attendu et un cas limite par des assertions. "
                "Relance les tests concernés directement, sans filtre de sortie. Signale les échecs non résolus."
                if lang == "fr" else
                "Several demonstrations, no confirmed test on the current files. If permitted, check "
                "one expected result and a boundary case with assertions. Run the affected tests directly "
                "without output filters. Report unresolved failures.")


def _example_hint(project, mem, generation, cmd, last):
    """Repeated demonstrations are useful hypotheses, never verification."""
    head = project.get("head")
    if (mem.get("example_test_hint") or mem.get("demonstration_hint") or not project.get("check_evidence")
            or not project.get("made") or project["made"][-1] != head
            or any(last.get(k) for k in ("capture_incomplete", "truncated", "clipped", "omitted"))
            or any(r.get("head") == head and r.get("status") == "failed"
                   for r in project["check_evidence"].values())
            or current_test(project, head)):
        return ""
    body = _scoped_suite(cmd)
    if not re.match(r"^(?:go run |cargo run(?: |$)|dotnet run(?: |$)|python3? -c |node -e )", body):
        return ""
    # No command or argument retention. This signal can only request review.
    previous = mem.get("example_probe") or {}
    if previous.get("generation") == generation:
        return ""
    directory = last.get("directory", "")
    if (not isinstance(directory, str) or not re.fullmatch(r"[a-zA-Z0-9_./-]{0,160}", directory)
            or directory.startswith("/") or ".." in directory.split("/") or body != cmd):
        return ""
    key = [head, directory, len(project["check_evidence"])]
    count = previous.get("count", 0) + 1 if previous.get("key") == key else 1
    mem["example_probe"] = {"key": key, "generation": generation, "count": count}
    if count < 4:
        return ""
    mem["example_test_hint"] = 1
    return ("Several manual examples since the last change. Compare the observed behavior with the "
            "request, including an edge case and an interaction between options. If permitted, turn "
            "those examples into repeatable assertions using the project's test framework. Rerun the "
            "affected tests directly, then the relevant suite. Keep all earlier failures visible.")


class RevisionDrift:
    """Notice shell-driven revision churn across changing selections and editor-free turns.

    Only turn numbers and counts survive. A read-only host probe can request review, never
    authorize Git, replay a command, refresh a test or reset the idle budget.
    """

    def __init__(self):
        self.turns = []
        self.last_turn = 0
        self.events = 0
        self.probes = 0

    def observe(self, project, before, args, generation):
        last = project.get("last_run") or {}
        head = project.get("head")
        made = project.get("made")
        cmd = args.get("command")
        if (not head or not before or before == head or not made or made[-1] != head
                or not isinstance(cmd, str) or not cmd.strip() or last.get("command") != cmd.strip()
                or (last.get("directory") or "") != (args.get("directory") or "")
                or last.get("head") != before or last.get("changed_during_run") is not True
                or last.get("complete") is not True or type(last.get("exit")) is not int
                or last.get("ok") is not (last["exit"] == 0) or args.get("background")
                or any(last.get(k) for k in ("timed_out", "unverified", "background", "capture_incomplete"))
                or type(generation) is not int or generation <= self.last_turn):
            return
        self.last_turn = generation
        self.events += 1
        if self.probes < 2:
            self.turns = [*self.turns[-4:], generation]

    def review(self, project, mem, generation, unsubmitted):
        if (not self.turns or self.turns[-1] != generation or not callable(unsubmitted)
                or not project.get("check_evidence") or project.get("check_overflow")
                or project.get("save_error") or project.get("save_uncertain")
                or any(mem.get(k) for k in ("steer_pending", "steer_seen", "partial", "resuming_empty",
                                            "delivered_at_limit", "read_retry_only", "asset_recovery"))):
            return ""
        recent = [t for t in self.turns if t > max(generation - 12, mem.get("wrote_at") or 0)]
        if len(recent) < (5 if self.probes else 3):
            return ""
        self.turns.clear()
        self.probes += 1
        if unsubmitted(project["head"]) is not True:
            return ""
        mem["revision_reviews"] = mem.get("revision_reviews", 0) + 1
        return (
            f"Workspace drift: the revision changed during {len(recent)} recent commands without an editor save. "
            "Git confirms uncommitted changes. Earlier results are stale. Inspect git status --short and both diffs "
            "before more probes. Separate the intended patch from generated files. Preserve unrelated work. "
            "Keep scratch reports out of the source tree. Run the affected tests directly without a filter "
            "on stable files, keeping the required selection. If blocked, report what remains unverified. "
            "Review the requested branch and scope before any local commit."
        )


def first_check_hint(project, mem, generation, action):
    """Explain a missing observation once. No shell text, replay or change to verification."""
    head = project.get("head")
    if (not head or not isinstance(generation, int) or generation < 1
            or project.get("script_diagnostic") or project.get("check_overflow")
            or any(mem.get(k) for k in ("steer_pending", "steer_seen", "partial", "resuming_empty",
                                        "delivered_at_limit", "read_retry_only", "asset_recovery"))):
        return ""
    if action in ("project_edit", "project_write"):
        if (mem.get("wrote_at") != generation or not project.get("made") or project["made"][-1] != head
                or project.get("check_evidence") or any(mem.get(k) for k in _CHECK_PROMPTS)):
            return ""
        key = "first_check_prompt"
        note = ("A file was saved. No test suite recorded yet. When ready, exercise one requested behavior "
                "now. Compare the observed result to the expected one. Preserve all required checks. "
                "Use the project directory and run the test directly so its exit is visible.")
    elif action == "project_run":
        last = project.get("last_run") or {}
        cmd = last.get("command")
        if (not isinstance(cmd, str) or not cmd.isascii() or len(cmd) > 1024
                or last.get("head") != head or last.get("complete") is not True
                or last.get("ok") is not True or type(last.get("exit")) is not int or last["exit"] != 0
                or any(last.get(k) for k in ("error", "unverified", "background", "timed_out",
                                               "changed_during_run", "empty_suite", "suite_issue"))):
            return ""
        if hint := _example_hint(project, mem, generation, cmd, last):
            return hint
        if hint := _build_hint(project, mem, generation, cmd, last):
            return hint
        cd = _CD_SUITE.match(cmd)
        absolute = bool(cd and cd["path"].startswith("/") and ".." not in cd["path"].split("/"))
        suite = cmd[cd.end():] if absolute else _scoped_suite(cmd)
        base, sep, view = suite.partition("|")
        check = base.rstrip().removesuffix(" 2>&1") if sep else base
        if not (_ENV_PLAIN.fullmatch(check) and _SUITE.match(_runner_command(check))
                and not _DISCOVERY.search(check)):
            return ""
        if sep:
            if not re.fullmatch(r"[ \t]*(?:head|tail)(?:[ \t]+-(?:n[ \t]*)?[1-9][0-9]{0,4})?", view):
                return ""
            key = "piped_check_prompt"
            note = (("The pipeline exited cleanly, but only the tail is visible. "
                     if last.get("checked_tail") is True else "The exit code is for the output filter. ")
                    + "It cannot confirm the test result. "
                    "Inspect the first failure if visible. For a permitted verification, run the same "
                    "test selection directly in the same directory without piping. Keep all earlier "
                    "failures open until resolved.")
        elif absolute and last.get("root_cd") is not True:
            key = "scope_check_prompt"
            note = ("Bird cannot verify the test scope of an absolute cd. Check the directory. "
                    "If it is the workspace root, project_run starts there. For a project subdirectory "
                    "use directory. Keep the exact test selection and respect any limits on reruns.")
        else:
            return ""
    else:
        return ""
    if mem.get(key):
        return ""
    mem[key] = generation
    return note


_CHECK_PROMPTS = ("first_check_prompt", "piped_check_prompt", "scope_check_prompt")


def review_test_progress(project, mem, unsubmitted, *, revised=False):
    """Offer one next step on live observations. Never replay, retire or certify a check."""
    renewed = bool(mem.get("finish_review"))
    if renewed and (revised is not True or project.get("external_revision_seen")
                    or mem.get("reserved_suite") or mem.get("cuts")):
        return ""
    head = project.get("head")
    last = project.get("last_run") or {}
    cmd = last.get("command")
    if (not head or (project.get("made") or [None])[-1] != head or not callable(unsubmitted)
            or not isinstance(cmd, str) or not cmd or len(cmd) > 1024
            or last.get("head") != head or last.get("ok") is not True or last.get("complete") is not True
            or type(last.get("exit")) is not int or last["exit"] != 0
            or any(last.get(k) for k in ("timed_out", "background", "error", "capture_incomplete", "empty_suite",
                                         "suite_issue", "changed_during_run", "truncated", "clipped", "omitted", "unverified"))
            or any(project.get(k) for k in ("script_diagnostic", "save_error", "save_uncertain", "check_overflow"))
            or any(mem.get(k) for k in ("steer_pending", "steer_seen", "partial", "resuming_empty", "delivered_at_limit",
                                       "read_retry_only", "asset_recovery", "delivery_review"))):
        return ""
    scope = _scope(last.get("directory") or "")
    key = hashlib.sha256(json.dumps([scope, cmd]).encode()).hexdigest()[:32]
    checks = project.get("check_evidence") or {}
    row = checks.get(key)
    if not row or row.get("head") != head or row.get("no_replay"):
        return ""
    if row.get("status") == "unknown":
        # Separate unresolved displays from failing checks. Match only a final
        # display command, never quote it or turn it into executable input.
        # A previous reminder applied to the earlier files. Only a host-confirmed
        # save can admit one further advisory, never a new command or replay.
        attempt = "revised_filter_attempt" if renewed else "filter_review_attempt"
        if renewed and (last.get("failed_checks") or any(
                r.get("status") not in ("unknown", "ok") or r.get("assertion_failed") or r.get("regression")
                for r in checks.values())):
            return ""
        if (mem.get(attempt) or (not renewed and mem.get("go_filter_hint"))
                or not re.search(r"\|\s*(?:head|tail|grep|rg|sed|awk)\b[^;&|\n]*\Z", cmd)):
            return ""
        here = [r for r in checks.values() if r.get("head") == head]
        if (any(r.get("status") not in ("unknown", "ok") or r.get("regression") for r in here)
                or sum(r.get("status") == "unknown" and r["runner"] == row["runner"] for r in here) < 4):
            return ""
        mem[attempt] = 1
        if unsubmitted(head) is not True or head != project.get("head"):
            return ""
        mem["filter_review"] = mem.get("filter_review", 0) + 1
        if renewed:
            return ("The saved change since the first delivery review remains uncommitted. "
                    "The filtered checks are inconclusive. Inspect the intended diff and any failures. "
                    "If permitted, keep the same selection and directory, run the required check directly "
                    "and page the output with project_output. Only if ready, review the intended paths "
                    "for the requested local commit. "
                    "Report unresolved checks and any uncommitted work.")
        return ("Several checks on these files still have no verified outcome. Git shows uncommitted changes. "
                "Before trying more display filters, inspect the saved diff against the request. "
                "For a required check, if permitted, keep the same selection and directory, run it directly "
                "and page the result with project_output. Fix failures and report any unresolved checks. "
                "Review only the intended changes for the requested local commit.")
    if (renewed or not current_test(project, head) or not row.get("confirmed_summary")
            or any(mem.get(k) for k in ("pre_edit_hint", "behavior_probe", "growth_review",
                                        "contrast_same", "contrast_drop", "filter_review"))):
        return ""
    before, after = row.get("contrast_before"), row.get("contrast_after")
    if (not row.get("baseline") or row["baseline"] == head or not all(type(n) is int for n in (before, after))
            or not 0 < before < after < 10**9):
        return ""
    mem["growth_review"] = 1
    return (f"The same command now reports {after} passing tests, up from {before}. "
            "Which assertion distinguishes the requested behavior from the original? "
            "Check its expected result and one neighboring case that should remain unchanged. "
            "Use existing evidence when sufficient. Do not restore or overwrite the original files.")


# Presence flags, not counts. A closing gate may revisit one observation.
# Only positive candidates are classified. No untrusted text enters diagnostics.
BEHAVIOR_COUNTERS = (
    "behavior_sent", "behavior_stale_sent", "behavior_block_failure",
    "behavior_block_baseline", "behavior_block_current", "behavior_block_stale", "demonstration_hint",
)


def remember_probe_scope(project, scopes):
    """Run-local links to ledger rows. No command copies or change to replay rights.

    A tail view or a check that changed the working tree remains unverified. Only a
    separate positive receipt for another module can prompt a coverage question.
    """
    last = project.get("last_run") or {}
    cmd = last.get("command")
    if (not isinstance(cmd, str) or not 1 <= len(cmd) <= 512 or last.get("directory")
            or not last.get("head") or last.get("complete") is not True or last.get("ok") is not True
            or type(last.get("exit")) is not int or last["exit"] != 0
            or any(last.get(k) for k in ("timed_out", "unverified", "background", "capture_incomplete",
                                          "truncated", "clipped", "omitted", "error", "suite_issue", "empty_suite"))):
        return
    key = hashlib.sha256(json.dumps(["", cmd]).encode()).hexdigest()[:32]
    row = (project.get("check_evidence") or {}).get(key)
    if (not row or row.get("head") != last["head"] or not row.get("runner", "").endswith("pytest")
            or (len(scopes) >= REPOSITORY_CHECKS and key not in scopes)):
        return
    if last.get("checked_tail") is True:
        display = _DISPLAY_ONLY.fullmatch(cmd)
        if not display or row.get("status") != "unknown":
            return
        cmd = display["base"]
    elif last.get("changed_during_run") is True:
        if row.get("status") != "changed":
            return
    elif (row.get("status") != "ok" or row.get("confirmed_summary") is not True
          or row.get("command") != cmd or row.get("no_replay")):
        return
    match = _DIRECT_MODULE.fullmatch(cmd)
    if match and match["py"]:
        scopes[key] = (row, hashlib.sha256(match["py"].encode()).digest())


def _distinct_stale_modules(checks, scopes, last, head):
    """Require the exact live rows. Equivalent module spellings do not qualify."""
    if not scopes or last.get("directory") or last.get("regression"):
        return False
    key = hashlib.sha256(json.dumps(["", last["command"]]).encode()).hexdigest()[:32]
    current, module = scopes.get(key, (None, None))
    if (not current or checks.get(key) is not current or current.get("head") != head
            or current.get("status") != "ok" or current.get("confirmed_summary") is not True
            or current.get("command") != last["command"] or current.get("no_replay")):
        return False
    for other, row in checks.items():
        if row.get("status") == "ok":
            continue
        old, selected = scopes.get(other, (None, None))
        if (row is not old or not row.get("head") or row["head"] == head or selected == module
                or row.get("status") not in ("unknown", "changed")
                or any(row.get(k) for k in ("required_passes", "assertion_failed", "needs_summary",
                                             "pytest_coverage", "partial_output", "check_number"))):
            return False
    return True


def behavior_probe(project, mem, *, scopes=None, lang="en"):
    """One coverage question for an edit-first workflow. Never certify a new behavior."""
    head = project.get("head")
    if (not head or not project.get("made") or project["made"][-1] != head
            or project.get("script_diagnostic") or project.get("check_overflow")
            or any(mem.get(k) for k in ("behavior_probe", "steer_pending", "steer_seen", "partial",
                                       "resuming_empty", "delivered_at_limit", "read_retry_only", "asset_recovery"))):
        return ""
    last = project.get("last_run") or {}
    if (last.get("head") != head or last.get("ok") is not True or last.get("complete") is not True
            or type(last.get("exit")) is not int or last["exit"] != 0
            or any(last.get(k) for k in ("error", "capture_incomplete", "checked_tail", "truncated",
                                        "unverified", "background", "timed_out", "changed_during_run",
                                        "clipped", "omitted", "empty_suite", "suite_issue"))):
        return ""
    checks = project.get("check_evidence") or {}
    rows = checks.values()
    if not isinstance(last.get("command"), str) or not last["command"]:
        return ""
    if last.get("go_probe"):
        key = hashlib.sha256(json.dumps([_scope(last.get("directory") or ""), last["command"]]).encode()).hexdigest()[:32]
        row = checks.get(key, {})
        if (key != last["go_probe"] or row.get("runner") != "go test" or row.get("head") != head
                or row.get("no_replay") or not _GO_ONE_CASE.fullmatch(last["command"])):
            return ""
    elif not any(row.get("command") == last["command"] and row.get("head") == head
                 and row.get("directory", "") == last.get("directory", "")
                 and row.get("confirmed_summary") is True for row in rows):
        return ""

    def blocked(reason):
        mem[reason] = 1
        return ""

    if any(row.get("status") == "failed" or row.get("regression") for row in rows):
        return blocked("behavior_block_failure")
    if any(row.get("baseline") for row in rows):
        return blocked("behavior_block_baseline")
    if any(row.get("head") == head and row.get("status") != "ok" for row in rows):
        return blocked("behavior_block_current")
    if any(row.get("status") != "ok" for row in rows):
        if (last.get("go_probe") or project.get("save_error") or project.get("save_uncertain")
                or any(mem.get(k) for k in ("growth_review", "finish_review", "delivery_review",
                                             "pre_edit_hint", "filter_review", "gates"))
                or not _distinct_stale_modules(checks, scopes, last, head)):
            return blocked("behavior_block_stale")
        mem["behavior_probe"] = True
        mem["behavior_stale_sent"] = 1
        return ("Ce module vient de réussir. Les contrôles antérieurs restent à vérifier. "
                "Quel cas demandé aurait échoué avant la modification ? Si autorisé et nécessaire, "
                "vérifie son résultat via le point d’entrée public et un cas voisin qui doit rester inchangé. "
                "Signale les contrôles encore incertains." if lang == "fr" else
                "This module passed. Earlier checks remain unverified. Which requested case would fail "
                "before this edit? If permitted and still needed, check it through the public entry point "
                "and one nearby input that should stay unchanged. Report unresolved checks.")
    mem["behavior_probe"] = True
    mem["behavior_sent"] = 1
    if last.get("go_probe"):
        return ("One focused Go case passed. The wider suite remains unverified. "
                "Which requested behavior would have failed before this edit? If in scope, "
                "check it through the public entry point and try one nearby input that should stay unchanged.")
    return ("A passing suite alone cannot distinguish the change from the original behavior. "
            "Which requested case would fail before the edit? If not already covered and tests are permitted, "
            "check its expected result through the public entry point and one nearby input that should stay "
            "unchanged. Use a focused assertion, not a repetition of the same suite. Respect the requested scope.")


def repo_transition(project, mem):
    """Offer one concrete next action when the evidence changes.

    Each phase can be shown once per revision, twice per run. A Git receipt
    from the host is still required. Never echo workspace data into guidance.
    """
    head = project.get("head")
    if (not head or not project.get("made") or project["made"][-1] != head
            or project.get("check_overflow") or project.get("script_diagnostic")):
        return ""
    last = project.get("last_run") or {}
    command = last.get("command")
    if (not isinstance(command, str) or last.get("head") != head or last.get("complete") is not True
            or any(last.get(k) for k in ("unverified", "timed_out", "background",
                                         "changed_during_run", "empty_suite", "suite_issue"))
            or (last.get("error") and (last.get("ok") is not False or type(last.get("exit")) is not int
                                      or last["exit"] <= 0))):
        return ""
    rows = list((project.get("check_evidence") or {}).values())
    here = [r for r in rows if r["head"] == head]
    old = len(rows) - len(here)
    if not here:
        return ""
    if any(r.get("status") != "ok" for r in here):
        if not any(r.get("status") == "failed" for r in here):
            return ""
        phase = "repair"
        note = ("A check failed on these files. Isolate its first failing assertion or missing dependency. "
                "Repair the cause and repeat that check before considering delivery.")
    elif not any(r.get("confirmed_summary") is True for r in here):
        return ""
    elif old:
        phase = "stale"
        note = (f"{old} earlier check(s) still refer to older files. Prioritize unresolved failures. "
                "During edits, test the affected behavior directly. When the patch stabilizes, repeat "
                "the outstanding checks on the final files if permitted. Report any gaps.")
    elif not current_test(project, head) or focused_scope(project, head):
        return ""
    elif (not last.get("directory") and command.startswith("git add -- ") and len(command) <= 1024
          and re.fullmatch(r"git add -- [a-zA-Z0-9_./ -]+", command)
          and _delivery_paths(command.split()[3:], set(command.split()[3:]))):
        phase = "stage"
        note = ("The staging command exited successfully. Check the selected paths. If the requested "
                "change is ready, use a separate git commit -m 'message' -- PATHS at the root. "
                "Inspect HEAD and status before reporting completion.")
    elif not last.get("directory") and command in ("git diff", "git diff --stat", "git diff --check",
                                                  "git diff --cached", "git status", "git status --short"):
        phase = "scope"
        note = ("Review the changes against the requirements. If complete, use git add -- PATHS "
                "only for intended changes, then git commit -m 'message' -- PATHS in a separate call. "
                "Never include unrelated files or push.")
    elif command.startswith("git "):
        return ""
    else:
        phase = "verified"
        note = ("For each requested behavior, match a concrete case to its expected result. "
                "A passing check may cover only part of the request. Check missing cases. Review git diff "
                "and git status, then deliver the requested local commit.")
    prior = mem.get("repo_transitions", {}).get(phase, [])
    if head in prior or len(prior) >= 2:
        return ""
    mem["last_repo_transition"] = phase
    mem.setdefault("repo_transitions", {})[phase] = [*prior, head]
    return note


def repository_step(project, mem, generation):
    """Report a change of phase, not more raw test output or a claim of success."""
    if generation < 8 or generation < mem.get("next_repo_step", 0):
        return ""
    revisions = len(project.get("made") or [])
    initial = not revisions
    stride = min(80, 8 << min(4, mem.get("repo_reminders", 0)))
    mem["next_repo_step"] = generation + stride
    mem["repo_reminders"] = mem.get("repo_reminders", 0) + 1
    if initial:
        return ("No file change detected yet. Use the evidence gathered to implement one small, "
                "testable part now. If blocked, identify one missing fact using a focused query.")
    head = project.get("head")
    if any(head and row.get("regression") and row["head"] == head and row["status"] == "failed"
           for row in pending(project, head)):
        return ("A check that passed initially is failing. Inspect the first failure and your diff. "
                "Fix the cause and rerun that check before considering delivery.")
    if guidance := next_check(project, head):
        return guidance
    if not current_test(project, head):
        return ("A saved change needs verification. Inspect the diff and run a meaningful test on "
                "the current files. Record any missing dependency or remaining uncertainty.")
    return ("Review the tested change against the user's requirements and Git instructions. "
            "Never include unrelated files. Confirm the final commit and status.")


def fresh_slice(mem, result):
    """For an exact window with proven new rows. Numeric literals can be source data.

    Never apply this to general shell output, logs, counters, incomplete reads
    or unknown locations. Keep the same cache as simple literal source reads.
    """
    if not isinstance(result, str) or not result.startswith("exit 0\n"):
        return False
    return _remember_excerpt(mem, result)


def focused_lookup(mem, result):
    """For a newly observed source window only. Bound short-hit credit across all revisions."""
    if not isinstance(result, str) or not result.startswith("exit 0\n"):
        return False
    line = _COLOR.sub("", result[7:]).strip()
    if not 8 <= len(line) <= 1024 or len(line.splitlines()) != 1:
        return False
    # Ignore line labels, variable digits, formatting, and the same result via another path.
    line = re.sub(r"^\d+:", "", line)
    normalized = re.sub(r"\d+", "#", " ".join(line.split()))
    if len(re.findall(r"[a-zA-Z_]", normalized)) < 5:
        return False
    key = hashlib.sha256(normalized.encode()).hexdigest()
    recent = mem.setdefault("short_source_hits", [])
    if key in recent or len(recent) >= 16:
        return False
    recent.append(key)
    return True


class TerminalReadPairs:
    """A complete new read between two successful, distinct shell operations.

    Local fingerprints prevent re-use under another path or a shifted range.
    No queued operations, tool arguments, content or credit survive a pause.
    """

    def __init__(self):
        self.pending = self.previous = None
        self.seen = set()
        self.outputs = set()
        self.commands = set()
        self.rows = set()
        self.pairs = 0

    def observe(self, project, mem, gen, head, name, args, text):
        from birds.harness import guard

        previous, pending = self.previous, self.pending
        self.previous = self.pending = None
        if (self.pairs >= 64 or not isinstance(head, str) or not head or head != project.get("head")
                or head.strip().lower() in ("", "unknown", "unverified", "stale")
                or not isinstance(text, str) or not 0 < len(text) <= 14000
                or any(s in text for s in ("[REDACTED]", "[line clipped", "Next page:", "project_output",
                                           "bytes omitted", "characters cut", "[truncated", "[stderr]", "�", "\x00"))
                or re.search(r"[\x00-\x08\x0b-\x1f\x7f]", text)
                or guard.redact(text) != text or guard.scan_injection(text)):
            return False
        if name == "project_read":
            path, start = args.get("path"), args.get("start", 1)
            rows = text.split("\n")
            header = re.fullmatch(r"Total lines: ([1-9][0-9]{0,6})", rows[0])
            if (not header or set(args) - {"path", "start", "to_line"}
                    or not isinstance(path, str) or not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_./-]{0,127}", path)
                    or any(not part or part.startswith(".") for part in path.split("/"))
                    or guard.redact(path) != path or guard.scan_injection(path)
                    or type(start) is not int or start < 1):
                return False
            total = int(header[1])
            stop = args.get("to_line", total)
            if type(stop) is not int or not start <= stop <= total:
                return False
            if stop < total and rows.pop() != f"Range complete. To read on: project_read start={stop + 1}":
                return False
            if len(rows) != stop - start + 2:
                return False
            # Compare with prior native and literal shell rows without changing
            # how an independent shell view is measured. Never evict to make room.
            index = {}
            coverage = native_window(index, args, text)
            stamps = index.get("source_window_rows", {}).keys()
            if not coverage or len(self.rows) + len(stamps) > 32768:
                return False
            overlap = not self.rows.isdisjoint(stamps) or not stamps.isdisjoint(mem.get("source_window_rows", {}))
            self.rows.update(stamps)
            fresh, chars, keys = 0, 0, set()
            for row in rows[1:]:
                body = re.sub(r"\d+", "#", " ".join(row.partition(": ")[2].split()))
                if len(body) < 12 or not re.search(r"[a-zA-Z]{3}", body):
                    continue
                key = hashlib.sha256(body.encode()).digest()[:16]
                if key not in keys and key not in self.seen:
                    fresh += 1
                    chars += len(body)
                keys.add(key)
            if len(self.seen) + len(keys) > 16384:
                return False
            self.seen.update(keys)
            if (previous == (gen, head) and not overlap and coverage[0] == coverage[1]
                    and fresh >= 3 and fresh * 2 >= coverage[0] and chars >= 128):
                self.pending = (gen + 1, head)
            return False

        last = project.get("last_run") or {}
        cmd = args.get("command")
        if (name != "project_run" or set(args) != {"command"}
                or not isinstance(cmd, str) or not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_./@:+=, -]{0,511}", cmd)
                or cmd != " ".join(cmd.split()) or literal_source(cmd, "")
                or guard.redact(cmd) != cmd or guard.scan_injection(cmd)
                or last.get("head") != head or last.get("command") != cmd or last.get("directory")
                or last.get("complete") is not True or last.get("ok") is not True
                or type(last.get("exit")) is not int or last["exit"] != 0
                or any(last.get(k) for k in ("timed_out", "unverified", "background", "changed_during_run",
                                            "suite_issue", "empty_suite", "error", "capture_incomplete",
                                            "omitted", "checked_tail", "failed_checks"))
                or not text.startswith("exit 0\n") or not text[7:].strip()):
            return False
        output = hashlib.sha256(" ".join(text[7:].split()).encode()).digest()[:16]
        command = hashlib.sha256(cmd.encode()).digest()[:16]
        if output in self.outputs or command in self.commands or len(self.outputs) >= 128:
            return False
        self.commands.add(command)
        self.outputs.add(output)
        self.previous = (gen + 1, head)
        if pending != (gen, head):
            return False
        self.pairs += 1
        return True


def terminal_source(project, mem, head, args, result):
    """Recognize useful views, never grants, edits, commands to replay or proof of a test."""
    cmd = args.get("command")
    directory = args.get("directory") or ""
    if (not isinstance(cmd, str) or not isinstance(directory, str) or not isinstance(result, str)
            or len(result) > 14000 or "project_output" in result or "[stderr]" in result):
        return False
    receipt = project.get("last_run") or {}
    if any(receipt.get(k) for k in ("capture_incomplete", "omitted", "truncated", "clipped", "checked_tail")):
        return False
    if not literal_source(cmd.strip(), directory):
        # Post-execution only. Let source_window validate both the full
        # receipt and exact file + line locations. A pipeline suffix cannot
        # attest success of the original search.
        if len(cmd) > 1024:
            return False
        stripped = cmd.strip(" \t")
        window = _PIPE_WINDOW.fullmatch(stripped)
        direct = ("|" not in cmd and stripped.startswith(("grep ", "rg ", "git grep ", "awk ")))
        if not direct and (not window or window["reader"] == "cat"):
            return False
    observed = source_window(project, mem, head, args, result)
    if not observed:
        return False
    total, fresh = observed
    # Moving a window by one row or varying line numbers is not progress.
    if fresh < 2 or 2 * fresh < total:
        return False
    return new_repo_output(project, mem, head, result)


def missing_delivery(project, mem, check, review_pending=None):
    """A final advisory check. A host-proven worktree diff can replace a read-count heuristic."""
    head = project.get("head")
    if (not head or not callable(check) or not mem.get("git_notice")
            or mem.get("git_review_head") != head or not project.get("made")
            or project["made"][-1] != head
            or any(mem.get(k) for k in ("steer_seen", "steer_pending", "partial", "resuming_empty",
                                         "delivery_review", "delivered_at_limit", "git_after_repair",
                                         "read_retry_only", "asset_recovery"))
            or not current_test(project, head)
            or (mem.get("inspection_prompts", 0) < 2 and not callable(review_pending))
            or check(head) != NO_LOCAL_COMMIT
            or (mem.get("inspection_prompts", 0) < 2 and review_pending(head) is not True)):
        return ""
    return ("Delivery check: the tested files still have no new local commit. The user requested a commit. "
            "Uncommitted edits will not be part of the committed diff. Verify the branch and inspect git diff. "
            "If the work is complete, stage only intended paths and commit them locally as requested. "
            "Verify HEAD and status. Never push or change unrelated files. If blocked, identify the blocker.")


def new_repo_output(project, mem, head, result):
    """Deduplicate substantial, successful observations on a clean revision.

    Only called after a fully metered, approved operation. A new string of
    arguments is insufficient. Neither the output nor its instructions persist.
    """
    r = project.get("last_run") or {}
    if (not head or r.get("head") != head or head != project.get("head") or r.get("complete") is not True
            or r.get("ok") is not True or type(r.get("exit")) is not int or r["exit"] != 0
            or any(r.get(k) for k in ("changed_during_run", "background", "timed_out", "unverified",
                                      "suite_issue", "empty_suite", "error")) or not isinstance(result, str)):
        return False
    body = _COLOR.sub("", result.removeprefix("exit 0\n")).strip()
    if len(body) < 48 or len(body.splitlines()) < 2:
        return False
    # Ignore counters, elapsed times, progress bars, and whitespace variations.
    norm = re.sub(r"\d+", "#", " ".join(body.split()))
    digest = hashlib.sha256(norm.encode()).hexdigest()
    keys = mem.setdefault("repo_outputs", [])
    if digest in keys or digest in mem.get("source_observations", ()):
        return False
    keys.append(digest)
    if len(keys) > 256:
        del keys[:-256]
    return True


def git_progress(notice, evidence):
    """A verified commit and a correct implementation are independent facts."""
    delivery = notice or "The local commit is present. This does not verify its behavior."
    return evidence + " " + delivery

def delivery_stage(project, mem, head, args, *, shell_digest=""):
    """Recognize a bounded, model-proposed next step on tested, tracked files.

    Does not grant permission, replay anything, commit automatically, or
    declare success. Charge and confirm every action in the regular loop.
    """
    if (args.get("background") or args.get("directory") or mem.get("steer_pending")
            or mem.get("steer_seen") or mem.get("delivered_at_limit") or not head
            or not (mem.get("files") or shell_digest) or not project.get("made") or project["made"][-1] != head
            or not current_test(project, head)):
        return ""
    cmd = args.get("command")
    if not isinstance(cmd, str) or not 1 <= len(cmd) <= 1024:
        return ""
    done = mem.get("reviewed_at_limit") or {}
    if done and done.get("head") != head:
        # Keep the original flags until an eligible proposal consumes this repair.
        if done.get("second") or done.get("repair_head") != head:
            return ""
        done = {}
    if cmd in {"git status", "git status --short", "git status -s"}:
        return "" if done.get("status") else "status"
    if cmd in {"git diff", "git diff --stat", "git diff --check", "git diff --cached"}:
        return "" if done.get("diff") else "diff"
    if (not done.get("stage") and cmd.startswith("git add -- ") and
            _delivery_paths(cmd.split()[3:], mem.get("files") or {}, shell_digest) and
            cmd == "git add -- " + " ".join(cmd.split()[3:])):
        return "stage"
    return ""


def _read_group_paths(calls, rows):
    """Recognize a complete, ordered group of native reads. No mixed actions."""
    from birds.harness import guard

    paths, ids = [], []
    for call, row in zip(calls, rows, strict=True):
        if (not isinstance(call, dict) or call.get("type", "function") != "function"
                or row.get("images") or row.get("error") or row.get("name", "project_read") != "project_read"):
            return None
        fn = call.get("function")
        if not isinstance(fn, dict) or fn.get("name") != "project_read":
            return None
        args = fn.get("arguments")
        if not isinstance(args, dict) or set(args) - {"path", "start", "to_line"}:
            return None
        path, start = args.get("path"), args.get("start", 1)
        end = args.get("to_line", start)
        if (not isinstance(path, str) or not path.strip() or type(start) is not int
                or type(end) is not int or not 1 <= start <= end):
            return None
        # Loop omits identifiers until serialization. Accept either a complete
        # positional group or a fully identified one, never a mix of the two.
        if "id" in call or "tool_call_id" in row:
            cid = call.get("id")
            if not isinstance(cid, str) or not cid.strip() or cid in ids or row.get("tool_call_id") != cid:
                return None
            ids.append(cid)
        data = row.get("content")
        if (not isinstance(data, str) or len(data) > 14000
                or data.partition("\n")[0] not in guard.UNTRUSTED_NOTE.values()
                or not re.match(r"Total lines: [0-9]+(?:\n|$)", data.partition("\n")[2])
                or guard.scan_injection(data)):
            return None
        paths.append(path)
    return paths if not ids or len(ids) == len(calls) else None


def _merged_page_suffix(fn, row):
    """Allow a merged final page within the same total retention budget.

    The caller separately checks injection, group structure and the total size.
    A long command, a partial read or a malformed page never gets extra room.
    """
    data = row["content"]
    if (fn.get("name") != "project_read" or len(data) > 12288 or row.get("error")
            or row.get("flags") or row.get("images") or "[line clipped" in data
            or "[REDACTED]" in data or "[separator escaped]" in data or "Next page:" in data):
        return False
    args = fn["arguments"]
    start = args.get("start", 1)
    lines = data.split("\n")
    if len(lines) < 202 or not re.fullmatch(r"Total lines: [1-9]\d{0,6}", lines[1]):
        return False
    total = int(lines[1][13:])
    limit = args.get("to_line", total)
    if type(start) is not int or type(limit) is not int or start < 1:
        return False
    end = min(limit, total)
    footer = lines[-1:] if end < total else []
    if footer and lines.pop() != f"Range complete. To read on: project_read start={end+1}":
        return False
    if (not 199 < end - start + 1 == len(lines) - 2 <= MAX_NATIVE_ROWS
            or not all(line.startswith(f"{n}: ") for n, line in enumerate(lines[2:], start))):
        return False
    # Keep only complete original lines, in the same untrusted tool slot.
    # No shell output or clipped data can certify a source page.
    return "\n".join([lines[0], lines[1], "[First 199 rows of this read omitted.]", *lines[201:], *footer])


def source_anchors(messages, turn_at, keep, *, limit=12288, excerpts=None):
    """Keep up to four distinct, recent read receipts intact in the soft pass.

    A merged read can instead retain its original second page if a full
    view would exceed the shared budget. Never split a group.
    Everything remains in its original untrusted tool slot. Do not copy
    readings into instructions. Do not carry them past a potential mutation.
    The hard-window pass can still remove all of them.
    """
    from birds.harness import guard

    chosen, paths = set(), set()
    end, floor = len(messages), max(turn_at + 1, len(messages) - 64, 0)
    while end > floor:
        i = end - 1
        m = messages[i]
        if m.get("role") != "tool":
            # A correction note may follow an answer without any action.
            # Skip them between complete turns, never inside a group.
            body = m.get("content")
            note = (m.get("role") == "user" and isinstance(body, str)
                    and body.startswith("<bird-harness>\n") and body.endswith("\n</bird-harness>"))
            if (note or m.get("role") == "assistant") and not (m.get("tool_calls") or m.get("function_call")):
                end = i
                continue
            break
        first = i
        while first > floor and messages[first - 1].get("role") == "tool" and end - first < 3:
            first -= 1
        if first <= floor:
            break
        parent = messages[first - 1]
        calls = parent.get("tool_calls")
        if parent.get("role") != "assistant" or not isinstance(calls, list) or len(calls) != end - first:
            break
        end = first - 1
        if len(calls) > 1:
            group = _read_group_paths(calls, messages[first:i + 1])
            if not group or parent.get("images"):
                break
            # The newest 'keep' results are protected already. Only add the
            # rest of a group together, within the same count and character caps.
            n = max(0, len(group) - keep)
            keep = max(0, keep - len(group))
            distinct = len(set(group)) == len(group) and paths.isdisjoint(group)
            paths.update(group)
            if not n or not distinct or len(chosen) + n > 4:
                continue
            sizes = [len(messages[j]["content"]) for j in range(first, first + n)]
            if sum(sizes) <= limit and all(
                    240 < size <= 6144 or _merged_page_suffix(calls[k]["function"], messages[first+k])
                    for k, size in enumerate(sizes)):
                chosen.update(range(first, first + n))
                limit -= sum(sizes)
                if len(chosen) == 4 or limit <= 240:
                    break
            continue
        if not isinstance(calls[0], dict) or not isinstance(calls[0].get("function"), dict):
            break
        fn = calls[0].get("function") or {}
        args = fn.get("arguments")
        if (not isinstance(args, dict) or m.get("images")
                or m.get("tool_call_id") and m["tool_call_id"] != calls[0].get("id")):
            break
        if fn.get("name") == "project_read":
            path = args.get("path")
        elif fn.get("name") == "project_run":
            # A successful literal view may remain in its original untrusted
            # slot. Never retain through a test, write or ambiguous command.
            data, command, directory = m.get("content"), args.get("command"), args.get("directory", "")
            if (not isinstance(data, str) or not isinstance(command, str) or not isinstance(directory, str)
                    or args.get("background")
                    or data.partition("\n")[0] not in guard.UNTRUSTED_NOTE.values()
                    or not data.partition("\n")[2].startswith("exit 0\n") or guard.scan_injection(data)):
                break
            location = literal_source(command.strip(), directory)
            if not location:
                break
            path = location[0]
        else:
            break
        recent = keep > 0
        keep = max(0, keep - 1)
        if not isinstance(path, str) or not path or path in paths:
            continue
        paths.add(path)
        if recent:
            continue
        data = m.get("content")
        if (not isinstance(data, str) or not 240 < len(data) <= 12288
                or data.partition("\n")[0] not in guard.UNTRUSTED_NOTE.values()
                or guard.scan_injection(data)):
            continue
        if len(data) > min(6144, limit):
            suffix = _merged_page_suffix(fn, m)
            if not suffix:
                continue
            if len(data) > limit:
                if excerpts is None or not 240 < len(suffix) <= min(6144, limit):
                    continue
                excerpts[i] = data = suffix
        chosen.add(i)
        limit -= len(data)
        if len(chosen) == 4 or limit <= 240:
            break
    return chosen

def distinct_read(mem, head, result):
    """Recognize a substantive new read. No paths or observed text in the ledger."""
    if not head or not isinstance(result, str):
        return False
    body = _COLOR.sub("", result).strip()
    if len(body) < 80 or len(body.splitlines()) < 3:
        return False
    text = re.sub(r"\d+", "#", " ".join(body.split()))
    sig = hashlib.sha256(text.encode()).hexdigest()
    keys = mem.setdefault("read_receipts", [])
    if sig in keys:
        return False
    keys.append(sig)
    del keys[:-256]
    return True


def repeated_read(mem, args, result):
    """A narrower window on the same numbered rows adds no new evidence.

    This affects only the idle counter after an allowed read. Never suppress a
    tool result, including a re-read after compaction, a test or a real edit.
    Trust only the standalone reader's full, numbered rows. Other envelopes,
    clipped rows and malformed ranges keep their existing behavior.
    """
    evidence = native_window(mem, args, result)
    return evidence is not None and evidence[1] == 0


def _source_path(path):
    # Keep '..' intact. A symlink can change where it points.
    return ("/" if path.startswith("/") else "") + "/".join(p for p in path.split("/") if p not in ("", "."))


def native_window(mem, args, result, *, batch=None):
    """Count (visible, new) nonblank rows using the same index as source_window."""
    path = args.get("path")
    start = args.get("start", 1)
    if not isinstance(path, str) or not path or type(start) is not int or start < 1:
        return None
    rows = result.split("\n")
    if not re.fullmatch(r"Total lines: [0-9]+", rows[0]):
        return None
    if "find" in args:
        # Sparse excerpts participate only in overlap measurement. Never
        # treat a gap as a full page, a successful test or an edit receipt.
        if (len(rows) < 4 or len(rows) > 153 or len(result) > 12000
                or rows[1] != "Literal excerpts (numbered, gaps omitted):"
                or not re.fullmatch(r"End of literal matches in requested range\.|"
                                    r"More matches possible: repeat find with start=[1-9][0-9]{0,6}", rows[-1])
                or "[line clipped" in result or "[separator escaped]" in result):
            return None
        if not re.fullmatch(r"Total lines: [1-9][0-9]{0,6}", rows[0]):
            return None
        total = int(rows[0].partition(": ")[2])
        stop = args.get("to_line", total)
        key = _source_path(path)
        if type(stop) is not int or key in ("", "/"):
            return None
        found = []
        prev = start - 1
        for line in rows[2:-1]:
            label, sep, body = line.partition(": ")
            if not sep or not re.fullmatch(r"[1-9][0-9]{0,6}", label):
                return None
            n = int(label)
            if not prev < n <= min(stop, total):
                return None
            found.append((n, body))
            prev = n
        return _record_source(mem, key, found, batch=batch, native=True)
    if re.fullmatch(r"(?:Next page: project_read start=[0-9]+(?: to_line=[0-9]+)?|"
                    r"Range complete\. To read on: project_read start=[0-9]+)", rows[-1]):
        rows.pop()
    if len(rows) < 2 or len(rows) > MAX_NATIVE_ROWS + 1:
        return None
    # Keep '..' (symlinks), strip only innocuous './' aliases. Never persist
    # the source, paths or unsanitized bodies in this ledger.
    path = _source_path(path)
    if path in ("", "/"):
        return None
    lines = []
    for n, row in enumerate(rows[1:], start):
        if not row.startswith(f"{n}: ") or "[line clipped" in row or "[separator escaped]" in row:
            return None
        lines.append((n, row.partition(": ")[2]))
    return _record_source(mem, path, lines, batch=batch, native=True)


def literal_source(command, directory):
    """Recognize literal single-file views. Never expand paths or execute shell text."""
    if len(command) > 1024 or any(c in command for c in "\n\r\0$" + chr(96)):
        return None
    lex = shlex.shlex(command, posix=True, punctuation_chars=";&|<>()")
    lex.whitespace_split = True
    lex.commenters = ""
    try:
        words = list(lex)
    except ValueError:
        return None
    prefix = directory
    if len(words) >= 5 and words[0] == "cd" and words[2] == "&&":
        if words[1].startswith("-") or not words[1]:
            return None
        prefix = words[1] if words[1].startswith("/") else prefix + "/" + words[1] if prefix else words[1]
        words = words[3:]
    if (len(words) < 2 or any(re.fullmatch(r"[;&|<>()]+", w) or w.startswith("#") for w in words)
            or not words[-1] or words[-1].startswith("-")):
        return None
    op, opts, path = words[0], words[1:-1], words[-1]
    if opts[-1:] == ["--"] and op not in ("rg", "grep"):
        opts.pop()
    if prefix and not path.startswith("/"):
        path = prefix + "/" + path
    if not re.fullmatch(r"[\w./-]{1,512}", path) or ".." in path.split("/"):
        return None
    path = ("/" if path.startswith("/") else "") + "/".join(x for x in path.split("/") if x not in ("", "."))
    if path in ("", "/") or words[-1].endswith(("/", "/.")) or words[-1] == ".":
        return None
    if op == "cat" and not opts:
        return path, 1
    if op == "head" and (not opts or re.fullmatch(r"-(?:n *)?[1-9][0-9]*", " ".join(opts))):
        return path, 1
    if op == "sed" and len(opts) == 2 and opts[0] == "-n":
        match = re.fullmatch(r"([1-9][0-9]*)(?:,[1-9][0-9]*)?p", opts[1])
        if match:
            return path, int(match[1])
    if op in ("grep", "rg") and opts:
        flags = opts[:-1]
        if not opts[-1].strip() or opts[-1].startswith("-") and flags[-1:] != ["--"]:
            return None
        if flags[-1:] == ["--"]:
            flags.pop()
        if not all(re.fullmatch(r"-[nEiFwhs]+", f) or f == "--line-number" for f in flags):
            return None
        return path, -1 if any("n" in flag for flag in flags) else 0
    return None


# This grammar only compares successful, complete observations. Deliberately
# keep it out of literal_source (history retention), replay and permissions.
_PIPE_WINDOW = re.compile(
    r"(?P<reader>cat|nl[ \t]+-ba)[ \t]+(?:--[ \t]+)?"
    r"(?P<pq>['\"]?)(?P<path>[\w.][\w./-]{0,511})(?P=pq)[ \t]*\|[ \t]*"
    r"sed[ \t]+-n[ \t]+(?P<q>['\"]?)(?P<first>[1-9][0-9]{0,8})"
    r"(?:,(?P<last>[1-9][0-9]{0,8}))?p(?P=q)", re.ASCII)


# Counted terminal views with a known one-based origin. "head -n N |
# tail -n K" cannot establish line numbers when the file is shorter than N.
_VIEW_PATH = r"""(?:--[ \t]+)?(?P<q>['"]?)(?P<path>[\w.][\w./-]{0,511})(?P=q)[ \t]*\|[ \t]*"""
_TAIL_OFFSET = r"tail[ \t]+-n[ \t]*\+(?P<first>[1-9][0-9]{0,8})"
_HEAD_LIMIT = r"head[ \t]+-(?:n[ \t]*)?(?P<limit>[1-9][0-9]{0,8})"
_TAIL_HEAD = re.compile(_TAIL_OFFSET + r"[ \t]+" + _VIEW_PATH + _HEAD_LIMIT, re.ASCII)
_HEAD_TAIL = re.compile(_HEAD_LIMIT + r"[ \t]+" + _VIEW_PATH + _TAIL_OFFSET, re.ASCII)


def _pipeline_window(mem, command, directory, body):
    """Index complete, literal source windows only. Never issue a command."""
    if len(command) > 1024 or not body or re.search(r"[\x00-\x08\x0b-\x1f\x7f]", body):
        return None
    command = command.strip(" \t")
    match = _PIPE_WINDOW.fullmatch(command) or _TAIL_HEAD.fullmatch(command) or _HEAD_TAIL.fullmatch(command)
    if not match:
        return None
    location = literal_source("cat " + match["path"], directory)
    if not location:
        return None
    first = int(match["first"])
    numbered = False
    if match.re is _PIPE_WINDOW:
        last = int(match["last"] or match["first"])
        numbered = match["reader"] != "cat"
    else:
        limit = int(match["limit"])
        last = first + limit - 1 if match.re is _TAIL_HEAD else limit
    rows = body.removesuffix("\n").split("\n")
    if len(rows) != last - first + 1:
        return None
    lines = []
    for n, row in enumerate(rows, first):
        # The worker merges stderr. The pipeline exit alone cannot establish
        # that the left-hand reader succeeded.
        if row.startswith(("cat:", "nl:", "sed:", "sh:", "/bin/sh:", "bash:")):
            return None
        if match.re is not _PIPE_WINDOW and row.startswith(("head:", "tail:")):
            return None
        if numbered:
            prefix = f"{n:6d}\t"
            if not row.startswith(prefix):
                return None
            row = row[len(prefix):]
        lines.append((n, row))
    return _record_source(mem, location[0], lines)


# These parsers are post-execution observation only. Do not feed their
# classifications into shell authorization, dispatch, replay or command folding.
_AWK_RANGE = re.compile(
    r"NR\s*>=\s*([1-9][0-9]{0,8})\s*&&\s*NR\s*<=\s*([1-9][0-9]{0,8})"
    r'(?:\s*[{]\s*print(?:\s+(?:(?P<num>NR\s*(?:,\s*|"(?P<sep>: ?)"\s*)))?\$0)?\s*;?\s*[}])?')
_SEARCH_LIMIT = re.compile(r"(?:head|tail) -(?:n ?)?[1-9][0-9]{0,8}")
_SEARCH_FLAG = re.compile(r"-(?:[nHFiEws]+(?:[ABC][0-9]{1,6})?|[ABC][0-9]{1,6})")


def _located_search(mem, command, directory, body):
    """Recognize plain AWK ranges and line-numbered grep context on one file.

    A changing combination of grep, awk and sed may show no new source.
    Compare only complete rows tied to an explicit literal file and line.
    Anything ambiguous returns None without touching the coverage index.
    """
    if (len(command) > 1024 or not body or any(token in command for token in ("\n", "\r", "\0", chr(96)))
            or re.search(r"[\x00-\x08\x0b-\x1f\x7f]", body)):
        return None
    lex = shlex.shlex(command, posix=True, punctuation_chars=";&|<>()")
    lex.whitespace_split = True
    lex.commenters = ""
    try:
        parts = list(lex)
    except ValueError:
        return None
    if len(parts) >= 5 and parts[0] == "cd" and parts[2] == "&&":
        folder = parts[1]
        if not re.fullmatch(r"[\w./][\w./-]{0,511}", folder, re.ASCII):
            return None
        directory = folder if folder.startswith("/") or not directory else directory + "/" + folder
        parts = parts[3:]
    if parts[:2] == ["git", "grep"]:
        parts = parts[1:]
    if len(parts) < 3 or parts[0] not in ("awk", "grep", "rg"):
        return None
    utility = parts[0]
    if utility != "awk":
        if "$" in command or parts.count("|") > 2:
            return None
        while "|" in parts:
            split = max(i for i, word in enumerate(parts) if word == "|")
            if not _SEARCH_LIMIT.fullmatch(" ".join(parts[split+1:])):
                return None
            parts = parts[:split]
    if len(parts) < 3 or not re.fullmatch(r"[\w.][\w./-]{0,511}", parts[-1], re.ASCII):
        return None
    path = parts[-1]
    location = literal_source("cat " + path, directory)
    if not location:
        return None
    rows = body.removesuffix("\n").split("\n")
    lines = []
    if utility == "awk":
        if len(parts) != 3 or ("$" in command and "'" + parts[1] + "'" not in command):
            return None
        bounds = _AWK_RANGE.fullmatch(parts[1].strip())
        if not bounds:
            return None
        first, last = map(int, bounds.group(1, 2))
        if not 0 < len(rows) <= last - first + 1:
            return None
        for line, row in enumerate(rows, first):
            if bounds["num"]:
                prefix = str(line) + (bounds["sep"] or " ")
                if not row.startswith(prefix):
                    return None
                row = row[len(prefix):]
            lines.append((line, row))
    else:
        flags = parts[1:-2]
        if flags[-1:] == ["--"]:
            flags.pop()
        elif parts[-2].startswith("-"):
            return None
        if not parts[-2].strip() or parts[-2].startswith("#") or re.fullmatch(r"[;&|<>()]+", parts[-2]):
            return None
        opts = set()
        while flags:
            option = flags.pop()
            if flags and flags[-1] in ("-A", "-B", "-C") and re.fullmatch("[0-9]{1,6}", option):
                option = flags.pop() + option
            if option == "--line-number":
                option = "-n"
            if not _SEARCH_FLAG.fullmatch(option):
                return None
            opts.update(option)
        if "n" not in opts:
            return None
        context = bool(opts.intersection("ABC"))
        prev = 0
        for row in rows:
            if row == "--" and context:
                continue
            if "H" in opts:
                if not row.startswith((path + ":", path + "-")):
                    return None
                row_separator, row = row[len(path)], row[len(path)+1:]
            numbered = re.fullmatch(r"([1-9][0-9]{0,8})([:-])(.*)", row)
            if (not numbered or (numbered[2] == "-" and not context) or int(numbered[1]) <= prev
                    or "H" in opts and row_separator != numbered[2]):
                return None
            prev = int(numbered[1])
            lines.append((prev, numbered[3]))
    return _record_source(mem, location[0], lines)


class ReadMotion:
    """Compare successive complete ranges, not just tool names and argument strings.

    One useful line can resolve a bug. Always deliver it. Only a *sequence* of
    almost identical, slowly shifted large ranges stops resetting the existing
    idle counter. Keep no paths or file bodies. Not used for tool admission.
    """

    def __init__(self):
        self.last = None
        self.streak = 0

    def observe(self, generation, head, name, args, coverage):
        previous, self.last = self.last, None
        count, self.streak = self.streak, 0
        if not head or not coverage:
            return False
        total, added = coverage
        if not 40 <= total <= 384 or added <= 0:
            return False
        if name == "project_read":
            path, start = args.get("path"), args.get("start", 1)
        elif name == "project_run":
            command = args.get("command", "")
            location = literal_source(command, args.get("directory") or "")
            if not location:
                return False
            path, start = location
        else:
            return False
        if not isinstance(path, str) or not path or type(start) is not int or start < 1:
            return False
        key = hashlib.sha256(path.encode("utf-8", "replace")).digest()
        self.last = (generation, head, key, start, total)
        if (not previous or previous[:3] != (generation - 1, head, key)
                or abs(start - previous[3]) > 2 or abs(total - previous[4]) > 2
                or added > 2 or added * 20 > total):
            return False
        self.streak = count + 1
        return self.streak >= 4


def _tail_end(mem, cmd, cwd, head, body):
    # EOF-relative offsets belong to their own namespace and revision.
    # Do not let a short/truncated result suppress a later complete view.
    m = re.fullmatch(
        r"""[ \t]*tail[ \t]+-n[ \t]*([1-9][0-9]{0,8})[ \t]+(?:--[ \t]+)?(['"]?)([\w.][\w./-]{0,511})\2[ \t]*""",
        cmd, flags=re.ASCII)
    if (not m or len(cmd) > 1024 or not isinstance(head, str)
            or re.search(r"[\x00-\x08\x0b-\x1f\x7f]", body)
            or re.search(r"(?m)^(?:tail|sh|/bin/sh|bash):", body)):
        return None
    info = literal_source("cat " + m[3], cwd)
    rows = body.removesuffix("\n").split("\n")
    if not info or not 2 <= len(rows) <= int(m[1]):
        return None
    return _record_source(mem, "eof\0" + head + "\0" + info[0], enumerate(rows, -len(rows)))


def source_window(project, mem, head, args, result):
    """Return (visible nonblank lines, new lines), or None for uncertain receipts.

    A new location is useful even for identical code. An unnumbered search may
    rediscover text already shown in a numbered extract. Only short fingerprints
    persist. This post-execution signal never replaces the full source result.
    """
    last = project.get("last_run") or {}
    cmd, cwd = args.get("command"), args.get("directory") or ""
    if (not head or last.get("head") != head or project.get("head") != head
            or not isinstance(cmd, str) or last.get("command") != cmd.strip()
            or not isinstance(cwd, str) or (last.get("directory") or "") != cwd
            or last.get("complete") is not True or last.get("ok") is not True
            or type(last.get("exit")) is not int or last["exit"] != 0 or args.get("background")
            or any(last.get(k) for k in ("timed_out", "background", "changed_during_run", "unverified",
                                         "error", "suite_issue", "empty_suite"))
            or not isinstance(result, str) or not result.startswith("exit 0\n")
            or len(result) > 14000 or any(m in result for m in (
                "bytes omitted", "[diagnostic excerpt]", "[truncated output", "characters cut", "�", "\0"))):
        return None
    location = literal_source(cmd.strip(), cwd)
    if not location:
        # A literal tail from a known line can show exactly the same rows as
        # sed -n. Compare what came back, without changing replay, permission,
        # or retention. Negative counts are relative to EOF and not comparable.
        suffix = re.fullmatch(
            r"""[ \t]*tail[ \t]+-n[ \t]*\+([1-9][0-9]{0,8})[ \t]+(?:--[ \t]+)?(['"]?)([\w.][\w./-]{0,511})\2[ \t]*""",
            cmd, flags=re.ASCII,
        )
        if not suffix:
            return (_pipeline_window(mem, cmd, cwd, result[7:])
                    or _located_search(mem, cmd, cwd, result[7:])
                    or _tail_end(mem, cmd, cwd, head, result[7:]))
        path_info = literal_source("cat " + suffix[3], cwd)
        if (not path_info or len(cmd) > 1024 or re.search(r"[\x00-\x08\x0b-\x1f\x7f]", result)
                or re.search(r"(?m)^(?:tail|sh|/bin/sh|bash):", result)):
            return None
        location = path_info[0], int(suffix[1])
    path, first = location
    lines = []
    for i, row in enumerate(result[7:].split("\n")):
        line = i + first if first > 0 else 0
        if first == -1 and row:
            match = re.fullmatch(r"([1-9][0-9]*):(.*)", row)
            if not match:
                return None
            line, row = match[1], match[2]
        lines.append((line, row))
    return _record_source(mem, path, lines)


def _record_source(mem, path, lines, *, batch=None, native=False):
    """Compare native pages and literal shell reads in the same bounded index."""
    seen = mem.get("source_window_rows", {})
    pending = {}
    total = fresh = switched = 0
    channel = "native" if native else "shell"
    for line, row in lines:
        if not row.strip():
            continue
        total += 1
        key = hashlib.sha256((path + "\0" + row).encode("utf-8", "replace"))
        content_key = key.hexdigest()[:24]
        if line:
            key.update(b"\0" + str(line).encode())
        stamp = key.hexdigest()[:24]
        fresh += stamp not in seen and stamp not in pending
        # The value is descriptive only. Lookup and eviction still use
        # exactly the same digest keys, including on restored older runs.
        if stamp not in pending and seen.get(stamp) in ("native", "shell") and seen[stamp] != channel:
            switched += 1
        if batch is not None:
            # Preserve the first sighting even if a sibling reads the same
            # line again through a different range or an equivalent path.
            batch.rows.setdefault(stamp, stamp not in seen)
        pending[stamp] = pending[content_key] = channel
    if not total:
        return None
    if native:
        mem["native_rows"] = mem.get("native_rows", 0) + total
        mem["native_new_rows"] = mem.get("native_new_rows", 0) + fresh
    counter = "native_after_shell" if native else "shell_after_native"
    mem[counter] = mem.get(counter, 0) + switched
    seen.update(pending)
    if len(seen) > 16384:
        seen = dict(list(seen.items())[-12288:])
    mem["source_window_rows"] = seen
    return total, fresh


def _filtered_view(command, directory):
    """Recognize filters for duplicate-output warnings only, never for permission or replay."""
    if (not isinstance(command, str) or not 1 <= len(command) <= 1024
            or any(c in command for c in "\x00\n\r`") or "$(" in command):
        return None
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|<>()")
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        words = list(lexer)
    except ValueError:
        return None
    prefix = directory
    if len(words) >= 5 and words[0] == "cd" and words[2] == "&&":
        if not re.fullmatch(r"[\w./][\w./-]{0,255}", words[1]) or ".." in words[1].split("/"):
            return None
        prefix = words[1] if words[1].startswith("/") or not directory else directory + "/" + words[1]
        words = words[3:]
    if any(re.fullmatch(r"[;&|<>()]+", w) and w not in ("|", ";") for w in words):
        return None
    # Compare a compound read only to the same set of literal source files.
    # Do not attribute any output to a line or an individual file.
    chunks = [[]]
    for word in words:
        if word == ";":
            chunks.append([])
        else:
            chunks[-1].append(word)
    if not chunks[-1]:
        chunks.pop()
    if not 1 <= len(chunks) <= 8:
        return None
    paths = set()
    filtered = len(chunks) > 1
    for part in chunks:
        resolved = _view_chunk(part, prefix)
        if not resolved:
            return None
        paths.add(resolved[0])
        filtered = filtered or resolved[1]
    return "\\0".join(sorted(paths)), filtered


def _view_chunk(words, prefix):
    if not words or words[0] not in ("sed", "awk", "cat", "nl", "head", "tail", "grep", "rg"):
        return None
    # Compare visible output across spellings without claiming positional
    # coverage. A grep number after sed starts at one, not the file offset.
    groups = [[]]
    for word in words:
        if word == "|":
            groups.append([])
        else:
            groups[-1].append(word)
    if len(groups) > 8 or any(not g or g[0] not in (
            "sed", "awk", "cat", "nl", "head", "tail", "grep", "rg", "cut", "sort", "uniq") for g in groups):
        return None
    first = groups[0]
    if len(first) < 2 or not re.fullmatch(r"[\w./][\w./-]{0,511}", first[-1]):
        return None
    if first[0] == "awk":
        if len(first) != 3 or not re.search(r"\bNR\b", first[1]):
            return None
        if re.search(r"system|getline|print\s*[^}]*>|BEGIN|END", first[1]):
            return None
    elif not literal_source(shlex.join(first), prefix):
        return None
    loc = literal_source("cat " + first[-1], prefix)
    return (loc[0], len(groups) > 1 or first[0] == "awk") if loc else None


def filtered_overlap(project, mem, head, args, result):
    """A second, negative-only signal for filtered reads with no reliable offsets.

    Preserve case, indentation and digits. Compare only on the same revision,
    same file and same directory. Bound the evidence by count and bytes. Never
    substitute a successful command, test, read receipt or workflow permission.
    """
    last = project.get("last_run") or {}
    cmd, cwd = args.get("command"), args.get("directory") or ""
    if (not head or head != project.get("head") or head != last.get("head")
            or not isinstance(cwd, str) or (last.get("directory") or "") != cwd
            or not isinstance(cmd, str) or last.get("command") != cmd.strip()
            or last.get("complete") is not True or last.get("ok") is not True
            or type(last.get("exit")) is not int or last["exit"] != 0 or args.get("background")
            or any(last.get(k) for k in ("timed_out", "background", "changed_during_run", "unverified",
                                         "error", "suite_issue", "empty_suite"))
            or not isinstance(result, str) or not result.startswith("exit 0\n")
            or len(result) > 14000 or any(m in result for m in (
                "bytes omitted", "[diagnostic excerpt]", "[truncated output", "characters cut", "�", "\0"))):
        return False
    parsed = _filtered_view(cmd, cwd)
    if not parsed:
        return False
    path, filtered = parsed
    rows = result[7:].splitlines()
    if not 2 <= len(rows) <= 400:
        return False
    # Remove relative grep / nl prefixes only when the entire view is
    # numbered. Numeric-only values are data, never collapsed to placeholders.
    numbered = (("|" in cmd and re.search(r"\b(?:grep|rg|nl)\b", cmd))
                and all(re.match(r"^ *[0-9]{1,9}[:\t-]", r) or r in ("--", "") for r in rows))
    if numbered:
        rows = [re.sub(r"^ *[0-9]{1,9}[:\t-]", "", row) for row in rows]
    texts = {row for row in rows if row.strip() and row != "--"}
    if len(texts) < 2 or not any(len(r.strip()) >= 12 for r in texts):
        return False
    base = hashlib.sha256((path + "\0").encode("utf-8", "replace"))
    keys = set()
    for row in texts:
        digest = base.copy()
        digest.update(row.encode("utf-8", "replace"))
        keys.add(digest.hexdigest()[:24])
    if mem.get("filter_head") != head:
        mem.update(filter_head=head, filter_seen={}, filter_recent=[])
    seen = mem["filter_seen"]
    overlap = not keys.difference(seen)
    seen.update(dict.fromkeys(sorted(keys), True))
    if len(seen) > 8192:
        mem["filter_seen"] = dict(list(seen.items())[-6144:])
    if not filtered:
        return False
    recent = mem["filter_recent"] = (mem["filter_recent"] + [int(overlap)])[-12:]
    if overlap and sum(recent) >= 3:
        mem["filter_repeated"] = mem.get("filter_repeated", 0) + 1
        if mem["filter_repeated"] in (1, 4, 12, 24) or mem["filter_repeated"] % 48 == 0:
            mem["inspection_due"] = True
            mem["filter_due"] = (sum(recent), len(recent))
        return True
    return False


def exploration_turn(mem, gen, head):
    """An uninterrupted run of observed source views. A batch counts once.

    This counter is advisory. It never advances the task, consumes retries,
    certifies a check or requests an action from the worker.
    """
    if not head:
        return
    prev, last, count = mem.get("source_span") or (None, -1, 0)
    if head == prev and gen == last:
        return
    count = count + 1 if head == prev and gen == last + 1 else 1
    mem["source_span"] = (head, gen, count)


def exploration_note(project, mem, gen):
    """Bring the current acceptance gap back into focus without quoting workspace data."""
    head, last, count = mem.get("source_span") or (None, -1, 0)
    if (not head or head != project.get("head") or last != gen
            or count not in (44, 80, 160, 320, 640, 1280)):
        return ""
    checks = list((project.get("check_evidence") or {}).values())
    unresolved = len(pending(project, head))
    confirmed = sum(r.get("confirmed_summary") is True and r["status"] == "ok" and r["head"] == head
                 for r in checks)
    summary = (f"Review point after {count} consecutive source inspection turns. "
               f"Recorded workspace revisions: {len(project.get('made') or [])}. "
               f"Passing test summaries on this revision: {confirmed}. Stale or unresolved checks: {unresolved}. ")
    if count >= 80:
        summary += ("Revisit the original request. Identify the smallest observable difference between "
                    "the required and current behavior. Avoid repeating a broad search. ")
    if guidance := next_check(project, head):
        return summary + guidance
    if not project.get("made"):
        return summary + ("Turn one requirement into a focused reproducer. Confirm its result before and "
                          "after the smallest relevant change. Do not edit just to record activity.")
    if not current_test(project, head):
        return summary + ("Review the saved diff. Test one requested behavior on these files now. "
                          "If the suite is unavailable, isolate the dependency or run a minimal example.")
    return summary + ("Match the diff to each requirement and verify missing cases. Review Git status. "
                      "Follow the user's delivery instructions only for the intended files.")


def inspection_review(project, mem, notice, generation):
    """Replace one repeated inspection hint with evidence from this revision.

    Only on the existing Git milestone path. No new tool, budget, replay or
    permission. Never include a path, command, output or model text.
    """
    head = project.get("head")
    made = project.get("made")
    reads = mem.get("inspections", 0)
    wrote = mem.get("wrote_at")
    # Short but legitimate excerpts can exhaust the idle allowance before
    # the usual 12-view milestone. Use the existing warning for those.
    pressure = mem.get("runs_idle") in (5, 6, 7) and type(reads) is int and reads >= 5
    if (notice != NO_LOCAL_COMMIT or not head or not made or made[-1] != head
            or head != mem.get("inspection_head") or head == mem.get("reviewed_inspection_head")
            or type(reads) is not int or (not pressure and reads < 12)
            or type(wrote) is not int or wrote < 1 or type(generation) is not int or generation - wrote < (5 if pressure else 8)
            or (not pressure and reads < 24 and not mem.get("overlap_streak"))
            or any(project.get(k) for k in ("check_overflow", "script_diagnostic", "save_error", "save_uncertain"))
            or any(mem.get(k) for k in ("steer_pending", "steer_seen", "partial", "resuming_empty",
                                        "delivered_at_limit", "asset_recovery", "read_retry_only", "finish_review"))):
        return ""
    last = project.get("last_run") or {}
    if any(last.get(k) for k in ("unverified", "background", "timed_out", "capture_incomplete", "changed_during_run")):
        return ""
    rows = list((project.get("check_evidence") or {}).values())
    current = [r for r in rows if r.get("head") == head]
    failed = sum(r.get("status") == "failed" for r in current)
    uncertain = sum(r.get("status") not in {"ok", "failed"} for r in current)
    stale = len(rows) - len(current)
    if failed:
        action = "Inspect the first failing check on this revision and repair its cause. Retest the same behavior."
    elif uncertain:
        action = "Resolve an inconclusive check next. For filtered tests, run the exact selection directly if permitted."
    elif stale:
        action = "Recheck the affected behavior on these files. Older results cannot verify this revision."
    elif not any(r.get("confirmed_summary") is True for r in current):
        action = "Test one requested behavior with an assertion that distinguishes it from the original code."
    else:
        action = "Compare the diff with each requirement and check a boundary case. A passing test alone is insufficient."
    mem["reviewed_inspection_head"] = head
    mem["inspection_reviews"] = mem.get("inspection_reviews", 0) + 1
    return (f"Review the current diff before more broad reading. {reads} source inspections since this revision. "
            f"Checks: {failed} failing, {uncertain} inconclusive, {stale} from earlier revisions. " + action +
            " Review git status --short and both diffs. Preserve unrelated work. If the requested changes are ready, "
            "follow the original local commit instructions with explicit paths and verify HEAD and status. "
            "If blocked, identify the specific gap. Never commit just to stop the loop.")


def inspection_step(project, mem):
    """Only counters inform this guidance. Never repeat or prescribe a specific command."""
    scope = mem.pop("inspection_due", False)
    if not scope:
        return ""
    if (mem.get("overlap_streak", 0) >= 2 and mem.get("inspection_head") == project.get("head")
            and not project.get("made")):
        return ("No new source lines in the last overlapping inspections. Rephrasing the same searches "
                "will not help. Use a focused test or a small working edit now. If a necessary fact "
                "is still unavailable, read only its precise location.")
    if not project.get("made"):
        return ("Source inspection has covered several excerpts without a change. "
                "Use the relevant lines now for a small working edit or a reproducing test. "
                "If a blocking fact is missing, inspect that fact directly. Keep the requested scope.")
    head = project.get("head")
    if guidance := next_check(project, head):
        return guidance
    if not current_test(project, head):
        return ("The current changes need a check. Run a relevant test before further broad inspection. "
                "If the test is unavailable, identify the dependency and check what you can.")
    return ("Check the diff against the original request now. Follow the user's local Git instructions "
            "for verified changes only. Inspect the final status. Never include unrelated changes.")


TODO_MAX = 12


def save_plan(st, args):
    """Update a turn-local plan. No file revision, check or permission is changed."""
    from birds.canvas.work import unforge
    from birds.harness import guard

    # Reject the replacement as a whole before overwriting a useful plan.
    if any(not isinstance(row, dict) or not str(row.get("text") or "").strip()
           for row in (args.get("todos") or [])):
        raise guard.ToolError("Each step needs a nonblank description. The previous plan was kept.")
    items = []
    for i, t in enumerate((args.get("todos") or [])[:TODO_MAX]):
        if isinstance(t, dict) and str(t.get("text") or "").strip():
            status = "done" if t.get("status") == "completed" else t.get("status")
            if status not in ("pending", "in_progress", "done"):
                status = "pending"
            label = unforge(guard.defang(guard.redact(" ".join(str(t["text"]).split()))))[:120]
            items.append({"id": str(t.get("id") or i + 1)[:8], "text": label,
                          "status": status})  # fmt: skip
    # Models sometimes send only pending rows. Start the first open item
    # without treating a file write as proof that its requirements are met.
    if items and all(t["status"] == "pending" for t in items):
        items[0]["status"] = "in_progress"
    st["todos"] = items
    left = [i for i in items if i["status"] != "done"]
    busy = sum(i["status"] == "in_progress" for i in items)
    # the unfinished items said back (qwen-code todoWrite echoes the list): the plan stays in the latest
    # results even after the older ones were cleared
    rest = ("\nLeft: " + "; ".join(f"[{i['status']}] {i['text']}" for i in left[:TODO_MAX])) if left else ""
    return f"To-do list saved: {len(items)} items, {len(left)} left." + (
        f" {busy} items are in_progress: keep one at a time." if busy > 1 else "") + rest


class ReadBatch:
    """One local generation of up to three native reads, each at most MAX_NATIVE_ROWS rows.

    Only row fingerprints and first-seen flags survive until the queue drains.
    Measuring a result does not admit it. Every expected read must separately
    pass the same guards as a single read before the union is usable.
    """

    def __init__(self, size):
        self.size = size
        self.accepted = 0
        self.rows = {}


def _numbered_view(args, body):
    """Match the worker's line coordinates, excluding only a validated footer."""
    path, start = args.get("path"), args.get("start", 1)
    title, _, data = body.partition("\n")
    if (not isinstance(path, str) or not path or len(path) > 1024 or "\0" in path
            or not re.fullmatch(r"Total lines: [1-9][0-9]{0,6}", title)
            or type(start) is not int or start < 1 or "[line clipped" in data or "[separator escaped]" in data):
        return None
    total = int(title[13:])
    limit = args.get("to_line", total)
    if type(limit) is not int or limit < start:
        return None
    lines = data.split("\n")
    footer = lines.pop() if lines[-1].startswith(("Next page:", "Range complete.")) else ""
    end = start + len(lines) - 1
    if not 1 <= len(lines) <= MAX_NATIVE_ROWS or end > min(total, limit):
        return None
    expected = ""
    if end < min(total, limit):
        expected = f"Next page: project_read start={end+1}" + (f" to_line={limit}" if limit < total else "")
    elif end < total:
        expected = f"Range complete. To read on: project_read start={end+1}"
    if footer != expected or any(not row.startswith(f"{n}: ") for n, row in enumerate(lines, start)):
        return None
    path = _source_path(path)
    return (path, lines) if path not in ("", "/") else None


class ReadProgress:
    """A bounded decision aid. No tool authorizations, retries or proof of task completion.

    A batch of independent reads is a single observation. Fingerprints are local to
    this segment, never serialized. A different tool or revision ends the comparison.
    """

    def __init__(self):
        self.windows = []
        self.revision = None
        self.blocked = None
        self.first_search = None
        self.latest_search = None
        self.last_novel = None
        self.starting_head = None
        self.sliding = []
        self.sliding_notice = None

    def observe(self, generation, project, name, args, body, *, eligible, coverage=None, batch=None):
        head = project.get("head")
        if self.starting_head is None:
            self.starting_head = head
        # Count only complete, unambiguous project views. Never interpret shell
        # syntax as permission to run it. Do not retain arbitrary command output.
        self.latest_search = None
        source = lines = None
        if eligible and head and 0 < len(body) <= 14000:
            if name == "project_read" and (numbered := _numbered_view(args, body)):
                source, lines = numbered
            elif name == "project_run":
                command = args.get("command", "")
                cwd = args.get("directory") or ""
                last = project.get("last_run") or {}
                if (isinstance(command, str) and last.get("head") == head
                        and last.get("ok") is True and last.get("complete") is True
                        and last.get("command") == command and type(last.get("exit")) is int and last["exit"] == 0
                        and isinstance(cwd, str) and (last.get("directory") or "") == cwd and not args.get("background")
                        and not any(last.get(k) for k in (
                            "timed_out", "unverified", "background", "changed_during_run", "truncated",
                            "capture_incomplete", "clipped", "omitted", "error"))
                        and body.startswith("exit 0\n")
                        and re.fullmatch(r"(?:rg|grep|git grep|cat|sed|head|tail) [\w./ ,:'^*=\-]{1,512}", command)):
                    body = body[7:]
                    location = literal_source(command, cwd)
                    if location and location[1] > 0:
                        source, start = location
                        lines = [f"{i}: {line}" for i, line in enumerate(body.removesuffix("\n").split("\n"), start)]
                    else:
                        # Searches without physical coordinates may only
                        # match the very same query in the same directory.
                        source = "query\0" + cwd + "\0" + command
                        lines = body.splitlines()
                    # Prompt a decision once per segment. The visible tool result is
                    # still untrusted and may cover only part of the search.
                    if (self.first_search is None and command.startswith(("rg ", "grep ", "git grep "))
                            and last.get("command") == command and type(last.get("exit")) is int
                            and last["exit"] == 0 and not last.get("error")
                            and body.strip() and self.blocked != generation):
                        self.first_search = generation
                        self.latest_search = (generation, head)
        if not isinstance(source, str) or not source or len(source) > 1024:
            self.windows.clear()
            self.blocked = generation
            return
        if self.blocked == generation:
            return
        if (head != self.revision or (self.windows and generation not in (
                self.windows[-1][0], self.windows[-1][0] + 1))):
            self.windows.clear()
        self.revision = head
        tag = hashlib.blake2s(source.encode("utf-8", "replace"), digest_size=12).digest()
        if not self.windows or self.windows[-1][0] != generation:
            self.windows.append((generation, set()))
            del self.windows[:-6]
        keys = self.windows[-1][1]
        for line in lines:
            if len(keys) >= 384:
                # A partially fingerprinted group must never justify a stall.
                self.windows.clear()
                self.blocked = generation
                return
            if len(line.strip()) >= 5:
                keys.add(hashlib.blake2s(tag + line.encode("utf-8", "replace"), digest_size=12).digest())
        previous = self.windows[:-1]
        if any(all(key not in seen for _, seen in previous) for key in keys):
            self.last_novel = generation

        # Only the supervised repository loop supplies counts, from its existing
        # source index. A mostly repeated range still earns all normal progress.
        if (self.sliding_notice is not None or not coverage or head != self.starting_head or project.get("made")
                or project.get("check_evidence") or project.get("check_overflow")
                or project.get("script_diagnostic") or not keys
                or (name == "project_read" and body.rsplit("\n", 1)[-1].startswith("Next page:"))):
            self.sliding.clear()
            return
        if batch is not None:
            if name != "project_read" or not 2 <= batch.size <= 3:
                self.sliding.clear()
                return
            batch.accepted += 1
            if batch.accepted != batch.size:
                return
            total, added = len(batch.rows), sum(batch.rows.values())
        else:
            total, added = coverage
        if not (10 <= total <= 384 and 0 < 5 * added <= total):
            self.sliding.clear()
            return
        if not previous or (self.sliding and generation != self.sliding[-1][0] + 1):
            self.sliding.clear()
        self.sliding.append((generation, total, added, batch is not None))
        if len(self.sliding) == 3:
            self.sliding_notice = (generation, head, sum(s[1] for s in self.sliding),
                                   sum(s[2] for s in self.sliding), any(s[3] for s in self.sliding))

    def advice(self, generation, project, lang, *, commit_requested=False):
        if (self.latest_search == (generation, project.get("head"))
                and self.blocked != generation and self.windows
                and self.windows[-1][0] == generation and self.windows[-1][1]
                and not (project.get("check_overflow") or pending(project, self.revision))):
            if commit_requested:
                return ("Un résultat de recherche localise du code. Pour le changement demandé, isole un "
                        "comportement à vérifier, puis relis la modification et contrôle le commit local. "
                        "Si une information manque, cible-la. Un extrait ne prouve pas une absence."
                        if lang == "fr" else
                        "A search hit locates code. For the requested change, isolate one behavior to check, "
                        "then review the change and verify the requested local commit. Target any missing "
                        "fact directly. A partial view cannot establish absence.")
            return ("Pour une question précise, si le résultat visible donne la réponse sans ambiguïté, "
                    "réponds maintenant dans le format demandé. N’élargis pas les recherches par précaution. "
                    "Si des éléments manquent, utilise seulement les outils autorisés. Pour une modification, "
                    "examine le code concerné et vérifie le changement. Un extrait ne prouve pas une absence."
                    if lang == "fr" else
                    "For a direct lookup, if a visible match answers the question unambiguously, "
                    "answer now in exactly the requested format. Do not broaden the search just to confirm it. "
                    "If evidence is missing, use only permitted tools. For a change, inspect the relevant code "
                    "and verify the change. A partial view cannot establish absence.")
        if (len(self.windows) < 3 or generation != self.windows[-1][0]
                or self.revision != project.get("head")):
            return ""
        if (self.sliding_notice and self.sliding_notice[:2] == (generation, self.revision)
                and not (project.get("made") or project.get("check_evidence")
                         or project.get("check_overflow") or project.get("script_diagnostic"))):
            total, added, grouped = self.sliding_notice[2:]
            return (f"Sur les trois dernières {'séries de lectures' if grouped else 'lectures'}, "
                    f"seules {added} lignes sur {total} étaient nouvelles. "
                    "Si les éléments suffisent, reproduis le problème sur un cas précis, corrige sa cause et "
                    "vérifie le résultat. Sinon, cible le fait manquant au lieu de décaler encore la même plage."
                    if lang == "fr" else
                    f"Only {added} of {total} source lines were new across the last three "
                    f"{'read rounds' if grouped else 'reads'}. "
                    "If ready, exercise one requested behavior the current code misses, make a focused change "
                    "and verify it. Otherwise target the missing fact instead of shifting the same range.")
        known = set()
        stale = 0
        for _, observed in self.windows:
            if not observed:
                return ""
            stale = stale + 1 if observed.issubset(known) else 0
            known.update(observed)
        # In a six-group ABABAB window the suffix stays at four indefinitely.
        # Anchor both thresholds to actual new information, not window eviction.
        if stale not in (2, 4) or self.last_novel != generation - stale:
            return ""
        if guidance := next_check(project, self.revision, lang):
            return ("Des lectures se répètent. " if lang == "fr" else "Repeated inspection. ") + guidance
        if current_test(project, self.revision):
            return ("Les lectures se répètent. Compare le résultat vérifié aux exigences restantes, puis livre si elles sont satisfaites."
                    if lang == "fr" else
                    "Repeated inspection after a passing check. Check the remaining requirements and finish if supported.")
        return ("Ces lectures n'apportent plus de lignes inédites. Pour une question, réponds avec les éléments établis. "
                "Pour une modification demandée, reproduis le défaut ou corrige-le et teste. Identifie toute information manquante."
                if lang == "fr" else
                "Repeated inspection with no new lines. For a question, answer from the evidence if sufficient. "
                "For a requested change, reproduce the issue or edit and test. Isolate any missing fact.")


def status_ready(project, head):
    """Eligible observation only. The caller must attest Git and requested tests independently."""
    receipt = project.get("last_run") or {}
    return bool(head and project.get("head") == head and head == receipt.get("head")
                and receipt.get("command") in ("git status", "git status --short", "git status --porcelain")
                and receipt.get("directory") in ("", ".", None)
                and receipt.get("ok") is True and type(receipt.get("exit")) is int and receipt["exit"] == 0
                and receipt.get("complete") is True
                and not any(receipt.get(k) for k in ("timed_out", "unverified", "background", "changed_during_run", "error"))
                and not project.get("check_overflow") and not pending(project, head))


def pre_edit_role(path):
    """Classify a fresh native read without retaining its path or contents."""
    if not isinstance(path, str) or not re.fullmatch(r"[\w./-]{1,512}", path):
        return ""
    parts = path.removeprefix("./").split("/")
    if any(not p or p.startswith(".") or p in {"vendor", "node_modules", "fixtures", "generated"} for p in parts):
        return ""
    stem, _, ext = parts[-1].rpartition(".")
    if not stem or ext not in {"py", "js", "ts", "tsx", "jsx", "rs", "go", "java", "kt", "rb", "cs", "cpp", "c"}:
        return ""
    if stem in {"conftest", "setup", "__init__"} or stem.endswith((".config", ".d", ".min")):
        return ""
    if (re.match(r"^(?:test|spec)_", stem) or re.search(r"(?:[_.](?:test|spec)|Test|Tests|Spec)$", stem)
            or set(parts[:-1]) & {"tests", "test", "__tests__", "spec"}):
        return "test"
    return "source"


PRE_EDIT_HINT = (
    "Before editing, identify the smallest case that distinguishes the requested behavior "
    "from the current one and a nearby case that should stay unchanged. If permitted and feasible, "
    "observe the expected failure first. Keep existing tests intact and stay within the requested scope."
)


def go_observation_notice(receipt, mem, lang):
    """Explain an uncertain Go observation once. No inference of status, scope or replay rights."""
    cmd = receipt.get("command")
    if (not isinstance(cmd, str) or not cmd.isascii() or len(cmd) > 1024
            or receipt.get("complete") is not True or receipt.get("ok") is not True
            or type(receipt.get("exit")) is not int or receipt["exit"] != 0
            or any(receipt.get(k) for k in ("timed_out", "background", "capture_incomplete", "error",
                                             "unverified", "checked_tail", "suite_issue", "empty_suite"))
            or re.search(r"[;\n\r<>$&]", cmd.replace("2>&1", "").replace(" && ", "", 1))):
        return ""
    cd = _CD_SUITE.match(cmd)
    if cd:
        if ".." in cd["path"].split("/") or cd["path"].startswith(("-", '"', "'")):
            return ""
        cmd = cmd[cd.end():]
    if "&&" in cmd or not re.match(r"go[ \t]+test(?:[ \t]|$)", cmd):
        return ""
    if receipt.get("changed_during_run"):
        if (mem.get("go_report_hint") or "|" in cmd
                or not re.search(r"[ \t]-coverprofile(?:=|[ \t]+)[\w./-]+(?:[ \t]|$)", cmd)):
            return ""
        mem["go_report_hint"] = 1
        return ("La révision a changé pendant le test. Le rapport de couverture peut y contribuer. "
                "Vérifie les modifications. Si son emplacement est libre, un dossier temporaire autorisé "
                "hors du projet évite ce conflit." if lang == "fr" else
                "The revision changed during the test. The coverage report may contribute. "
                "Inspect changes. If its location is optional, use a permitted scratch directory outside the project.")
    if mem.get("go_filter_hint") or mem.get("piped_check_prompt"):
        return ""
    # No shell rewriting. Only identify simple literal displays missed by first_check_hint.
    simple = re.sub(r"'[A-Za-z0-9_./:=,+@%|^() -]+'", "arg", cmd)
    if not re.fullmatch(r"go[ \t]+test[A-Za-z0-9_./:=,+@% \t-]*(?:2>&1)?[ \t]*"
                        r"(?:\|[ \t]*(?:grep|rg|awk|sed|head|tail)\b[A-Za-z0-9_./:=,+@% \t-]*){1,4}", simple):
        return ""
    if not re.search(r"\|\s*(?:grep|rg|awk|sed)\b",simple) and not re.search(r"\s-run(?:[ =])",simple):
        return ""
    mem["go_filter_hint"] = 1
    return ("Le filtre peut masquer un échec. Le code de sortie zéro ne valide pas les tests. "
            "Pour vérifier, si autorisé, garde la même sélection et le même dossier sans filtre." if lang == "fr" else
            "A filter can hide a failure. The zero exit does not verify the tests. "
            "If permitted, check the same selection in the same directory without filtering.")
