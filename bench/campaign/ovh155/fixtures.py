from .extended_a import tasks as a
from .extended_b import tasks as b

tasks = {**a, **b}
assert len(tasks) == 8
suffix = (
    " Change only lib.py. Leave the existing tests untouched. Use Python 3 and its standard library."
    " Run python3 -m unittest -q and check the requested edge cases."
    " Commit your changes on the current branch. Leave a clean working tree. Do not push."
)
