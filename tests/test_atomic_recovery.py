import json

import pytest

from birds import standalone as cli
from birds.canvas import work

def call(tool, **kw):
    return {"function":{"name":tool,"arguments":kw}}
CANARY="DO_NOT_FORWARD_541329"
SPOOF=call('project_write',path=CANARY,content=CANARY)
EDIT=[SPOOF,call("project_edit",path="file.py",edits=[{"old":"","new":CANARY}])]
OVER=[SPOOF]+[call("project_read",path="file.py",start=n) for n in range(1,4)]
READ=[SPOOF,call("project_read",path="file.py",start=1,offset=CANARY)]
BAD=[SPOOF,call("project_run",command=1)]
FIRST=[call("project_read",path="file.py")]
FIX=[call("project_write",path="file.py",content="r2")]
TEST="pytest -q"
COMMIT="git commit -m repair -- file.py"
END=[FIX,[call("project_run",command=TEST)],[call("project_run",command=COMMIT)],None,None]

def replay(script, after=False, *, external=True, contract=True, ask=False, max_steps=40):
    requests, actions, commits = [],[],[]
    head=committed="r0"
    def rpc(self, kind, args):
        nonlocal head,committed
        assert CANARY not in json.dumps(args)
        if kind=="head":return {"head":head}
        if kind=="git_receipt":
            return {"head":head,"status":"clean" if head==committed else "dirty",
                    "oid":("1" if committed=="r0" else "2")*40,"branch":"main","changed":committed!="r0"}
        if kind=="project_write":
            assert args["path"]=="file.py" and args["content"]=="r2"
            head="r2"
            actions.append("write")
            return {"head":head,"output":"Saved."}
        if kind=="project_read":
            actions.append("read")
            return {"head":head,"output":"1: r0"}
        assert kind=="project_run"
        cmd=args["command"]
        assert cmd in (TEST,COMMIT)
        actions.append(cmd)
        if cmd==COMMIT:
            assert script[len(requests)-1]==END[2]
            committed=head
            commits.append(head)
        return {"head":head,"exit":0,"timed_out":False,"output":"1 passed in 0.02s" if cmd==TEST else "Committed."}
    def send(payload, timeout):
        assert CANARY not in json.dumps(payload)
        n=len(requests)
        assert n<len(script), (actions, commits,payload["messages"][-2:])
        requests.append(payload)
        calls=script[n]
        if calls is None:
            return {"choices":[{"message":{"content":"Done."},"finish_reason":"stop"}]}
        return {"choices":[{"message":{"tool_calls":calls},"finish_reason":"tool_calls"}]}
    function=work.Loop.run
    def wrap(self,*a,**kw):
        if ask:self.policy.ask_runs=True
        return function(self,*a,**kw)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(cli.Project,'rpc',rpc)
        mp.setattr(work.Loop,'run',wrap)
        result=cli.session("Fix it and commit your changes." if contract else "Read this file.",
                           transport=send,model="fixture",prefix=[],effort="high",external_limits=external,max_steps=max_steps)
    assert CANARY not in json.dumps(result)
    return result['stop'],len(requests),actions,commits

def test_recovery():
    for name,pair in (("edit+overflow",[EDIT,OVER]),("read+read",[READ,READ]),("edit+edit",[EDIT,EDIT])):
        for external in (True,False):
            scripted=[FIRST,*pair,*END]
            old=replay(scripted, external=external)
            new=replay(scripted, True, external=external)
            print(name,external,old,new)
            assert old==new
            assert new==("answer",8,["read","write",TEST,COMMIT],["r2"])
    for label,bad,kw in [
             ("third malformed",[EDIT,OVER,READ],{}),("wrong schema",[EDIT,BAD],{}),
             ("no commit intent",[EDIT,OVER],{"contract":False}),
             ("ask required",[EDIT,OVER],{"ask":True}),
             ("one per run",[READ,READ,FIRST,EDIT,OVER],{}),
             ("step cap",[EDIT,OVER,None],{"external":False,"max_steps":3})]:
        value=replay([FIRST,*bad], True, **kw)
        print(label,value)
        assert value[0]==("budget" if label=="step cap" else "empty_output")
        assert not value[-1] and set(value[2])=={"read"}

    for external in (True,False):
        pre=[FIRST,FIX,END[1],READ,READ,END[2],None,None]
        old=replay(pre,external=external)
        new=replay(pre,True,external=external)
        print("precommit",external,old,new)
        assert old==new
        assert new==("answer",8,["read","write",TEST,COMMIT],["r2"])
