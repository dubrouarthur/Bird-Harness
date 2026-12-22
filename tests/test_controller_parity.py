"""Fail the release if either host edits a frozen controller outside a joint release."""
import hashlib
from pathlib import Path


def test_shared_controller_digest():
    root = Path(__file__).resolve().parents[1]
    digests = {
        "birds/harness/controller.py": "7d83653c5c64763d344c7395446d31be7db6cd68d05429d17cb86d58726c3bde",
        "birds/harness/h166/LICENSE.OpenHands": "14a9b631c658eee682c6c2973525fbdf808c3457176bc47513052c559cc5ce86",
        "birds/harness/h166/__init__.py": "57bce5d90696d4d26b218bdd9fdef615560477a0925a2a89fe0c4f638c249a13",
        "birds/harness/h166/action_ledger.py": "d75044cda04d8e1d0aaf80b7588cf483187b7ffb768b00f53ca5279b7ce2430d",
        "birds/harness/h166/agent.py": "dd196189a3ebd5b2fe613423d6c0f5e5509351bcaa4c865677267f01769be4be",
        "birds/harness/h166/dispatch.py": "935902c65b8fa9d7ddd46c1b1987a53e9f750116fdf2e0465929882c8d93dbdf",
        "birds/harness/h166/host.py": "c984ffddb8b68213cc00af102be2cd3b17e77bb9c4ff24838de73aa243345cc3",
        "birds/harness/h166/response_dispatch.py": "41d645e7f1fe01677f43ad99ac923d1b8ded2650f1c053504785c643962c08e3"
    }
    for name, digest in digests.items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest, name
