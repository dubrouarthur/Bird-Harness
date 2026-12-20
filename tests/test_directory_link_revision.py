"""Retargeting a directory link can change code at an unchanged file path."""
from pathlib import Path

import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules


def test_directory_retarget_during_test_invalidates_result(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for name in ('a', 'b'):
        Path(name).mkdir()
        Path(name, 'value').write_text(name)
    Path('current').symlink_to('a', target_is_directory=True)
    Path('test_link.py').write_text(
        "from pathlib import Path\n"
        "from unittest import TestCase\n"
        "class Example(TestCase):\n"
        "    def test_path(self):\n"
        "        self.assertEqual('a', Path('current/value').read_text())\n"
        "        Path('current').unlink()\n"
        "        Path('current').symlink_to('b', target_is_directory=True)\n"
    )
    project = cli.Project([], [])
    args = {'command': 'python3 -m unittest -q test_link.py'}
    output = project.execute('project_run', args)
    receipt = project.state['last_run']
    rules.observe(project.state, args, receipt, output)
    assert receipt['exit'] == 0 and Path('current/value').read_text() == 'b'
    assert receipt.get('changed_during_run') is True
    assert not rules.current_test(project.state, project.state['head'])
    assert rules.retry(project.state, project.state['head'], subdirectories=True) is None
    assert 'files changed during the test' in project.final_checks()
    # Explicit second invocation demonstrates that the earlier pass is stale.
    project.execute('project_run', args)
    assert project.state['last_run']['exit'] == 1


@pytest.mark.parametrize('name', ['current', '.pytest_cache'])
def test_link_itself_counts_but_external_contents_do_not(tmp_path, monkeypatch, name):
    workspace = tmp_path / 'work'
    workspace.mkdir()
    target = tmp_path / 'external'
    target.mkdir()
    monkeypatch.chdir(workspace)
    project = cli.Project([], [])
    def revision():
        return project.rpc('head', {})['head']

    baseline = revision()
    link = workspace / name
    link.symlink_to(target, target_is_directory=True)
    linked = revision()
    assert baseline != linked
    (target / 'value').write_text('external change')
    assert revision() == linked
    link.unlink()
    assert revision() == baseline
