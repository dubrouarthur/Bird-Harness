"""Find short inputs that distinguish candidates which all pass the public examples.

No implementation, task id, correct answer, or hidden test enters choose(). A
disagreement is an open question. Never assume that the majority is right.
"""
from itertools import combinations


def boundaries(examples):
    """Fixed local string perturbations. No oracle or task-specific rule."""
    seen = set(examples)
    for value in examples:
        if type(value) is not str or len(value) > 64:
            continue
        variants = [value.strip(), value.swapcase(), value + " ", value + "0", " " + value]
        for i, char in enumerate(value):
            if char.isdigit():
                variants.extend(value[:i] + new + value[i + 1:] for new in ("9", "0", "X"))
            variants.append(value[:i] + value[i + 1:])
        for variant in variants:
            if variant not in seen:
                seen.add(variant)
                yield variant
                if len(seen) >= 512:
                    return


def choose(outputs, limit=3):
    """Greedy pair coverage. Outputs must be type-stable, hashable observations.

    None means a missing observation. Only use rows with all candidates present.
    Return indexes, never decide what the expected answer should be.
    """
    if not 1 <= limit <= 8 or not outputs:
        return ()
    n = len(outputs[0])
    if not 2 <= n <= 24 or len(outputs) > 512 or any(len(row) != n for row in outputs):
        raise ValueError("Invalid probe matrix")
    left = set(combinations(range(n), 2))
    hits = [{(a, b) for a, b in left if row[a] != row[b]} if None not in row else set() for row in outputs]
    chosen = []
    while left and len(chosen) < limit:
        i = max(range(len(hits)), key=lambda j: len(hits[j] & left))
        if not hits[i] & left:
            break
        chosen.append(i)
        left -= hits[i]
    return tuple(chosen)
