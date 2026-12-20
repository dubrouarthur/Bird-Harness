"""Offline regression checks for the release manifest. No remote side effects."""
import hashlib
import io
import json
import os
import shlex
import stat
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

import build_manifest as build


def sample(path, extra=None, *, version=build.VERSION, cli=None):
    pyproject = f'[project]\nname="bird-harness"\nversion="{version}"\nlicense="Apache-2.0"\n'
    if cli is None:
        cli = (build.ROOT / build.CLI_PATH).read_bytes()
    with tarfile.open(path, 'w:gz') as archive:
        for name, body in [('pyproject.toml', pyproject.encode()), ('birds/__init__.py', b''),
                           ('birds/standalone.py', cli)]:
            info = tarfile.TarInfo(name)
            info.size = len(body)
            archive.addfile(info, io.BytesIO(body))
        if extra is not None:
            archive.addfile(extra)


class ManifestTests(unittest.TestCase):
    def test_only_final_versions_matching_the_reviewed_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "birds").mkdir()
            for version in ("0.1.3", "0.1.4", "0.1.4rc1", "0.1.4+local", "01.2.3", "0.1"):
                (root / "pyproject.toml").write_text(
                    f'[project]\nname="bird-harness"\nversion="{version}"\n')
                cli = root / build.CLI_PATH
                cli.write_text(f'VERSION = "{version}"\nraise AssertionError("not imported")\n')
                if version in ("0.1.3", "0.1.4"):
                    self.assertEqual(build.release_version(root), version)
                else:
                    with self.assertRaises(ValueError):
                        build.release_version(root)
            (root / "pyproject.toml").write_text('[project]\nname="bird-harness"\nversion="0.1.4"\n')
            for code in ('VERSION = "0.1.3"', 'VERSION = get_version()', 'VERSION = "0.1.4"\nVERSION = "0.1.4"'):
                cli.write_text(code)
                with self.assertRaises(ValueError):
                    build.release_version(root)

    def test_archive_cannot_override_the_source_version_or_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / build.ARCHIVE
            source = (build.ROOT / build.CLI_PATH).read_bytes()
            for args in ({"version": "0.0.0"}, {"cli": b"!" + source[1:]},
                         {"extra": tarfile.TarInfo("birds/standalone/__init__.py")}):
                sample(archive, **args)
                with self.assertRaises(ValueError):
                    build.archive_digest(archive)

    def test_digest_and_proxy_bindings(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / build.ARCHIVE
            sample(archive)
            recipe = build.manifest(build.archive_digest(archive), build.DEFAULT_HOMEPAGE)
            release = recipe['install']['release']
            self.assertEqual(recipe["version"], build.VERSION)
            self.assertEqual(build.ARCHIVE, f"bird-harness-{build.VERSION}.tar.gz")
            for key in ("context_window", "compaction", "loop"):
                self.assertIn(f"Bird {build.VERSION},", recipe["settings"][key]["source"])
            self.assertEqual(release['sha256'], hashlib.sha256(archive.read_bytes()).hexdigest())
            self.assertTrue(release['url'].endswith('/' + build.ARCHIVE))
            self.assertNotIn('HF_TOKEN', json.dumps(recipe))
            self.assertNotIn('BIRD_API_KEY', recipe['run'])
            self.assertEqual(recipe["trajectory"], "atif")
            for flag in ('<model>', '<effort>', '<base_url>', '<task_file>', '<context_window>'):
                self.assertIn(flag, recipe["run"])
            self.assertLessEqual(len(recipe["board"]["command"]), 200)
            for flag in ("--model", "--effort", "--task-file", "--base-url", "--context-window",
                         "--max-output-tokens", "--trajectory", "--isolated", "--external-limits"):
                self.assertIn(flag, recipe["board"]["command"])
                self.assertIn(flag, recipe["run"])
            self.assertIn("--isolated --external-limits", recipe["run"])
            self.assertLess(build.LOGO.stat().st_size, 100000)

    def test_no_traversal_links_or_ambiguous_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / build.ARCHIVE
            link = tarfile.TarInfo('file')
            link.type, link.linkname = tarfile.SYMTYPE, 'birds/standalone.py'
            for item in (link, tarfile.TarInfo('../other'), tarfile.TarInfo('/etc/other'),
                         tarfile.TarInfo('./birds/standalone.py')):
                sample(archive, item)
                with self.assertRaises(ValueError):
                    build.archive_digest(archive)

    def test_verified_public_source(self):
        if build.VERSION != "0.1.9":
            self.skipTest("Release specific")
        digest = "9f378446bc0a85496151ca86b8c9214e750ef3cce5f36734f4553a4f25a7e8bd"
        def url(sha=digest, root=build.DEFAULT_HOMEPAGE, explicit=None):
            return build.manifest(sha, root, explicit)["install"]["release"]["url"]
        self.assertEqual(url(), "https://raw.githubusercontent.com/dubrouarthur/Bird-Harness/"
                          "158f76c60fcad43e3d7876bc80676cb27ed47e5f/bird-harness-0.1.9.tar.gz")
        self.assertIn("/releases/download/", url("0" * 64))
        self.assertTrue(url(root="https://example.org").startswith("https://example.org/"))
        explicit = "https://example.org/releases/" + build.ARCHIVE
        self.assertEqual(explicit, url(explicit=explicit))

    def test_public_fixity(self):
        for url in ('http://example.org/', 'https://token@example.org/repo',
                    'https://example.org/resource?t=private', 'https://example.org/repo#frag'):
            with self.assertRaises(ValueError):
                build.public_url(url)
        with self.assertRaises(ValueError):
            build.manifest('abc', build.DEFAULT_HOMEPAGE)
        with self.assertRaises(ValueError):
            build.manifest('a' * 64, build.DEFAULT_HOMEPAGE, 'https://example.org/project/main.tar.gz')


@unittest.skipUnless(sys.platform.startswith("linux"), "the community worker runs on Linux")
class HarborTraceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.work = self.root / "project"
        self.work.mkdir()
        self.logs = self.root / "logs" / "agent"
        self.logs.mkdir(parents=True)
        self.logs.chmod(0o777)  # Harbor 0.24.0, BaseEnvironment.ensure_dirs
        self.final = self.logs / "trajectory.json"
        self.private = self.logs / "bird"
        self.recipe = build.manifest("a" * 64, build.DEFAULT_HOMEPAGE)

    def shell(self, command, status=0):
        proc = subprocess.run(["bash", "-c", command.replace("<logs>", str(self.logs))],
                              cwd=self.work, timeout=15, capture_output=True, text=True, umask=0o022,
                              env={"PATH": os.defpath, "BIRD_API_KEY": "dummy-meter-secret"})
        if status is None:
            self.assertNotEqual(proc.returncode, 0)
        else:
            self.assertEqual(proc.returncode, status, proc.stderr)

    def setup_logs(self, status=0):
        # The worker installs once, before running the agent or any task commands.
        for command in self.recipe["install"]["setup"]:
            if "<logs>" in command:
                self.shell(command, status)

    def run_agent(self, exit_code=0):
        # Use the real checkpoint writer. Substitute the model loop to avoid any
        # credential, network, package install or provider dependency in this suite.
        script = '''
import os, sys
sys.path.insert(0, sys.argv[1])
from birds.standalone_trace import Trajectory
assert os.umask(0o022) == 0o022
record = Trajectory(sys.argv[sys.argv.index("--trajectory") + 1], "task", "demo")
record.append({"tool": "project_read", "arguments": {}, "result": "dummy-meter-secret"})
if int(sys.argv[2]):
    os._exit(int(sys.argv[2]))
record.append({"answer": "done"})
'''
        launch = shlex.join([sys.executable, "-IB", "-c", script, str(build.ROOT), str(exit_code)])
        cmd = self.recipe["run"].replace("<install>/venv/bin/python -I -m birds.standalone", launch)
        cmd = cmd.replace("<task_file>", "task").replace("<context_window>", "1000")
        self.shell(cmd.replace("<max_output_tokens>", "100"), exit_code)

    def publish(self, status=0):
        self.assertEqual(len(self.recipe["after_run"]), 1)
        self.shell(self.recipe["after_run"][0], status)

    def test_completed_checkpoint_in_shared_log_mount(self):
        self.setup_logs()
        self.run_agent()
        self.publish()
        self.assertEqual(stat.S_IMODE(self.logs.stat().st_mode), 0o777)
        self.assertEqual(stat.S_IMODE(self.private.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE((self.private / "bird.log").stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.final.stat().st_mode), 0o600)
        self.assertEqual(self.final.stat().st_nlink, 1)
        trace = json.loads(self.final.read_bytes())
        self.assertEqual(trace["schema_version"], "ATIF-v1.8")
        self.assertEqual(trace["steps"][-1]["message"], "done")
        self.assertNotIn("dummy-meter-secret", self.final.read_text())

    def test_worker_finally_publishes_last_checkpoint_after_hard_exit(self):
        self.setup_logs()
        self.run_agent(73)
        self.publish()
        steps = json.loads(self.final.read_bytes())["steps"]
        self.assertEqual(len(steps), 2)
        self.assertIn("observation", steps[-1])

    def test_log_collisions_do_not_redirect_or_overwrite(self):
        victim = self.root / "other"
        victim.write_text("unchanged")
        self.private.symlink_to(self.work)
        self.setup_logs(status=None)
        self.assertFalse(any(self.work.iterdir()))
        self.private.unlink()
        self.setup_logs()
        self.run_agent()
        self.final.symlink_to(victim)
        self.publish(status=None)
        self.assertTrue(self.final.is_symlink())
        self.assertEqual(victim.read_text(), "unchanged")
        self.final.unlink()
        self.final.write_text("prior result")
        self.publish(status=None)
        self.assertEqual(self.final.read_text(), "prior result")

    def test_replaced_private_source_is_rejected(self):
        self.setup_logs()
        self.run_agent()
        original = self.private / "trajectory.json"
        original.rename(self.root / "real")
        original.symlink_to(self.root / "real")
        self.publish(status=None)
        self.assertFalse(self.final.is_symlink() or self.final.exists())
        original.unlink()
        (self.root / "real").rename(original)
        self.private.rename(self.root / "moved")
        self.private.symlink_to(self.root / "moved")
        self.publish(status=None)
        self.assertFalse(self.final.is_symlink() or self.final.exists())


if __name__ == '__main__':
    unittest.main()
