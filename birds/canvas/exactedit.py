"""Atomic edits of a text file. Ambiguous matches are rejected."""

from __future__ import annotations

import dataclasses
import difflib
import re
from bisect import bisect_right
from dataclasses import dataclass

MAX_EDITS = 20
MAX_MATCHES = 2000
WINDOW = 3
_ASCII = str.maketrans(
    {
        "’": "'",
        "‘": "'",
        "‚": "'",
        "“": '"',
        "”": '"',
        "„": '"',
        "«": '"',
        "»": '"',
        "–": "-",
        "—": "-",
        "−": "-",
        "\xa0": " ",
        "\u202f": " ",
        "\u2009": " ",
        "…": "...",
    }
)


class EditError(ValueError):
    def __init__(self, message: str, near: list[tuple[int, int]] | None = None, *, missing: int | None = None):
        super().__init__(message)
        self.near = near or []
        self.missing = missing


@dataclass
class Span:
    start: int
    end: int
    how: str
    exact_at: int = -1
    note: str = ""


def _lead(line: str) -> str:
    return line[: len(line) - len(line.lstrip())]


def reindent(found: list[str], old: list[str], new: list[str]) -> list[str]:
    pair = next(((f, o) for f, o in zip(found, old, strict=False) if f.strip() and o.strip()), None)
    if pair is None:
        return new
    have, gave = (_lead(pair[0]), _lead(pair[1]))
    if have == gave:
        return new
    first = next((ln for ln in new if ln.strip()), None)
    if first is None:
        return new
    wrote = _lead(first)
    if have and wrote != gave and wrote.startswith(have):
        return new
    if have.endswith(gave):
        add = have[: len(have) - len(gave)]
        return [add + ln if ln.strip() else ln for ln in new]
    if gave.endswith(have):
        drop = gave[: len(gave) - len(have)]
        return [ln[len(drop) :] if ln.startswith(drop) else ln for ln in new]
    if gave and all(ln.startswith(gave) for ln in new if ln.strip()):
        return [have + ln[len(gave) :] if ln.strip() else ln for ln in new]
    return new


def _norms(line: str) -> tuple[str, str, str]:
    return (line.rstrip(), line.strip(), " ".join(line.translate(_ASCII).split()))


def _line_matches(lines: list[str], want: list[str]) -> tuple[list[int], str]:
    n = len(want)
    if not n or n > len(lines):
        return ([], "")
    for k, how in ((0, "rstrip"), (1, "strip"), (2, "ascii")):
        w = [_norms(x)[k] for x in want]
        norm = [_norms(x)[k] for x in lines]
        got = [i for i in range(len(lines) - n + 1) if norm[i] == w[0] and norm[i : i + n] == w]
        if got:
            return (got, how)
    return ([], "")


def _whole_lines(lines: list[str], want: list[str]) -> list[int]:
    n, w = (len(want), [x.strip() for x in want])
    if not n or n > len(lines):
        return []
    norm = [x.strip() for x in lines]
    return [i for i in range(len(lines) - n + 1) if norm[i] == w[0] and norm[i : i + n] == w]


_WORD = re.compile("\\w+")
NEAR_CANDIDATES = 8
NEAR_CHARS = 400


def _nearest(lines: list[str], old: str, k: int = WINDOW) -> list[tuple[int, int]]:
    want = old.removesuffix("\n").split("\n")
    n = max(1, len(want))
    if not lines:
        return []
    exact = {x.strip() for x in want if x.strip()}
    words = set(_WORD.findall(old))
    per = []
    for ln in lines:
        st = ln.strip()
        if st and st in exact:
            per.append(1.0)
        else:
            toks = _WORD.findall(ln)
            per.append(0.9 * sum(t in words for t in toks) / len(toks) if toks else 0.0)
    windows = max(1, len(lines) - n + 1)
    acc = sum(per[:n])
    cheap = [(acc, 0)]
    for i in range(1, windows):
        acc += per[i + n - 1] - per[i - 1]
        cheap.append((acc, i))
    cheap.sort(key=lambda x: (-x[0], x[1]))
    pick: list[int] = []
    for score, i in cheap:
        if score <= 0 or len(pick) >= NEAR_CANDIDATES:
            break
        if all(abs(i - j) >= n for j in pick):
            pick.append(i)
    scored = []
    for i in pick:
        got = lines[i : i + n]
        ratio = (
            sum(
                (
                    difflib.SequenceMatcher(
                        None, a.strip()[:NEAR_CHARS], b.strip()[:NEAR_CHARS], autojunk=False
                    ).ratio()
                    for a, b in zip(got, want, strict=False)
                )
            )
            / n
        )
        scored.append((ratio, i))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [(i, min(len(lines), i + n)) for ratio, i in scored if ratio >= 0.35][:k]


