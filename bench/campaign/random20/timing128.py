"""Descriptive analysis of suite timing. A shell marker is not a verified test result."""
from random20.analysis124 import compare, paired
from random20.analysis125 import sample


def describe():
    rows = [r for r in sample() if r["edits"] and r["first_edit"] > 0]
    for r in rows:
        r["early"] = int(r["suite_pre"] > 0)
        r["late"] = int(r["suite_last"] > r["last_edit"])
    result = {}
    for indicator in ("early", "late"):
        for tolerance in (None, 1.25):
            pairs = paired(rows, indicator, tolerance)
            n, yes, no, delta = compare(rows, indicator, tolerance)
            result[indicator, tolerance] = (
                len(rows), n, round(100 * yes, 2), round(100 * no, 2), round(100 * delta, 2),
                sum(w > l for w, l in pairs.values()), sum(w < l for w, l in pairs.values()),
            )
    return result


if __name__ == "__main__":
    print("marker, max ratio: edited, cells, win %, loss %, task-weighted delta (pp), higher, lower")
    for marker, values in describe().items():
        print(marker, values)
