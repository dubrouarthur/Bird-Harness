import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import grader_setup as setup


class OfflineSetup(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.app, self.tests = (Path(tmp.name)/n for n in ('app','tests'))
        self.app.mkdir()
        self.tests.mkdir()
        (self.tests/'test.sh').write_bytes(b'local stub')
        (self.tests/'test_outputs.py').touch()
        self.scaffold = patch.object(setup, 'blob', return_value='19cfbd4695c5016e53bac3f989fc3daca259f315')

    def test_setup_uses_verifier_fixture(self):
        (self.tests/'test.py').write_bytes(b'fixture')
        (self.app/'test.py').write_bytes(b'candidate')
        with self.scaffold:
            self.assertEqual(setup.prepare(self.tests, self.app), self.tests/'test_outputs.py')
        self.assertEqual((self.app/'test.py').read_bytes(), b'fixture')

    def test_unreviewed_setup_rejected(self):
        with self.assertRaises(ValueError):
            setup.prepare(self.tests, self.app)

    def test_missing_fixture_is_infrastructure_failure(self):
        with self.scaffold, self.assertRaises(ValueError):
            setup.prepare(self.tests, self.app)

    def test_never_follow_symlinks(self):
        (self.tests/'test.py').write_bytes(b'fixture')
        (self.app/'test.py').symlink_to(self.tests/'test_outputs.py')
        with self.scaffold, self.assertRaises(ValueError):
            setup.prepare(self.tests, self.app)
        self.assertEqual((self.tests/'test_outputs.py').read_bytes(), b'')

    def test_no_copy_when_not_requested(self):
        with patch.object(setup, 'blob', return_value='cb4a41a45e4b23f4d1f1392fd68f6e47c5dbbf57'):
            setup.prepare(self.tests, self.app)
        self.assertEqual(list(self.app.iterdir()), [])
