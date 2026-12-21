"""Bird SDK worker API. Import only *inside* a disposable, isolated workspace.

The external supervisor owns model access, network isolation, timeout and grading.
No provider credentials are needed here. Policy is mandatory and supplied by host.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

from openhands.sdk import LLM, Conversation
from openhands.sdk.agent.action_ledger import ActionLedger
from openhands.sdk.conversation import LocalConversation
from openhands.sdk.settings.model import ConversationSettings, OpenHandsAgentSettings
from openhands.sdk.tool.defaults import launch_tool_specs


def local_model(*, url: str, model: str, context_window: int, effort: str) -> LLM:
    """The isolated worker can contact only the supervisor's local relay."""
    parsed = urlsplit(url)
    if (
        parsed.scheme != "http"
        or parsed.hostname not in {"127.0.0.1", "::1"}
        or parsed.port is None
        or not parsed.port
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path.rstrip("/") != "/v1"
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Expected a loopback OpenAI-compatible /v1 relay")
    if not model.startswith("openai/") or context_window < 1:
        raise ValueError(
            "Expected a model routed by the local relay and its context size"
        )
    return LLM(
        usage_id="agent",
        model=model,
        base_url=url.rstrip("/"),
        api_key="hlb-sandbox-native-audit",  # non-secret loopback marker
        max_input_tokens=context_window,
        reasoning_effort=effort,
        capability_overrides={"supports_reasoning_effort": True},
    )


@contextmanager
def session(
    *,
    llm: LLM,
    workspace: Path,
    policy,
    write: Callable[[dict[str, int | str]], None],
    analyzer=None,
    persistence: Path | None = None,
) -> Iterator[LocalConversation]:
    """One new conversation. The caller must enforce isolation outside the SDK."""
    if policy is None:
        raise ValueError("Approval policy required")
    if not workspace.is_dir():
        raise ValueError("Missing isolated workspace")
    import openhands.tools  # noqa: F401

    settings = OpenHandsAgentSettings(llm=llm)
    configured = settings.model_copy(
        update={
            "tools": launch_tool_specs(settings.tools, browser_available=False),
        }
    )
    app = ConversationSettings(agent_settings=configured)
    ledger = ActionLedger(write)
    conversation = Conversation(
        agent=configured.create_agent(),
        workspace=str(workspace.resolve()),
        callbacks=[ledger],
        persistence_dir=str(persistence.resolve()) if persistence else None,
        max_iteration_per_run=app.max_iterations,
        visualizer=None,
    )
    try:
        conversation.set_confirmation_policy(policy)
        if analyzer is not None:
            conversation.set_security_analyzer(analyzer)
        yield conversation
    finally:
        try:
            conversation.close()
        finally:
            ledger.close()
