"""Diet of novel work, repeated reads and explicit delivery. Network free."""

import pytest

from birds import standalone
from birds.canvas import work_evidence as rules
from test_git_after_repair import _TEST, _COMMIT, _session


@pytest.mark.parametrize('n', [6, 7, 8, 9, 10])
@pytest.mark.parametrize('failed', [True, False])
def test_commit_after_full_review(monkeypatch,n,failed):
    review = ['git status --short','git diff --stat','git add -- fixture.py', _COMMIT]
    script = ['r1',*(f'echo inspect-{k}' for k in range(n)),_TEST,*review,'done']
    result,commands,_,_,_ = _session(monkeypatch,script,external=True,failed=failed)
    assert (_COMMIT in commands) != failed
    if not failed:
        assert commands[-4:] == review
        assert commands.count(_COMMIT) == 1
        assert not result['outstanding']


def test_read_dedup():
    mem={}
    body='1 def normalize(value):\n2     normalized = value.strip().casefold()\n3     return normalized'
    assert not rules.distinct_read(mem, '', body)
    assert not rules.distinct_read(mem, 'r1', 'unrelated')
    assert rules.distinct_read(mem,'r1',body)
    assert not rules.distinct_read(mem,'r1',body.replace('1','10'))
    assert 'normalized' not in str(mem)


@pytest.mark.parametrize("kind", ["read","run"])
@pytest.mark.parametrize("external", [False, True])
def test_new_source_breaks_up_consecutive_empty_shell_work(monkeypatch,kind,external):
    inspected=[]
    body='1 def normalize(value):\n2     normalized = value.strip().casefold()\n3     return normalized'
    def rpc(self,name,args):
        if name=='head':return {'head':'r'}
        if name=='git_receipt':return dict(head='r',status='clean',oid='a'*40,branch='main',changed=False)
        if name=='project_read':return dict(head='r',output=body)
        cmd=args['command']
        inspected.append(cmd)
        return dict(head='r',output=body if cmd=='cat src.py' else 'no', exit=0,timed_out=False)
    monkeypatch.setattr(standalone.Project,'rpc',rpc)
    commands=[('project_run', {'command':f'echo inspect-{n}'}) for n in range(12)]
    commands.insert(6,('project_read', {'path':'src.py'}) if kind=='read' else ('project_run',{'command':'cat src.py'}))
    def model(payload,timeout):
        if not commands:return {'choices':[{'message':{'content':'No changes.'}, 'finish_reason':'stop'}]}
        name,args=commands.pop(0)
        return {'choices':[{'message':{'tool_calls':[{'function':{'name':name,'arguments':args}}]},'finish_reason':'tool_calls'}]}
    standalone.session('Fix this and commit your changes.',transport=model,model='fixture',effort='high',prefix=[],external_limits=external)
    assert len(inspected)==(12+(kind=='run') if external else 8)
