"""Offline by default. Set BIRD_TEST_INSTALL=1 to fetch and run the pinned public release."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

INSTALL = (Path(__file__).resolve().parents[1] / "install.sh").read_text()
VERSION = re.search(r"^version=(.+)$", INSTALL, re.MULTILINE)[1]
LIVE = os.getenv("BIRD_TEST_INSTALL") == "1"


@unittest.skipUnless(os.name == "posix", "POSIX installer")
class Installer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name).resolve()
        self.home = self.work / "guest with spaces"
        self.home.mkdir()
        self.bin = self.home / ".local/bin"
        self.root = self.home / ".local/share/bird-harness"
        self.tools = self.work / "tools"
        self.tools.mkdir()
        # Explicit allowlist. No Docker, Git, Python, uv, real keys or shell profiles.
        for name in ["cat", "dirname", "gzip", "ln", "mkdir", "mktemp", "readlink", "rm", "sh", "tar", "uname"]:
            (self.tools / name).symlink_to(shutil.which(name))
        checksum = shutil.which("sha256sum") or shutil.which("shasum")
        (self.tools / Path(checksum).name).symlink_to(checksum)
        self.env = {"PATH": str(self.tools), "HOME": str(self.home), "TMPDIR": str(self.work),
                        "PYTHONDONTWRITEBYTECODE": "1"}
        self.addCleanup(self.assert_clean)

    def assert_clean(self):
        self.assertFalse(list(self.root.glob("download.*")))
        for profile in ".profile", ".bashrc", ".zshrc", ".bash_profile":
            self.assertFalse((self.home / profile).exists())

    def stub(self, name, body):
        path = self.tools / name
        path.unlink(missing_ok=True)
        path.write_text("#!/bin/sh\n" + body + "\n")
        path.chmod(0o700)

    def invoke(self, *args, data="", code=0):
        proc = subprocess.run(args, cwd=self.home, env=self.env, input=data, text=True,
                              capture_output=True, timeout=300, check=False)
        self.assertEqual(proc.returncode, code, proc.stderr[-500:])
        return proc.stdout + proc.stderr

    def reject(self, expected, script=INSTALL):
        output = self.invoke("/bin/sh", data=script, code=1)
        self.assertIn(expected, output)
        self.assertNotIn("passed its offline demo", output)
        self.assertFalse(list(self.root.glob("release.*")))

    def test_bad_home(self):
        self.env["HOME"] = "relative"
        self.reject("absolute path")

    def test_preserve_foreign_file_and_broken_symlink(self):
        self.bin.mkdir(parents=True)
        (self.bin / "bird").write_text("mine")
        self.reject("bird exists")
        self.assertEqual((self.bin / "bird").read_text(), "mine")
        (self.bin / "bird").unlink()
        (self.bin / "bird-check").symlink_to("elsewhere")
        self.reject("bird-check exists")
        self.assertEqual(os.readlink(self.bin / "bird-check"), "elsewhere")

    def test_preserve_foreign_current(self):
        self.root.mkdir(parents=True)
        (self.root / "current").symlink_to(self.work)
        self.reject("Unexpected file")
        self.assertEqual((self.root / "current").resolve(), self.work)

    def test_missing_curl(self):
        self.reject("Install curl")

    def test_network_failure(self):
        self.stub("curl", "exit 22")
        self.reject("Could not download")

    def test_checksum_rejected(self):
        self.stub("curl", 'for file; do :; done; printf broken >"$file"')
        self.reject("SHA-256 mismatch")

    def test_interrupted_uv_does_not_publish(self):
        self.stub("curl", 'for file; do :; done; printf example >"$file"')
        self.stub("uv", "exit 1")
        fixture = hashlib.sha256(b"example").hexdigest()
        self.reject("Could not prepare Python",
                    re.sub(r"^archive_sha256=.*$", f"archive_sha256={fixture}", INSTALL, flags=re.MULTILINE))
        self.assertFalse((self.bin / "bird").exists())
        self.assertFalse((self.root / "current").is_symlink())

    @unittest.skipUnless(LIVE, "explicit public download required")
    def test_clean_install(self):
        self.check_release(bootstrap=True)

    @unittest.skipUnless(LIVE and shutil.which("uv"), "explicit public download and local uv required")
    def test_existing_uv(self):
        (self.tools / "uv").symlink_to(shutil.which("uv"))
        (self.tools / "python3").symlink_to(shutil.which("python3"))
        self.env["PATH"] = str(self.bin) + ":" + str(self.tools)
        self.check_release(bootstrap=False)

    def check_release(self, bootstrap):
        (self.tools / "curl").symlink_to(shutil.which("curl"))
        for key, value in os.environ.items():
            if key.lower() in {"http_proxy", "https_proxy", "no_proxy", "all_proxy", "ssl_cert_file"}:
                self.env[key] = value
        result = self.invoke("/bin/sh", data=INSTALL)
        self.assertIn("passed its offline demo", result)
        self.assertIn("Docker is missing", result)
        self.assertEqual("temporary copy of uv" in result, bootstrap)
        self.assertEqual('export PATH="$HOME/.local/bin:$PATH"' in result, bootstrap)
        self.assert_clean()
        self.env = {"PATH": f"{self.bin}:{self.tools}", "HOME": str(self.home), "TMPDIR": str(self.work)}
        self.assertIn("bird " + VERSION, self.invoke("bird", "--version"))
        self.assertIn("saved workbook passed", self.invoke("bird", "demo"))
        self.assertIn("usage:", self.invoke("bird-check", "--help"))
        doctor = json.loads(self.invoke("bird", "doctor", "--json", code=1))
        self.assertEqual(doctor["checks"]["docker"]["status"], "missing")
        self.assertIn("Install Docker", self.invoke("bird", "setup", code=1))
        self.prompt()
        # Repair a deleted link offline. A failed subsequent upgrade keeps the old CLI.
        installed = (self.root / "current").resolve()
        self.stub("curl", "exit 22")
        (self.bin / "bird-check").unlink()
        self.assertIn("already installed", self.invoke("/bin/sh", data=INSTALL))
        self.assertTrue((self.bin / "bird-check").is_file())
        future = INSTALL.replace("version=" + VERSION, "version=999.0.0")
        self.assertIn("Could not download", self.invoke("/bin/sh", data=future, code=1))
        self.assertEqual((self.root / "current").resolve(), installed)
        self.assertIn("bird " + VERSION, self.invoke("bird", "--version"))
        self.assertEqual(list(self.root.glob("release.*")), [installed])

    def prompt(self):
        import pty
        import select
        import time

        master, slave = pty.openpty()
        try:
            with subprocess.Popen(["bird"], cwd=self.home, env=self.env, stdin=slave, stdout=slave,
                                  stderr=slave) as child:
                # The CLI discards trailing pasted lines to avoid an unintended
                # second task. Type the next command only at the next prompt.
                output = bytearray()
                deadline = time.monotonic() + 25
                try:
                    for command in (b"/help\n", b"/quit\n"):
                        cursor = len(output)
                        while "› ".encode() not in output[cursor:]:
                            self.assertLess(time.monotonic(), deadline, "Missing interactive prompt")
                            if select.select([master], [], [], 0.2)[0]:
                                output.extend(os.read(master, 8192))
                            self.assertIsNone(child.poll())
                        os.write(master, command)
                    self.assertEqual(child.wait(timeout=10), 0)
                finally:
                    if child.poll() is None:
                        child.kill()
                text = " ".join(output.decode().split())
                self.assertIn("Inference may incur charges", text)
                self.assertIn("Exit without sending", text)
        finally:
            os.close(slave)
            os.close(master)


if __name__ == "__main__":
    unittest.main()
