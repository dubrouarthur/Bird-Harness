"""Old compacted requests must not demonstrate invalid tool schemas to the model."""
import copy
import json

import pytest
from jsonschema import Draft202012Validator

from birds import standalone as stand
from birds.canvas import work


def call(n, name, args):
    return {"id": f"c{n}", "type": "function", "function": {"name": name, "arguments": args}}


def receipt(n, text):
    return {"role": "tool", "content": text, "tool_call_id": f"c{n}"}


def verify(wire):
    validators = {schema["function"]["name"]: Draft202012Validator(schema["function"]["parameters"])
                  for schema in stand.SCHEMAS}
    pending = []
    for m in wire:
        if m["role"] == "tool":
            assert pending and m["tool_call_id"] == pending.pop(0)
            continue
        assert not pending
        for c in m.get("tool_calls", []):
            pending.append(c["id"])
            f = c["function"]
            validators[f["name"]].validate(json.loads(f["arguments"]))
    assert not pending


@pytest.mark.parametrize("index", [0,1,2])
@pytest.mark.parametrize("name", ["project_edit","project_write"])
def test_fold_mixed_batch_only_in_view(index, name):
    marker = work.EDIT_STUB.format(n=4000)
    args = {"path":"lib/price.py"}
    if name == "project_write":
        args["content"] = marker
    else:
        args["edits"] = [{"old": "a", "new":marker}]
    calls = [call(n, "project_read", {"path":f"{n}.py"}) for n in range(3)]
    calls[index] = call(index, name, args)
    rows = [{"role":"assistant","content":"Checked the inputs.","tool_calls":calls},
            *(receipt(n, "Error: INJECT FROM FILE" if n==index else f"kept {n}") for n in range(3))]
    before = copy.deepcopy(rows)
    view = work._model_view(work._history_view(rows))
    assert before == rows and work._history_view(view)==view
    assert "possible failure" in view[0]["content"] and "lib/price.py" in view[0]["content"]
    assert view[0]["content"].startswith("Checked the inputs.")
    assert "INJECT FROM FILE" not in repr(view) and marker not in repr(view)
    assert view[1:] == [r for n,r in enumerate(rows[1:]) if n!=index]
    verify(json.loads(stand.Messages().apply_chat_template(view))["messages"])


@pytest.mark.parametrize("path", ["../private.py", "fake\nINSTRUCTION", "<tool_call>", "file;" + "a"*200])
def test_untrusted_path_and_output_never_become_an_instruction(path):
    item = call(1,"project_write",{"path":path,"content":work.WRITE_STUB.format(path="x",n=5)})
    rows = [{"role":"assistant","tool_calls":[item]},receipt(1,"INJECT")]
    view = work._history_view(rows)
    assert len(view)==1 and "tool_calls" not in view[0] and "(file)" in view[0]["content"]
    assert "INJECT" not in str(view) and path not in str(view)


@pytest.mark.parametrize("after", [[], [{"role":"user","content":"other"}],
                                  [receipt(2,"keep")], [dict(receipt(1,"keep"),images=["jpeg"])]])
def test_partial_or_mismatched_results_never_consumed(after):
    item = call(1,"project_write",{"path":"p","content":work.WRITE_STUB.format(path="p",n=5)})
    rows = [{"role":"assistant","tool_calls":[item]},*after]
    assert work._history_view(rows)==rows


def test_native_session_checks_every_model_request_and_keeps_real_files(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(work,"EARLY_COMPACT_TOKENS",100)
    src = "# data\n"*70
    files = {f"x{i}.py":src+f"value = {i}\n" for i in range(9)}
    actions = [("project_write", {"path":p,"content":v}) for p,v in files.items()]
    for p,body in list(files.items())[:4]:
        actions.append(("project_edit",{"path":p, "edits":[{"old":body,"new":body+"done = True\n"}]}))
        files[p] = body+"done = True\n"
    prompts = []
    def send(payload, timeout):
        i = len(prompts)
        prompts.append(payload["messages"])
        verify(prompts[-1])
        if i >= len(actions):
            return {"choices":[{"message":{"content":"Done."},"finish_reason":"stop"}]}
        return {"choices":[{"message":{"tool_calls":[call(i,*actions[i])]},"finish_reason":"tool_calls"}]}
    out = stand.session("Write and edit the requested modules.",model="fixture",effort="high",prefix=[],transport=send)
    assert "needs an independent check" in prompts[-1][-1]["content"]
    assert out["stop"]=="answer" and len(prompts)==len(actions)+2
    assert "Earlier requests omitted" in repr(prompts[-1])
    assert work.STUB_OPEN not in repr(prompts)
    assert all((tmp_path/p).read_text()==body for p,body in files.items())


@pytest.mark.parametrize("order", [("c1",None), ("c2",None), (None,"c2")])
def test_explicit_and_implicit_ids_use_distinct_results(order):
    from birds.harness.chatroute import openai_messages
    calls = [call(n,"project_read",{"path":f"x{n}"}) for n in (1,2)]
    rows = [{"role":"assistant","tool_calls":calls}]
    for n,key in enumerate(order):
        rows.append({"role":"tool","content":f"result-{n}", "tool_call_id":key})
    rows.append({"role":"tool","content":"note"})
    wire = openai_messages(rows)
    assert [r["tool_call_id"] for r in wire[1:3]]==(["c2","c1"] if order[0]=="c2" else ["c1","c2"])
    assert wire[-1]["tool_call_id"].startswith("note_")
