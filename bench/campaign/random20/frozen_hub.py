"""Rebuild the original Qwen4 cell bytes from an immutable, hashed release.

The bucket's results/ paths are mutable, even between two snapshots of 0.1.20.
Only metadata is read. No trial folders, actions or model messages are opened.
"""

import gzip
import hashlib
import io
import re
import urllib.request
from functools import lru_cache
from threading import Lock

BASE = "https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/"
ARCHIVE = "releases/v0.1.19/20261218T151346Z/trials.csv.gz"
DIGEST = "c63b5d2e2ecf0be40b512981e3a3448843b146291535c667c966b4bca6ff7ba6"
SIZE = 11_947_423
MODEL = "Qwen/Qwen4-35B-A3B-FP8"
CELL = re.compile(
    r"results/[a-z0-9-]+/Qwen4-35B-A3B-FP8_high/(deep-swe|terminal-bench-2\.1)/trials\.csv"
)
_LOCK = Lock()


def verify(raw, digest, cap):
    if len(raw) > cap or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Unexpected Hub data size or SHA-256")
    return raw


def read_public(path, digest, cap):
    with urllib.request.urlopen(BASE + path, timeout=60) as response:
        return verify(response.read(cap + 1), digest, cap)


def split_cells(blob):
    # Preserve original quoting, precision, row order and line endings. In
    # this pinned archive the first four columns are unquoted identifiers.
    cells = {}
    with gzip.GzipFile(fileobj=io.BytesIO(blob)) as fh:
        header = fh.readline(1024)
        if not header.startswith(b"harness,model,effort,benchmark,"):
            raise ValueError("Unexpected Hub header")
        size = 0
        for row in fh:
            size += len(row)
            if size > 96_000_000:
                raise ValueError("Unexpected Hub data volume")
            name, model, effort, suite, _ = row.split(b",", 4)
            if model != MODEL.encode() or effort != b"high":
                continue
            path = f"results/{name.decode()}/Qwen4-35B-A3B-FP8_high/{suite.decode()}/trials.csv"
            if not CELL.fullmatch(path):
                raise ValueError("Unexpected cell")
            if path not in cells:
                cells[path] = bytearray(header)
            cells[path].extend(row)
    return {name: bytes(value) for name, value in cells.items()}


@lru_cache(maxsize=1)
def _archive():
    return split_cells(read_public(ARCHIVE, DIGEST, SIZE))


def checked_read(path, checksum, cap):
    if not CELL.fullmatch(path):
        return read_public(path, checksum, cap)
    # The usual caller starts a pool. Fetch and check the archive only once.
    with _LOCK:
        cells = _archive()
    if path not in cells:
        raise ValueError("Missing Hub cell")
    return verify(cells[path], checksum, cap)
