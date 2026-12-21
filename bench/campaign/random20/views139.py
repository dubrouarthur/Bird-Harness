"""Six-turn synthetic read traces. No file I/O, model, repository or shell execution.

Use the same file with PYTHONPATH set to the revision under test. Expected
advice follows the existing second and fourth repeated-observation thresholds.
A source line is identified by file, physical line number and exact content.
"""

import csv
import sys

from birds.canvas import work_evidence as rules

REPEAT = (3, 5)
NEW = ()
TEXT = "    return sentinel_value"


def read(path, first=1, last=6, *, total=6, op="native", value=TEXT):
    """The same physical rows rendered as native, cat, or sed output."""
    lines = [value] * (last - first + 1)
    if op == "native":
        args = {"path": path, "start": first, "to_line": last}
        body = [f"Total lines: {total}"]
        body += [f"{i}: {text}" for i, text in enumerate(lines, first)]
        if last < total:
            body.append(f"Range complete. To read on: project_read start={last + 1}")
        return "project_read", args, "\n".join(body)
    if op == "cat":
        assert first == 1 and last == total
        cmd = f"cat {path}"
    else:
        assert op == "sed"
        cmd = f"sed -n '{first},{last}p' {path}"
    return "project_run", {"command": cmd}, "exit 0\n" + "\n".join(lines) + "\n"


def cases():
    for op in ("native", "cat", "sed"):
        yield f"{op}_same", REPEAT, [read("src.py", op=op) for _ in range(6)]
        yield f"{op}_distinct_files", NEW, [read(f"src{i}.py", op=op) for i in range(6)]
        yield (
            f"{op}_different_content",
            NEW,
            [read("src.py", op=op, value=TEXT + str(i)) for i in range(6)],
        )
    for op in ("native", "sed"):
        yield (
            f"{op}_same_text_new_position",
            NEW,
            [read("src.py", i * 6 + 1, i * 6 + 6, total=36, op=op) for i in range(6)],
        )
        yield (
            f"{op}_shrinking_end",
            REPEAT,
            [
                read("src.py", 1, end, total=120, op=op)
                for end in (100, 90, 80, 70, 60, 50)
            ],
        )
        yield (
            f"{op}_shrinking_start",
            REPEAT,
            [
                read("src.py", start, 110, total=120, op=op)
                for start in (1, 7, 13, 19, 25, 31)
            ],
        )
    yield "native_path_alias", REPEAT, [read("./" * i + "src.py") for i in range(6)]
    yield (
        "native_alias_distinct_files",
        NEW,
        [read("./" * i + f"src{i}.py") for i in range(6)],
    )
    yield (
        "alternating_cat_native",
        REPEAT,
        [read("src.py", op="native" if i % 2 else "cat") for i in range(6)],
    )
    yield (
        "alternating_sed_native",
        REPEAT,
        [
            read("src.py", 6, 12, total=20, op="sed" if i % 2 else "native")
            for i in range(6)
        ],
    )
    yield (
        "alternating_distinct_files",
        NEW,
        [read(f"src{i}.py", op="native" if i % 2 else "cat") for i in range(6)],
    )
    yield (
        "alternating_distinct_offsets",
        NEW,
        [
            read(
                "src.py",
                i * 6 + 1,
                i * 6 + 6,
                total=36,
                op="sed" if i % 2 else "native",
            )
            for i in range(6)
        ],
    )
    yield "two_files_revisited", (4, 6), [read(f"src{i % 2}.py") for i in range(6)]
    yield (
        "two_shell_files_revisited",
        (4, 6),
        [read(f"src{i % 2}.py", op="cat") for i in range(6)],
    )


def observe(sequence):
    assert len(sequence) == 6
    progress = rules.ReadProgress()
    project, memory = {"head": "fixed", "made": []}, {}
    emitted = []
    for generation, (tool, args, text) in enumerate(sequence, 1):
        if tool == "project_read":
            coverage = rules.native_window(memory, args, text)
        else:
            project["last_run"] = dict(
                args, head=project["head"], ok=True, complete=True, exit=0
            )
            coverage = rules.source_window(project, memory, project["head"], args, text)
        assert coverage is not None, (generation, tool)
        progress.observe(
            generation, project, tool, args, text, eligible=True, coverage=coverage
        )
        if progress.advice(generation, project, "en"):
            emitted.append(generation)
    return tuple(emitted)


def report():
    for name, expected, sequence in cases():
        actual = observe(sequence)
        yield (
            name,
            "|".join(map(str, expected)),
            "|".join(map(str, actual)),
            len(set(expected) & set(actual)),
            len(set(actual) - set(expected)),
            len(set(expected) - set(actual)),
            int(expected == actual),
        )


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        ["scenario", "expected", "observed", "matched", "extra", "missed", "exact"]
    )
    writer.writerows(report())