def numbered(lines: list[str], a: int, b: int) -> str:
    return "\n".join(f"{i + 1:>5}  {lines[i]}" for i in range(a, b))


MANY_SHOWN = 6


def _many(
    lines: list[str], spans: list[tuple[int, int]], idx: int, count: int, what: str, line: int | None
) -> EditError:
    where = ", ".join((str(a + 1) for a, _ in spans[:8])) + (", …" if count > 8 else "")
    shown = "\n...\n".join(
        (numbered(lines, max(0, a - 1), min(len(lines), b + 1)) for a, b in spans[:MANY_SHOWN])
    )
    first = spans[0][0] + 1
    if line and sum((a <= line - 1 < b for a, b in spans)) > 1:
        return EditError(
            f"edit {idx}: `old` matches {count} {what} (lines {where}): Multiple matches cover line {line}. Quote a longer unique `old`. No change was saved."
        )
    miss = f" No match covers line {line}." if line else ""
    return EditError(
        f'edit {idx}: `old` matches {count} {what} (lines {where}):{miss}\n{shown}\nTo change one of them, send this same edit with "line": the number of the line where that match starts (for the first one: "line": {first}); to change all {count}, set "replace_all": true. The file has not changed: do not read it again.'
    )


def _pick(spans: list[Span], line: int | None) -> Span | None:
    if not line:
        return None
    got = [s for s in spans if s.start <= line - 1 < s.end]
    return (
        dataclasses.replace(got[0], note=f'the match at line {got[0].start + 1} was changed ("line": {line})')
        if len(got) == 1
        else None
    )


def _find(
    text: str, lines: list[str], old: str, idx: int, replace_all: bool, line: int | None = None,
    *, literal_only: bool = False,
) -> list[Span]:
    height = old.count("\n") + (0 if old.endswith("\n") else 1)
    want = old.removesuffix("\n").split("\n")
    # str.count skips overlapping starts. In three identical rows a two-row
    # selection can start at either row 1 or row 2. Resolve the line hint
    # against both candidates before making any replacement.
    spans = []
    at = row = seen = 0
    while (pos := text.find(old, at)) >= 0:
        if len(spans) == MAX_MATCHES:
            raise EditError(
                f"edit {idx}: more than {MAX_MATCHES} matches at once is refused. "
                "Quote a longer original string, or rewrite the file with project_write."
            )
        row += text.count("\n", seen, pos)
        seen = pos
        spans.append(Span(row, row + height, "exact", pos))
        at = pos + 1
    if spans:
        count = len(spans)
        if count == 1 or replace_all:
            return spans
        one = _pick(spans, line)
        if one is not None:
            return [one]
        if line is not None or literal_only:
            raise _many(lines, [(s.start, s.end) for s in spans], idx, count, "times", line)
        whole, how = _line_matches(lines, want)
        # A line matching only after trimming must not win over two
        # overlapping literals elsewhere in the file.
        if (len(whole) == 1 and how in ("rstrip", "strip")
                and any(s.start == whole[0] for s in spans)
                and len(_whole_lines(lines, want)) == 1):
            return [
                Span(
                    whole[0],
                    whole[0] + len(want),
                    how,
                    note=f"`old` is also part of {count - 1} longer line{('s' if count > 2 else '')}; the one place where it is the whole line (line {whole[0] + 1}) was changed",
                )
            ]
        raise _many(lines, [(s.start, s.end) for s in spans], idx, count, "times", line)
    # Folding punctuation or whitespace can change a string literal. In
    # strict mode similar lines can guide a retry but cannot authorize a save.
    starts, how = ([], "") if literal_only else _line_matches(lines, want)
    if len(starts) > MAX_MATCHES:
        raise EditError(
            f"edit {idx}: `old` matches {len(starts)} places: more than {MAX_MATCHES} at once is refused. Quote a longer `old`."
        )
    found = [Span(s, s + len(want), how) for s in starts]
    if len(found) == 1 or (found and replace_all):
        return found
    if found:
        one = _pick(found, line)
        if one is not None:
            return [one]
        raise _many(
            lines, [(s.start, s.end) for s in found], idx, len(found), "places once spacing is set aside", line
        )
    near = _nearest(lines, old)
    if not near:
        raise EditError(
            f"edit {idx}: `old` is not in the file, and nothing in it is close. Read the file again (project_read) and quote its lines exactly.",
            missing=idx,
        )
    shown = "\n...\n".join((f"lines {a + 1}-{b}:\n{numbered(lines, a, b)}" for a, b in near))
    raise EditError(
        f"edit {idx}: `old` is not in the file. The nearest lines are:\n{shown}\nQuote the lines exactly as they are (without the line numbers), then call project_edit again. The file has not changed: do not read it again.",
        near,
        missing=idx,
    )


