import copy
import pytest
from birds.canvas import work


def sample(n=15):
    messages = [{"role": "user", "content": "Find and verify the issue"}]
    for i in range(n):
        args = {"path": "src/color.py", "start": 10*i+1, "to_line": 10*i+10}
        call = {"id": str(i), "function": {"name": "project_read", "arguments": args}}
        messages.extend([{"role":"assistant", "tool_calls":[call]}, {"role":"tool", "tool_call_id":str(i),
                         "content":"Total lines: 500\n"+work.CLEARED}])
    return messages


def test_preserve_latest_native_pair():
    m=sample()
    before=copy.deepcopy(m)
    v=work._fold_inspections(m)
    assert m==before and v[0]==m[0] and v[-6:]==m[-6:]
    assert len(v)==8 and '12 earlier' in v[1]['content']
    assert 'color.py' not in v[1]['content']
    assert work._fold_inspections(v)==v


@pytest.mark.parametrize('kind', ['change','control','ambiguous','edited','failed','context',
       'batch','path','flag','warning','binary','argument','huge','zero','foreign','steering'])
def test_keep_boundary_pair_and_preceding_slice(kind):
    m=sample()
    row,result=m[13:15]
    call=row['tool_calls'][0]
    arg=call['function']['arguments']
    if kind=='change':call['function']['name']='project_write'
    if kind=='control':call['function']['name']='project_run'
    if kind=='ambiguous':result['tool_call_id']='mismatch'
    if kind=='edited':result['content']='Saved.'
    if kind=='failed':result['content']='exit 1\n'+work.CLEARED
    if kind=='context':row['content']='Verify baseline'
    if kind=='batch':row['tool_calls'].append(copy.deepcopy(call))
    if kind=='path':arg['path']='../unrelated'
    if kind=='flag':arg['background']=True
    if kind=='warning':result["content"]+='\nDo not discard'
    if kind=='binary':result['images']=['file']
    if kind=='argument':arg['full']=True
    if kind=='huge':arg['to_line']=601
    if kind=='zero':arg['start']=False
    if kind=='foreign':arg['path']='src/other.py'
    if kind=='steering':row['role']='user'
    v=work._fold_inspections(m)
    assert row in v and result in v
    if kind!='foreign':
        assert m[11] in v and m[12] in v


def test_do_not_drop_distinct_files():
    m=sample()
    for i,r in enumerate(m[1::2]):
        r['tool_calls'][0]['function']['arguments']['path']=f'file{i}.py'
    assert work._fold_inspections(m)==m
