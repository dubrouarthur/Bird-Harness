"""Offline regression checks for the release manifest. No remote side effects."""
import hashlib
import io
import json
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

    def test_public_fixity(self):
        for url in ('http://example.org/', 'https://token@example.org/repo',
                    'https://example.org/resource?t=private', 'https://example.org/repo#frag'):
            with self.assertRaises(ValueError):
                build.public_url(url)
        with self.assertRaises(ValueError):
            build.manifest('abc', build.DEFAULT_HOMEPAGE)
        with self.assertRaises(ValueError):
            build.manifest('a' * 64, build.DEFAULT_HOMEPAGE, 'https://example.org/project/main.tar.gz')


if __name__ == '__main__':
    unittest.main()