def _done(text: str, lines: list[str], new: str, idx: int, err: EditError) -> EditError:
    at = text.index(new)
    a = text.count("\n", 0, at)
    b = min(len(lines), a + new.removesuffix("\n").count("\n") + 1)
    more = text.count(new) - 1
    here = numbered(lines, a, min(b, a + 8)) + ("\n..." if b > a + 8 else "")
    others = [(x, y) for x, y in err.near if y <= a or x >= b]
    close = "\n...\n".join((f"lines {x + 1}-{y}:\n{numbered(lines, x, y)}" for x, y in others))
    return EditError(
        f"edit {idx}: `old` is not in the file, but `new` already is (line{('s' if b - a > 1 else '')} {a + 1}{(f'-{b}' if b - a > 1 else '')}{(f', and {more} more place' + ('s' if more > 1 else '') if more else '')}):\n{here}\nIf that is the place you meant to change, the change is already made: do not send it again, go on. "
        + (
            f"If you meant another place, these are the other lines closest to `old`:\n{close}\nQuote the lines of that place exactly as they are (without the line numbers)."
            if close
            else "If you meant another place, `old` is not written like that anywhere: quote that place's lines exactly as they are."
        )
        + " The file has not changed: do not read it again.",
        err.near,
    )


@dataclass
class Result:
    text: str
    changed: list[tuple[int, int]]
    notes: list[str]
    placements: list[tuple[int, int, int, int]] = dataclasses.field(
        default_factory=list, repr=False, compare=False
    )


def _line_starts(text: str) -> list[int]:
    out, at = ([0], text.find("\n"))
    while at >= 0:
        out.append(at + 1)
        at = text.find("\n", at + 1)
    return out


def _physical_plan(original, starts, plan):
    """Translate an LF-view edit plan to slices of the unmodified file."""
    physical = _line_starts(original)

    def position(offset):
        row = bisect_right(starts, offset) - 1
        return physical[row] + offset - starts[row]

    for a, b, repl, n, line, span in plan:
        if "\n" in repl:
            # Preserve the replaced boundaries. For extra rows use the
            # insertion site's ending, or the last one before EOF.
            first = bisect_right(starts, a) - 1
            final = min(bisect_right(starts, b) - 1, len(physical) - 2)
            chunks = repl.split("\n")
            for i in range(len(chunks) - 1):
                end = physical[min(first + i, final) + 1]
                if original[end - 2:end] == "\r\n":
                    chunks[i] += "\r"
            repl = "\n".join(chunks)
        yield position(a), position(b), repl, n, line, span


