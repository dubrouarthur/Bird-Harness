"""Fail the release if either host edits a frozen controller outside a joint release."""
import hashlib
from pathlib import Path


def test_shared_controller_digest():
    root = Path(__file__).resolve().parents[1]
    digests = {
        "birds/harness/controller.py": "7d83653c5c64763d344c7395446d31be7db6cd68d05429d17cb86d58726c3bde",
        "birds/harness/h166/LICENSE.OpenHands": "14a9b631c658eee682c6c2973525fbdf808c3457176bc47513052c559cc5ce86",
        "birds/harness/h166/__init__.py": "57bce5d90696d4d26b218bdd9fdef615560477a0925a2a89fe0c4f638c249a13",
        "birds/harness/h166/action_ledger.py": "5d747396dfafe39e0a3f060b92abf053c8ae886048ae63d376c626b7cbaed707",
        "birds/harness/h166/agent.py": "7a21b369241ce0c27f6e58ec6a34b192154e69b505a5faf1dc6e194456f4be1c",
        "birds/harness/h166/dispatch.py": "935902c65b8fa9d7ddd46c1b1987a53e9f750116fdf2e0465929882c8d93dbdf",
        "birds/harness/h166/host.py": "1666e94d904260440a3965a1764c0642516c63771b4802b098328bcfdc7cae21",
        "birds/harness/h166/response_dispatch.py": "97f0c01a0dab09522398cfdc33fe01791435b536e566de0d86a521f13ed4c301"
    }
    for name, digest in digests.items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest, name
