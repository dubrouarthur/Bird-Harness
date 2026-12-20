"""A revision change must remain disqualifying, even for an optional report."""
import json
from pathlib import Path

import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules


@pytest.mark.parametrize("effect,changed", [
    ("pass", False),
    ("Path('.pytest_cache/run.txt').write_text('pass')", False),
    ("Path('report.xml').write_text('same')", True),
    ("Path('new.log').write_text('pass')", True),
    ("Path('ignored.py').write_text('n=2')", True),
    ("Path('src.py').write_text('n=2')", True),
    ("Path('src.py').write_text('n=2'); Path('src.py').write_text('n=1')", True),
    ("Path('src.py').touch()", True),
    ("Path('copy').replace('src.py')", True),
    ("Path('linked').unlink(); Path('linked').symlink_to('copy')", True),
    ("Path('linked').write_text('n=2')", True),
    ("Path('large.bin').open('r+b').write(b'z')", True),
])
def test_root_revision_is_authoritative(tmp_path, monkeypatch, effect, changed):
    monkeypatch.chdir(tmp_path)
    Path('.pytest_cache').mkdir()
    Path('.gitignore').write_text('report.xml\nignored.py\n')
    Path('report.xml').write_text('same')
    for name in ('src.py', 'ignored.py', 'copy'):
        Path(name).write_text('n=1')
    Path('linked').symlink_to('src.py')
    with Path('large.bin').open('wb') as stream:
        stream.truncate(100 * 1024 * 1024)
    Path('test_fixture.py').write_text(
        'from pathlib import Path\nfrom unittest import TestCase\n'
        'class Recorder(TestCase):\n'
        '    def test_a(self): self.assertEqual(1, 1)\n'
        f'    def test_b(self): {effect}\n'
    )
    proposals = ['test_a', 'test_b']

    def send(payload, timeout):
        if not proposals:
            return {'choices': [{'message': {'content': 'All passed.'}, 'finish_reason': 'stop'}]}
        case = proposals.pop(0)
        cmd = f'python3 -m unittest -q test_fixture.Recorder.{case}'
        call = {'id': case, 'type': 'function', 'function': {
            'name': 'project_run', 'arguments': json.dumps({'command': cmd}),
        }}
        return {'choices': [{'message': {'tool_calls': [call]}, 'finish_reason': 'tool_calls'}]}

    report = cli.session('Run both unittest tests.', model='fixture', effort='high',
                         prefix=[], transport=send, external_limits=True)
    stats = report['work_counters']
    assert not proposals and report['calls'] == stats['runs'] == 2
    assert stats['tracked_checks'] == 2
    assert stats.get('changed_test_runs', 0) == stats.get('invalidated_summaries', 0) == int(changed)
    assert stats['open_checks'] == stats['stale_checks'] == 2 * changed
    assert bool(report['outstanding']) is changed
    assert (report['answer'] == 'All passed.') is not changed


def record(p, counters, name, after, **overrides):
    args = {'command': 'python -m unittest -q ' + name}
    receipt = {**args, 'complete': True, 'ok': True, 'exit': 0, 'head': p['head'],
               'changed_during_run': after != p['head'], **overrides}
    p['head'] = after
    rules.observe(p, args, receipt, 'Ran 1 test in 0.001s\n\nOK\n', drift_stats=counters)


def test_overwritten_summary_counted_once_without_relaxing_replay():
    p, stats = {'head': 'v1'}, {}
    record(p, stats, 'one.py', 'v1')
    record(p, stats, 'two.py', 'v1')
    record(p, stats, 'two.py', 'v2')
    assert stats == {'changed_test_runs': 1, 'invalidated_summaries': 2}
    record(p, stats, 'two.py', 'v3')
    assert stats == {'changed_test_runs': 2, 'invalidated_summaries': 2}
    assert [r['status'] for r in rules.pending(p, 'v3')] == ['ok', 'changed']
    assert rules.retry(p, 'v3', subdirectories=True)['command'].endswith('one.py')
    record(p, stats, 'one.py', 'v3')
    assert rules.retry(p, 'v3', subdirectories=True) is None
    assert stats == {'changed_test_runs': 2, 'invalidated_summaries': 2}


@pytest.mark.parametrize('bad', [
    {'command': 'unrelated'}, {'unverified': True}, {'background': True},
    {'complete': False}, {'exit': True}, {'timed_out': True}, {'head': 'after'},
])
def test_incomplete_or_unmatched_receipt_cannot_increment_stats(bad):
    stats = {}
    record({'head': 'before'}, stats, 'private.py', 'after', **bad)
    assert stats == {}
