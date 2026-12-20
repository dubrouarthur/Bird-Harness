"""Register the next stratum of Qwen tasks. No new seed, trial access or ranking data."""
import argparse
import csv
import hashlib
import io
from pathlib import Path
from random20 import draw

HERE = Path(__file__).resolve().parent


def groups(inventory):
    def rank(row):
        return hashlib.sha256(bytes.fromhex(draw.SEED) + b"\0" + "\0".join(row).encode()).digest()
    panel = draw.draw(inventory)
    fresh = []
    for suite, (size, quota) in draw.SIZES.items():
        rows = sorted((r for r in inventory if r[0] == suite), key=rank)
        if len(rows) != size or rows[:quota] != [r for r in panel if r[0] == suite]:
            raise ValueError("Selection differs from the existing panel")
        fresh.extend(rows[quota:2*quota])
    if len(fresh) != len(panel) or set(panel) & set(fresh):
        raise ValueError("Extension must be disjoint and the same size")
    return panel, sorted(fresh, key=rank)


def plan():
    draw.check()
    original, added = groups(draw.inventory())
    rows = io.StringIO(draw.plan(), newline="")
    rows.seek(0, 2)
    writer = csv.writer(rows, lineterminator="\n")
    offset = len(original) * 3
    for attempt in range(1, 4):
        for n, (suite, task) in enumerate(added, 1):
            writer.writerow([offset + (attempt - 1) * len(added) + n, suite, task, attempt])
    return rows.getvalue()


def verify(path):
    if path.read_bytes() != plan().encode():
        raise ValueError("Registered schedule has changed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--init", action="store_true")
    dest = HERE / "schedule.csv"
    if parser.parse_args().init:
        with dest.open("x", encoding="utf-8", newline="") as stream:
            stream.write(plan())
    verify(dest)
    print("Registered 40/195 tasks, 120/585 trials. Zero model calls.")


def eligible_slots():
    """Return eligible slot numbers only. Preserve all gaps and the full denominator."""
    verify(HERE / "schedule.csv")
    excluded = {70, 74, 79}
    return tuple(n for n in range(1, 121) if n <= 60 or (61 + (n-61) % 20) not in excluded)
