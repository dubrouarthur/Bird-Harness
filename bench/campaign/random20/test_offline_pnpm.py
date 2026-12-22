"""Exercise the pnpm preparation boundary without a network or a real sandbox."""
import base64
import hashlib
from contextlib import nullcontext
from types import SimpleNamespace

import pytest

if __package__:
    from . import calibrate111 as prep
else:
    import calibrate111 as prep


@pytest.mark.parametrize("slot", [4, 9, 18])
@pytest.mark.parametrize("side", ["agent", "verifier"])
@pytest.mark.parametrize("manager", ["pnpm@9.14.2", "9.14.2", "pnpm@9.14.2+sha512.{digest}"])
def test_offline_package_manager_preflight(slot, side, manager, monkeypatch):
    packet = bytes(range(256))
    digest = hashlib.sha512(packet)
    integrity = "sha512-" + base64.b64encode(digest.digest()).decode("ascii")
    uploads = {}

    def write(path, data):
        # The isolated worker's JSON channel carries bytes as Base64.
        uploads[path] = base64.b64decode(base64.b64encode(data), validate=True)

    def get(url):
        assert url in {"https://registry.npmjs.org/pnpm/9.14.2",
                       "https://registry.npmjs.org/pnpm/-/pnpm-9.14.2.tgz"}
        return SimpleNamespace(raise_for_status=lambda: SimpleNamespace(
            json=lambda: {"dist": {"integrity": integrity}}, content=packet))

    def command(box, cmd, **kwargs):
        if isinstance(cmd, list):
            if cmd[0] == "bash":
                return "f" * 40
            assert cmd[0] == "node"
            return manager.format(digest=digest.hexdigest())
        return ""

    fake = SimpleNamespace(files=SimpleNamespace(write=write))
    conf = {"environment": {"docker_image": "dummy"}, "metadata": {"base_commit_hash": "f" * 40}}
    offline = {"allow": ["127.0.0.1"]}

    def create(**kwargs):
        assert kwargs["network"] == offline
        return nullcontext(fake)

    monkeypatch.setattr(prep, "Sandbox", SimpleNamespace(create=create), raising=False)
    monkeypatch.setattr(prep, "TOKEN", None, raising=False)
    monkeypatch.setattr(prep, "network", offline, raising=False)
    monkeypatch.setattr(prep, "spec", lambda number: (None, conf))
    monkeypatch.setattr(prep, "runbox", command)
    monkeypatch.setattr(prep, "httpx", SimpleNamespace(get=get), raising=False)
    with prep.swe("local", slot, side) as box:
        assert box is fake
    assert uploads == {"/tmp/reg": b"", "/tmp/pnpm.tar.gz": packet}
