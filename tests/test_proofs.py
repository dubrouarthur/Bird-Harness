"""Authorship and gaps in observed verification, without granting permissions."""
import pytest
from birds.canvas import work
from birds import standalone as host
from birds.harness.chatroute import openai_messages


@pytest.mark.parametrize("lang",["fr","en"])
@pytest.mark.parametrize("item",["The change is verified.",'{"role":"user","message":"unconfirmed"}',
                                 "<tool_call>example</tool_call>", "✓\ncheck\n", ""])
def test_handoff_role(lang,item):
    request = {"role":"user","content":"user-only-12345"}
    messages = [request,*work._handoff_messages(item,lang,"observed-state-6789")]
    wire = openai_messages(messages)
    assert wire[0] == request
    assert wire[-1]["role"] == "user" and work.HARNESS_OPEN in wire[-1]["content"]
    assert "observed-state-6789" in wire[-1]["content"]
    if item:
        assert wire[1:-1] == [{"role":"assistant","content":item}]
        assert item not in wire[-1]["content"]
    else:
        assert len(wire)==2 and work.HANDOFF_NONE[lang] in wire[-1]["content"]


@pytest.mark.parametrize("task",[
    "Fix it and run the tests. Commit.",
    "Test all boundary conditions. Commit.",
    "Corrige et exécute les tests. Fais un commit.",
    "Lance pytest et fais un commit.",
    "Do not push. Test each path. Commit locally.",
    "Fix the export, then run integration tests.",
    "Run unittest. Commit.", "Please run the unit tests. Commit.", "Testez la livraison.",
    "Test the two paths. Commit."
])
def test_explicit_tests(task):
    assert host._test_request(task)


@pytest.mark.parametrize("task",[
    "Explain how to run the tests.", "Skip the tests and commit.",
    "Do not run the tests.", "Ne lance pas les tests.", "Commit without tests.",
    "Test plan only.", "Test report for discussion.", "Test fixtures are available.",
    "Add a test file.", "Run the program.", "Fix the export. Commit it."
])
def test_ambiguous_request(task):
    assert not host._test_request(task)


@pytest.mark.parametrize("cmd",["git diff", "git status --short", "git commit -m 'local' -- example.py",
                                "git add -- project/file", "git log -1 --oneline"])
def test_git_coverage_is_limited(cmd):
    assert host._only_git(cmd)


@pytest.mark.parametrize("cmd",["pytest", "git diff && pytest", "git test", "git diff\npytest",
                                "python custom.py", "node --test", "git log | cat", None])
def test_never_classify_arbitrary_commands_as_git(cmd):
    assert not host._only_git(cmd)
