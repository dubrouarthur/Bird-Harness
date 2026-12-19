"""Recompute the before/after comparison from the CSVs, without loading Bird."""
import csv
import re
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
VALID = {"cd_fixed", "cd_green", "cwd_alias", "cwd_root", "cwd_same", "cwd_again_green", "touch_explicit"}
OPEN = {"cd_fail_probe", "cd_other_green", "cd_skipped", "cd_quote", "cd_nested", "cd_env", "cd_pipe",
        "stale_write", "stale_shell", "cwd_sibling", "cwd_again_red", "touch_green", "touch_red",
        "touch_then_edit", "external_change"}
KEYS = set(product(VALID | OPEN, ("unittest", "pytest", "node")))


def read(path):
    rows = {}
    with path.open(newline="", encoding="utf-8") as source:
        for record in csv.DictReader(source):
            name = record["case"]
            key = name, record["runner"]
            if key not in KEYS or key in rows:
                raise ValueError(f"Unexpected or repeated case {key}")
            turns, writes, unresolved, ok, calls, heads = (int(record[k]) for k in (
                "script_turns", "writes", "unresolved", "ok", "worker_calls", "revision_reads"))
            exits = record["suite_exits"]
            if (not re.fullmatch("[01]{1,6}", exits) or {unresolved, ok} - {0, 1}
                    or ok and unresolved != (name in OPEN) or not 1 <= turns <= 10
                    or not 1 <= heads <= 2 or calls < heads + len(exits) or not 0 <= writes <= len(exits)
                    or bool(writes) != name.startswith("touch_")):
                raise ValueError(f"Inconsistent case {key}")
            rows[key] = (ok, int(name in OPEN and not unresolved), int(name in VALID and not unresolved),
                         turns, len(exits), writes, calls, heads)
    if rows.keys() != KEYS:
        raise ValueError("Incomplete panel")
    return rows


def totals(rows):
    return tuple(map(sum, zip(*rows.values())))


def chart(old, new):
    panels = [totals(old), totals(new)]
    rows = [("Correct verdict and execution", 0), ("Unresolved cases missed", 1),
            ("Valid results accepted", 2), ("Test runs", 4), ("Report writes", 5),
            ("Worker calls, including reads", 6), ("Scripted turns", 3)]
    result = ['<svg xmlns="http://www.w3.org/2000/svg" width="824" height="492" viewBox="0 0 824 492" role="img" aria-labelledby="t d">',
              '<title id="t">Revision and directory checks · Bird #30 and #31</title>',
              '<desc id="d">' + " ".join(f"{name} {panels[0][i]} to {panels[1][i]}." for name, i in rows) + '</desc>',
              '<rect width="824" height="492" rx="14" fill="#f3f6fa"/>',
              '<g font-family="DejaVu Sans, sans-serif" fill="#16293f">',
              '<text x="24" y="36" font-size="22" font-weight="bold">Did Bird verify the version it delivered?</text>',
              '<text x="24" y="64" font-size="15">22 scripts × 3 real test runners · fixed model responses · no inference</text>',
              '<rect x="335" y="87" width="18" height="12" rx="3" fill="#788ba2"/>',
              '<text x="361" y="98" font-size="15">#30</text>',
              '<rect x="440" y="87" width="18" height="12" rx="3" fill="#007668"/>',
              '<text x="466" y="98" font-size="15">#31</text>']
    for i, (name, col) in enumerate(rows):
        y = 131 + i * 45
        maximum = max(a[col] for a in panels)
        result.append(f'<text x="24" y="{y+10}" font-size="16">{name}</text>')
        for j, (panel, color) in enumerate(zip(panels, ("#788ba2", "#007668"), strict=True)):
            width = round(382 * panel[col] / max(1, maximum))
            result += [f'<rect x="335" y="{y-9+j*16}" width="{width}" height="11" rx="3" fill="{color}"/>',
                       f'<text x="783" y="{y+2+j*16}" text-anchor="end" font-weight="bold" font-size="14" fill="{color}">{panel[col]}</text>']
    result += ['<text x="24" y="463" font-size="14">Each row uses its own scale. Worker calls include final read-only revision checks.</text>', '</g></svg>']
    return "\n".join(result) + "\n"


if __name__ == "__main__":
    panels = [read(HERE / f"checks{v}.csv") for v in (30, 31)]
    for version, data in enumerate(panels, 30):
        print(version, totals(data))
    (HERE / "scope.svg").write_text(chart(*panels), encoding="utf-8")
