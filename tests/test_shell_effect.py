"""One real shell edit can restore progress, but a metadata change cannot."""
import pytest

from birds import standalone


@pytest.mark.parametrize('status,code,oid,revision,allowed', [
    ('dirty',0,'a','end',True),
    ('clean',0,'a','end',False),
    ('unknown',0,'a','end',False),
    ('dirty',1,'a','end',False),
    ('dirty',0,'b','end',False),
    ('dirty',0,'a','other',False),
])
def test_probe_is_post_execution_only(monkeypatch, status, code, oid, revision, allowed):
    ran = []
    calls = [f'look {i}' for i in range(7)] + ['change', 'python3 -m unittest -q test_price']
    def rpc(self, name, args):
        head = 'end' if 'change' in ran else 'start'
        if name == 'head':
            return dict(head=head)
        if name == 'git_receipt':
            if head == 'start':
                return dict(head=head,status='clean',oid='a'*40,branch='main')
            return dict(head=revision,status=status,oid=oid*40,branch='main',changed=oid!='a')
        assert name == 'project_run'
        cmd = args['command']
        ran.append(cmd)
        if cmd == 'change':
            return dict(head='end',output='',exit=code,timed_out=False)
        return dict(head=head,output='short',exit=0,timed_out=False)
    plan=iter(calls)
    def model(payload, timeout):
        command=next(plan,None)
        if command is None:
            return dict(choices=[dict(message=dict(content='Test finished.'),finish_reason='stop')])
        call=dict(type='function',function=dict(name='project_run',arguments=dict(command=command)))
        return dict(choices=[dict(message=dict(tool_calls=[call]),finish_reason='tool_calls')])
    monkeypatch.setattr(standalone.Project,'rpc',rpc)
    standalone.session('Fix this and commit your changes.',transport=model,model='fixture',prefix=[],
                       effort='high',external_limits=True)
    assert ran == (calls if allowed else calls[:-1])
