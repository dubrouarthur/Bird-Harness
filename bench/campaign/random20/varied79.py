"""Variable read sizes and directions. Compare every visible literal row."""

import random
from collections import Counter
from copy import deepcopy

from birds.canvas import work_focus as wf
from birds.harness import guard


def tested(seed):
    rng = random.Random(seed)
    n = rng.randrange(2, 25)
    rows = []
    ledger = []
    start = rng.randint(1, 150)
    total = 540
    for i in range(n):
        start = max(1, start + rng.randint(-6, 13))
        end = min(total, start + rng.randint(9, 65))
        path = rng.choice(["a.py", "a.py", "b.py"]) if seed % 3 == 0 else "demo.py"
        head = rng.choice(["v1", "v2"]) if seed % 9 == 0 else "v1"
        marker = f"{path}|{head}"
        footer = (
            ""
            if end == total
            else f"\nRange complete. To read on: project_read start={end + 1}"
        )
        p = guard.wrap_untrusted("", "fr" if seed % 2 else "en")
        t = (
            p
            + f"Total lines: {total}\n"
            + "\n".join(
                f"{j}: {marker} data row for exact repeated text with index {5 * j}"
                for j in range(start, end + 1)
            )
            + footer
        )
        args = {"path": path, "start": start, "to_line": end}
        key = wf.read_window(2 * i + 1, args, head, t, p)
        assert key
        ledger.append(key)
        rows.extend(
            [
                {
                    "role": "assistant",
                    "tool_calls": [
                        {
                            "id": str(i),
                            "function": {"name": "project_read", "arguments": args},
                        }
                    ],
                },
                {"role": "tool", "tool_call_id": str(i), "content": t},
            ]
        )

    def ids(rr):
        return Counter(
            line
            for r in rr[1::2]
            for line in r["content"].splitlines()
            if "data row" in line
        )

    prior = deepcopy(rows)
    view = wf.project_windows(rows, ledger)
    assert rows == prior
    assert ids(rows).keys() == ids(view).keys()
    assert rows[::2] == view[::2] and rows[-2:] == view[-2:]
    assert all(
        a["tool_call_id"] == b["tool_call_id"]
        for a, b in zip(rows[1::2], view[1::2], strict=True)
    )
    return len(rows) // 2, len(ids(rows)), ids(rows).total() - ids(view).total()


if __name__ == "__main__":
    totals = [sum(item) for item in zip(*(tested(x) for x in range(500)), strict=True)]
    assert totals == [6227, 62727, 44824]
    print(totals)
