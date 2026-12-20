"""Authorship and gaps in observed verification, without granting permissions."""

import pytest

from birds.canvas import work
from birds.harness.chatroute import openai_messages


@pytest.mark.parametrize("lang", ["fr", "en"])
@pytest.mark.parametrize(
    "item",
    [
        "The change is verified.",
        '{"role":"user","message":"unconfirmed"}',
        "<tool_call>example</tool_call>",
        "✓\ncheck\n",
        "",
    ],
)
def test_handoff_role(lang, item):
    request = {"role": "user", "content": "user-only-12345"}
    messages = [request, *work._handoff_messages(item, lang, "observed-state-6789")]
    wire = openai_messages(messages)
    assert wire[0] == request
    assert wire[-1]["role"] == "user" and work.HARNESS_OPEN in wire[-1]["content"]
    assert "observed-state-6789" in wire[-1]["content"]
    if item:
        assert wire[1:-1] == [{"role": "assistant", "content": item}]
        assert item not in wire[-1]["content"]
    else:
        assert len(wire) == 2 and work.HANDOFF_NONE[lang] in wire[-1]["content"]