def apply(text: str, edits: list[dict], *, preserve_endings: bool = False, literal_only: bool = False) -> Result:
    if not isinstance(edits, list) or not edits:
        raise EditError("give at least one edit: {old, new}.")
    if len(edits) > MAX_EDITS:
        raise EditError(f"at most {MAX_EDITS} edits in one call: split the change.")
    # Match on the same view as project_read. A raw LF-only search in a
    # mixed file can appear unique even when two displayed blocks coincide.
    normalize = preserve_endings and "\n" in text
    original = text if normalize and "\r\n" in text else None
    if original is not None:
        text = text.replace("\r\n", "\n")
    lines = text.split("\n")
    starts = _line_starts(text)
    crlf = text.count("\r\n") * 2 > text.count("\n") > 0
    plan: list[tuple[int, int, str, int, int, Span]] = []
    notes: list[str] = []
    total = 0
    for n, e in enumerate(edits, 1):
        old, new = (str(e.get("old") or ""), str(e.get("new") if e.get("new") is not None else ""))
        if normalize:
            old, new = old.replace("\r\n", "\n"), new.replace("\r\n", "\n")
        if not old.strip():
            raise EditError(f"edit {n}: `old` is empty. To create or replace a whole file use project_write.")
        if old == new:
            raise EditError(f"edit {n}: `old` and `new` are the same: nothing would change.")
        at_line = e.get("line")
        at_line = (
            at_line if isinstance(at_line, int) and (not isinstance(at_line, bool)) and (at_line > 0) else None
        )
        try:
            found = _find(text, lines, old, n, bool(e.get("replace_all")), at_line, literal_only=literal_only)
        except EditError as err:
            if new.strip() and new in text and (err.missing is not None):
                raise _done(text, lines, new, n, err) from None
            raise
        total += len(found)
        if total > MAX_MATCHES:
            raise EditError(f"more than {MAX_MATCHES} replacements in one call: split the change.")
        for span in found:
            if span.note:
                notes.append(f"edit {n}: {span.note}")
            if span.how == "exact":
                lead = text[starts[span.start] : span.exact_at]
                if lead and (not lead.strip()) and (old == old.lstrip()) and new.startswith(lead):
                    new_at = new[len(lead) :]
                    notes.append(f"edit {n}: `new` repeated the line's indentation; it was written once")
                else:
                    new_at = new
                plan.append((span.exact_at, span.exact_at + len(old), new_at, n, span.start, span))
                continue
            want = old.removesuffix("\n").split("\n")
            got = lines[span.start : span.end]
            new_lines = new.removesuffix("\n").split("\n") if new.strip() else []
            if span.how in ("strip", "ascii"):
                new_lines = reindent(got, want, new_lines)
            if crlf and got and all(x.endswith("\r") for x in got[:-1] or got):
                new_lines = [x if x.endswith("\r") else x + "\r" for x in new_lines]
            a = starts[span.start]
            b = starts[span.end] - 1 if span.end < len(starts) else len(text)
            repl = "\n".join(new_lines)
            if not new_lines:
                if span.end < len(starts):
                    b += 1
                elif a > 0:
                    a -= 1
            plan.append((a, b, repl, n, span.start, span))
            if span.note and span.how == "rstrip":
                continue
            notes.append(
                f"edit {n}: matched with {('trailing spaces' if span.how == 'rstrip' else 'spacing')} set aside"
                + (" and typographic quotes read as ASCII" if span.how == "ascii" else "")
                + ("; the new lines got the file's indentation" if span.how != "rstrip" else "")
            )
    plan.sort(key=lambda x: (x[0], x[1]))
    reach, reach_n = (-1, 0)
    for a, b, _, n, line, _span in plan:
        if a < reach:
            raise EditError(
                f"edits {reach_n} and {n} touch the same text (line {line + 1}): merge them into one edit."
                if reach_n != n
                else f"edit {n}: its matches overlap; quote a longer `old`."
            )
        if b > reach:
            reach, reach_n = (b, n)
    if original is not None:
        plan = list(_physical_plan(original, starts, plan))
        text = original
    parts, changed, at = ([], [], 0)
    for a, b, repl, _n, _line, _span in plan:
        parts += [text[at:a], repl]
        at = b
    out = "".join(parts) + text[at:]
    placements = []
    shift, prev, line_at, delta = (0, 0, 0, 0)
    for a, b, repl, _n, _line, _span in plan:
        line_at += text.count("\n", prev, a)
        prev = a
        start = a + delta
        placements.append((_line + 1, line_at + shift + 1, start, start + len(repl)))
        delta += len(repl) - (b - a)
        piece = repl.removesuffix("\n")
        if piece:
            first = line_at + shift
            changed.append((first, first + piece.count("\n") + 1))
        shift += repl.count("\n") - text.count("\n", a, b)
    return Result(out, changed, notes, placements)


def feedback(result: Result, redact, *, show_indent: bool = False) -> str:
    count = len(result.placements)
    title = f"Saved {count} replacement{('s' if count != 1 else '')}. Fragments by new line number"
    if result.notes:
        title += " (matching or spacing adjusted)"
    output = title + ":"
    for old_line, line, start, end in result.placements:
        if start == end:
            output += f"\n- original line {old_line}: deletion"
        else:
            piece = result.text[start : min(start + 2048, end)]
            if redact(piece) != piece:
                output += f"\n+ {line}: [redacted]"
            else:
                for offset, row in enumerate(piece.removesuffix("\n").split("\n")):
                    row = row.removesuffix("\r")
                    safe = "".join(c if c.isprintable() else ascii(c)[1:-1] for c in row[:180])
                    indent = 0
                    if show_indent and offset == 0:
                        bound = max(0, start - 65)
                        bol = result.text.rfind("\n", bound, start) + 1
                        if 0 < start - bol <= 64 and result.text[bol:start].strip(" ") == "":
                            indent = start - bol
                    marker = "  " + " " * indent if indent else ": "
                    output += f"\n+ {line + offset}" + marker + safe
                    if len(row) > 180:
                        output += " [line clipped]"
                    if len(output) > 740:
                        break
                if end - start > len(piece) and len(output) <= 740:
                    output += "\n[fragment clipped]"
        if len(output) > 740:
            return output[:740] + "\n[preview clipped, use project_read for more]"
    return output
