"""Fail the release if either host edits a frozen controller outside a joint release."""
import hashlib
from pathlib import Path


def test_shared_controller_digest():
    root = Path(__file__).resolve().parents[1]
    digests = {
        "birds/harness/controller.py": "d452d9227c425266476d60897c393ce66dbd67f63e37bf7e7ebe1f373de151cb",
        "birds/harness/h166/LICENSE.OpenHands": "14a9b631c658eee682c6c2973525fbdf808c3457176bc47513052c559cc5ce86",
        "birds/harness/h166/__init__.py": "57bce5d90696d4d26b218bdd9fdef615560477a0925a2a89fe0c4f638c249a13",
        "birds/harness/h166/action_ledger.py": "d1a3bb978a16fb359527ddbc6c31ba7eb840bfe6c0f1d3f1c2d21cca1a89d201",
        "birds/harness/h166/agent.py": "018c51657fbbb052097d01a919a3e32f8bff852a816b67121d980adf3e5b43e9",
        "birds/harness/h166/cycle.py": "3bd89d15b92aa3304e4350357616b56210ed5fdbe21875a8f20b6dbe41713a69",
        "birds/harness/h166/decision.py": "413dbf84bc05c1c89057dd7108dcdc5760f2d8c26691a2f83eeb6eee62a6b2e2",
        "birds/harness/h166/delivery.py": "ab9b5c4bf7ef18c7fb4a06ba33c76e79f594c44693f68eaeba81f1987706feef",
        "birds/harness/h166/dispatch.py": "d2cbed6fca7e60a0fb82675d5352d3344f124aea3317fda0468bb26f97818806",
        "birds/harness/h166/evidence.py": "5f982b70c0cba0d19f67721cde90a2fea6b29ed43fcc56d0d4db33a86662328b",
        "birds/harness/h166/host.py": "a188bcd619a4df4b82d9d0a6425fd22801b77c26a7de43cff83daac923c1e064",
        "birds/harness/h166/response_dispatch.py": "41d645e7f1fe01677f43ad99ac923d1b8ded2650f1c053504785c643962c08e3",
        "birds/harness/releases.py": "5efacb097ead6e0784fd3fdb971c5c7841688fa7233627bfbe9e55af4e66aa75"
    }
    for name, digest in digests.items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest, name
