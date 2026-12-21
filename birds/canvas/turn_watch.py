"""Advisory loop signals for one uninterrupted request.

Inspired by OpenHands SDK 1.62.0's stuck detector (504a88cab0fb). Count
complete model turns, including parallel groups, and compare their outcomes.
The caller supplies fingerprints only and owns all scheduling and permissions.
"""

from hashlib import sha256


def _key(group):
    # Bound retained state independently of group width. Frame each item so
    # different parallel groups cannot alias through concatenation.
    digest = sha256()
    for item in group:
        data = item.encode("utf-8", "surrogatepass")
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
    return digest.digest()


class TurnWatch:
    """Report once per stable run. A changed or incomplete turn is a barrier."""

    __slots__ = ("_recent", "_active")

    def __init__(self):
        self._recent = ()
        self._active = ""

    def observe(self, actions: tuple[str, ...], results: tuple[str, ...], *, changed: bool) -> str:
        if (changed is not False or type(actions) is not tuple or type(results) is not tuple
                or not actions or len(actions) != len(results)
                or any(type(item) is not str or not item for item in actions)
                or any(type(item) is not str or not item or item == "error:" for item in results)):
            self._recent = ()
            self._active = ""
            return ""

        pair = (_key(actions), _key(results))
        turns = self._recent = (*self._recent[-5:], pair)
        signal = ""
        # A mixed parallel group is not a failed turn. A different error on
        # the same action is new information and breaks the old streak.
        if turns[-3:] == (pair,) * 3 and all(r.startswith("error:") for r in results):
            signal = "errors"
        elif turns[-4:] == (pair,) * 4:
            signal = "repeat"
        elif len(turns) == 6 and turns[0][0] != turns[1][0] and turns == turns[:2] * 3:
            signal = "cycle"

        previous, self._active = self._active, signal
        return signal if signal != previous else ""
