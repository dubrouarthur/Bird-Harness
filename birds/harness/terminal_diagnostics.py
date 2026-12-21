"""Choose a few distinct failure lines from *already scrubbed* tool output.

The lines remain untrusted tool data. They are never used as proof of success.
"""
import io
import re

# Keep discovery within the displayed prefix of each line. Do not retain
# arbitrary payloads, surrounding source text, or complete stack traces.
_SIGNAL = re.compile(
    r"(?:--- FAIL:|FAIL(?:ED)?[ :\t]|E {2,}\S|(?:[\w.]{0,80}(?:Error|Exception)|panic|fatal):"
    r"|error(?:\[\w{1,12}\])?:|not ok \d|[^\s:]{1,140}\.(?:go|py|rs|js|ts):\d{1,8}:)",
    re.I,
)
_ANSI = re.compile(r"\x1b\[[\d;]*m")


def failures(text):
    """Bound memory, preserve first occurrence, and skip exact repeats."""
    found = []
    for line in io.StringIO(text):
        sample = _ANSI.sub("", line[:320]).strip()[:192]
        if _SIGNAL.match(sample) and sample not in found:
            found.append(sample)
            if len(found) == 4:
                break
    return found
