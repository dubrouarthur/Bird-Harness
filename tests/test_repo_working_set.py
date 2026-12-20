"""Repository working memory changes only the optional, early pass."""
import json
import subprocess
import pytest
from birds import standalone as runner
from birds.canvas import work


@pytest.mark.parametrize("window,expected", [
    (0, 12000), (65536, 12000), (131071, 12000), (131072, 16384),
    (262144, 32768), (524288, 48000), (1048576, 48000),
])
def test_soft_trigger(window, expected):
    def trigger(repo, recover):
        return work._soft_compact_at(window, repository=repo, recovering=recover)
    assert trigger(True, False) == expected
    assert trigger(False, False) == 12000
    assert trigger(True, True) == trigger(False, True) == 6000


@pytest.mark.parametrize("window,external,want", [
    (1048576, True, True), (1048576, False, False), (65536, True, False)
])
def test_interleaved_shell_reads_reach_the_model(tmp_path, monkeypatch, window, external, want):
    monkeypatch.chdir(tmp_path)
    def git(*args):
        subprocess.run(["git", *args], check=True, timeout=10)
    git("init", "-q", "-b", "main")
    for n in range(10):
        (tmp_path / f"source{n}.txt").write_text("origin_%02d\n" % n + ("one line of example data\n" * 390))
    git("add", ".")
    git("-c", "user.name=Local", "-c", "user.email=t@example.invalid", "commit", "-qm", "base")
    prompts = []
    def send(payload, timeout):
        i = len(prompts)
        prompts.append(payload["messages"])
        if i >= 10:
            return dict(choices=[dict(message=dict(content="Review incomplete."), finish_reason="stop")])
        args = dict(command=f"cat source{i}.txt")
        fn = dict(name="project_run", arguments=args) if i % 2 == 0 else dict(
            name="project_read", arguments={"path": f"source{i}.txt", "start": 1, "to_line": 80})
        call = dict(type="function", id=f"op{i}", function=fn)
        return dict(choices=[dict(message=dict(tool_calls=[call]), finish_reason="tool_calls")])
    runner.session("Check the sources, fix the project and commit your changes.", model="fixture",
                   effort="high", prefix=["env"], transport=send, external_limits=external,
                   context_window=window)
    assert len(prompts) >= 11
    last = prompts[10]
    assert "origin_09" in json.dumps(last)
    assert ("origin_00" in json.dumps(last)) == want
    assert "origin_00" in json.dumps(prompts[1])
    assert not any("origin_00" in str(m) for m in last if m["role"] != "tool")
    assert not subprocess.check_output(["git", "status", "--short"])
