#!/bin/sh
# Run only in a clean, disposable Linux worker without credentials.
# No external model and no benchmark runners. Dependencies need setup first.
set -eu
cd "$(dirname "$0")"
export OPENHANDS_SUPPRESS_BANNER=1 LITELLM_LOCAL_MODEL_COST_MAP=True
python3 - <<'PY'
from pathlib import Path
import hashlib
import json
import subprocess
from materialize import FILES, REV
root = Path("checkout")
head = subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip()
if head != REV:
    raise SystemExit("Incorrect upstream revision")
expected = json.loads(Path("manifest.json").read_text())
for path in FILES:
    data = (root / path).read_bytes()
    if data != (Path("overlay") / path).read_bytes() or hashlib.sha256(data).hexdigest() != expected[path]:
        raise SystemExit("Source mismatch: " + path)
PY
checkout/.venv/bin/pyright worker.py smoke.py materialize.py
checkout/.venv/bin/ruff check worker.py smoke.py materialize.py
cd checkout
git diff --cached --check
.venv/bin/pyright openhands-sdk/openhands/sdk/agent/agent.py \
    openhands-sdk/openhands/sdk/agent/response_dispatch.py \
    openhands-sdk/openhands/sdk/agent/action_ledger.py
.venv/bin/ruff check openhands-sdk/openhands/sdk/agent/agent.py \
    openhands-sdk/openhands/sdk/agent/response_dispatch.py \
    openhands-sdk/openhands/sdk/agent/action_ledger.py tests/sdk/agent/test_bird_turn.py
.venv/bin/python -m pytest -q --tb=short -o addopts="" --timeout=45 \
    -m "not acp_live and not docker_live and not stress" \
    tests/sdk/agent \
    tests/sdk/conversation/local \
    tests/sdk/context \
    tests/sdk/tool \
    tests/tools/file_editor \
    tests/tools/task_tracker \
    tests/tools/terminal/test_schema.py \
    tests/tools/terminal/test_literal_arg_guard.py \
    tests/sdk/conversation/test_event_store.py \
    tests/sdk/conversation/test_event_tree.py \
    tests/sdk/conversation/test_state_damaged_event_log.py \
    tests/sdk/conversation/test_state_view_cache.py \
    tests/sdk/conversation/test_secret_registry_model_masking.py \
    tests/sdk/llm/test_llm_no_response_retry.py \
    tests/sdk/llm/test_message_tool_call.py \
    tests/sdk/llm/test_reasoning_content.py \
    tests/sdk/llm/test_responses_parsing_and_kwargs.py \
    tests/sdk/llm/test_responses_serialization.py
.venv/bin/python ../smoke.py
