"""Reproduce the registered, stratified 10% minimum without using scores."""
import argparse
import csv
import hashlib
import io
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIZES = {"terminal-bench-2.1": (87, 9), "deep-swe": (108, 11)}
SOURCE = "9dd5b105c40e4629813dc8a2dab6b9ece9486c95add3708457d2db6f82427103"
SEED = "7db5030f6467917b110bca71285f9ddd992ead05fd88c7b9550389b1f5415e9f"


def inventory():
    raw = (HERE.parent / "coverage.csv").read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE or (HERE / "seed.txt").read_text().strip() != SEED:
        raise ValueError("Registered population or seed changed")
    return [(r["benchmark"], r["task"]) for r in csv.DictReader(io.StringIO(raw.decode()))]


def draw(rows, seed=SEED):
    def rank(row):
        return hashlib.sha256(bytes.fromhex(seed) + b"\0" + "\0".join(row).encode()).digest()

    if len(set(rows)) != len(rows) or len(rows) != sum(n for n, _ in SIZES.values()):
        raise ValueError("Missing or repeated task")
    chosen = []
    for bench, (n, quota) in SIZES.items():
        subset = sorted((r for r in rows if r[0] == bench), key=rank)
        if len(subset) != n:
            raise ValueError("Unexpected stratum size")
        chosen.extend(subset[:quota])
    return sorted(chosen, key=rank)


def plan():
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["slot", "benchmark", "task", "attempt"])
    tasks = draw(inventory())
    for attempt in (1, 2, 3):
        for i, (benchmark, task) in enumerate(tasks, 1):
            w.writerow([(attempt-1)*len(tasks)+i, benchmark, task, attempt])
    return buf.getvalue()


def check():
    if (HERE / "schedule.csv").read_text() != plan():
        raise ValueError("Schedule does not match the preregistered draw")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--init", action="store_true", help="Write once to an empty destination")
    if parser.parse_args().init:
        with (HERE / "schedule.csv").open("x", encoding="utf-8", newline="") as stream:
            stream.write(plan())
    check()
    print("Verified 20/195 tasks, 60/585 attempts per version")
