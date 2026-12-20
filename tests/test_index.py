"""Preserve receipt pairing and the ordered list of native reads on the wire."""
import copy
import json

import pytest

from birds.canvas import work
from birds.harness.chatroute import openai_messages


def rows(n=11):
    items = []
    for i in range(n):
        f = {"name": "project_read", "arguments": {"path": f"src/code{i}.py"}}
        items.extend([{"role": "assistant", "tool_calls": [{"id": str(i), "function": f}]},
                      {"role": "tool", "tool_call_id": str(i), "content": f"Total lines: {i+1}\n"+work.CLEARED}])
    return items


@pytest.mark.parametrize("n", [0, 2, 10, 11, 12, 18, 19, 20, 42, 100])
def test_keep_last_and_consumed_groups(n):
    r = rows(n)
    original = copy.deepcopy(r)
    view = work._index_cleared_reads(r)
    groups = max(0,(n-3)//8)
    assert r == original and view[groups:] == r[groups*16:]
    assert len(view)==len(r)-15*groups
    assert work._index_cleared_reads(view)==view
    seen = []
    for g in openai_messages(view[:groups]):
        assert g["role"]=="assistant" and set(g)=={"content","role"}
        assert g["content"].startswith(work._READ_INDEX)
        seen += json.loads(g["content"].removeprefix(work._READ_INDEX))
    assert seen == [[f"src/code{i}.py",i+1] for i in range(groups*8)]
    assert view[-6:] == r[-6:]


@pytest.mark.parametrize("kind", [
    "warning", "error", "images", "empty", "note", "thinking", "query", "folder", "secret",
    "hidden", "directory", "foreign", "count", "bad", "duplicate", "multiple", "old", "suffix",
    "spaces", "binary", "collision", "bare", "exec", "range", "path", "long", "pair"
])
def test_no_crossing_boundaries(kind):
    r=rows()
    req,res=r[6:8]
    calls=req["tool_calls"]
    f=calls[0]["function"]
    a=f["arguments"]
    if kind=="warning":res["content"]+="\nAttention"
    if kind=="error":res["error"]=True
    if kind=="images":res["images"]=["record"]
    if kind=="empty":res["content"]=""
    if kind=="note":req["content"]="Preserve"
    if kind=="thinking":req["reasoning_content"]="Keep"
    if kind=="query":a["path"]="abc?q=2"
    if kind=="folder":a["path"]="../lib/helper"
    if kind=="secret":a["path"]="keys/.env"
    if kind=="hidden":a["path"]=".git/config"
    if kind=="directory":a["path"]="src//test.js"
    if kind=="foreign":res["tool_call_id"]="42"
    if kind=="count":res["content"]="Total lines: 0\n"+work.CLEARED
    if kind=="bad":f["arguments"]=None
    if kind=="duplicate":calls.append(calls[0])
    if kind=="multiple":calls.append({"function":{"name":"project_edit"}})
    if kind=="old":res["role"]="assistant"
    if kind=="suffix":res["content"]="blocked\n"+work.CLEARED
    if kind=="spaces":a["path"]="src/run now"
    if kind=="binary":res["content"]=b""
    if kind=="collision":res["content"]="Total lines: 10\n"+work.CLEARED+"\n"
    if kind=="bare":f["arguments"]={}
    if kind=="exec":f["name"]="project_run"
    if kind=="range":a["start"]=3
    if kind=="path":a["path"]="/root"
    if kind=="long":a["path"]="src/"+"A"*135
    if kind=="pair":req["role"]="user"
    saved = copy.deepcopy(r)
    assert work._index_cleared_reads(r)==saved and r==saved


def test_group_order_multiplicity_and_other_messages():
    r=rows(19)
    r[2]["tool_calls"][0]["function"]["arguments"]["path"]="src/code0.py"
    msg={"role":"user","content":"stop here"}
    r.insert(16,msg)
    view=work._index_cleared_reads(r)
    assert len(view)==9 and view[1]==msg
    assert json.loads(view[0]["content"].removeprefix(work._READ_INDEX))[:2]==[["src/code0.py",1],["src/code0.py",2]]
    assert view[3:]==r[-6:]
