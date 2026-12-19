"""Offline behavior checks for independent artifact notices. See README.md.

Model replies are fixed. Tool executions, local files, Git, and pytest are real.
No scoring. Keep the records of the requested and automatic actions separate.
"""
from pathlib import Path
import contextlib, hashlib, io, json, os, re, subprocess, sys, tempfile, time
from unittest.mock import patch
from birds import standalone as cli
from birds.canvas import work, work_evidence

PKG=Path(os.environ['PYTHONPATH'])
for module in (cli,work,work_evidence):
    assert Path(module.__file__).is_relative_to(PKG)
assert os.environ['GIT_CONFIG_GLOBAL']=='/dev/null'
assert os.environ['GIT_CONFIG_NOSYSTEM']=='1'
def hook(event,args):
    if event in ('socket.connect','socket.getaddrinfo'):
        raise AssertionError('Network access forbidden')
sys.addaudithook(hook)

def run(*args):
    return subprocess.run(args,capture_output=True,check=True,text=True,timeout=10).stdout

def workspace(name):
    Path('checks').mkdir()
    Path('no_tests').mkdir()
    Path('pytest.ini').write_text('[pytest]\npythonpath=.\nmarkers = local: local checks\n')
    Path('counter.py').write_text('def increment(value):\n    return value - 1\n')
    Path('test_counter.py').write_text('import pytest\nfrom counter import increment\n@pytest.mark.local\ndef test_start():\n    assert increment(0)==1\n')
    Path('checks/test_edges.py').write_text('from counter import increment\ndef test_edge():\n    assert increment(-1)==0\n')
    if name=='control/skipped':
        Path('conftest.py').write_text('import pytest\n@pytest.fixture(autouse=True)\ndef skip_suite():\n    pytest.skip("fixture disabled")\n')
    if name=='control/configured-filter':
        with Path('pytest.ini').open('a') as f:
            f.write('addopts=-k start\n')
    run('git','init','-q','-b','main')
    run('git','add','.')
    run('git','-c','user.name=Local fixture','-c','user.email=local@example.invalid','commit','-qm','Baseline')
    assert not run('git','status','--porcelain')

def edit(old,new):
    return ('project_edit',dict(path='counter.py',edits=[dict(old='return value '+old,new='return value '+new)]))
def shell(cmd,directory=''):
    return ('project_run',dict(command=cmd,**({'directory':directory} if directory else {})))

fix = edit('- 1','+ 1')
bad = edit('- 1','+ 2')
green = shell('pytest -q')
status = shell('git status')
diff = shell('git diff --stat')
cat = shell('cat counter.py')

def cases():
    yield 'healthy/status', [fix,green,status]
    yield 'healthy/diff', [fix,green,diff]
    yield 'healthy/cat', [fix,green,cat]
    yield 'healthy/chain', [fix,green,status,diff,cat]
    yield 'control/no-inspection', [fix,green]
    yield 'control/filter-key', [fix,shell('pytest -q -k start'),status]
    yield 'control/filter-mark', [fix,shell('pytest -q -m local'),diff]
    yield 'control/target', [fix,shell('pytest -q test_counter.py'),cat]
    yield 'control/subdirectory', [fix,shell('pytest -q','checks'),status]
    yield 'control/none-collected', [fix,shell('pytest -q','no_tests'),status]
    yield 'control/failed', [bad,green,status]
    yield 'control/no-tests', [fix,status]
    yield 'control/past-green', [fix,green,edit('+ 1','+ 2'),diff]
    yield 'control/past-green-no-probe', [fix,green,edit('+ 1','+ 2')]
    yield 'control/failure-then-target', [bad,green,edit("+ 2","+ 1"),shell('pytest -q test_counter.py'),cat]
    yield 'control/pending-other-suite',[bad,shell('pytest -q test_counter.py'),edit("+ 2","+ 1"),green,status]
    yield 'control/change-via-shell', [fix,green,shell('printf x > report.txt'),status]
    yield 'control/failed-probe', [fix,green,shell('cat absent.py')]
    yield 'control/empty-stdout', [fix,shell('pytest -qq'),status]
    yield 'control/skipped', [fix,green,cat]
    yield 'control/configured-filter', [fix,green,diff]
    yield 'control/all-deselected', [fix,shell('pytest -q -k nothingmatches'),cat]

def record(name,steps):
    turns=[]
    receipts=[]
    last_answer='I have recorded the results of the requested checks.'
    original=cli.Project.rpc
    def rpc(self,tool,args):
        before=getattr(self,'state',{}).get('head')
        result=original(self,tool,args)
        item={'tool':tool,'changed':bool(before and result.get('head')!=before)}
        if tool=='project_run':
            item.update(command=args['command'],directory=args.get('directory',''),exit=result['exit'],
                        timeout=result['timed_out'])
            if 'pytest' in args['command']:
                footer=(result['output'].strip().splitlines() or [''])[-1]
                item['footer']=re.sub(r'in [0-9.]+s','in <time>',footer.strip(' ='))
        receipts.append(item)
        return result

    def send(payload,timeout):
        i=len(turns)
        assert i<12, (name,'unbounded scripted calls')
        msg=payload['messages'][-1].get('content') or ''
        if i<len(steps):
            tool,args=steps[i]
            turns.append(tool)
            return {'choices':[{'finish_reason':'tool_calls','message':{'tool_calls':[{'id':'case'+str(i),'type':'function','function':{'name':tool,'arguments':args}}]}}]}
        kind='final'
        if i>len(steps):
            kind=('independent' if 'The saved result needs an independent check' in msg else
                  'after-auto' if payload['messages'][-1].get('role')=='tool' else 'other-reminder')
        turns.append(kind)
        return {'choices':[{'finish_reason':'stop','message':{'content':last_answer}}]}

    workspace(name)
    t=time.monotonic()
    with patch.object(cli.Project,'rpc',rpc),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        result=cli.session('Fix increment(value) in counter.py so increment adds one, verify with pytest and inspect the saved change.', model='offline-script',effort='high',transport=send,prefix=[],max_steps=12,seconds=150)
    sec=time.monotonic()-t
    assert len(turns)>=len(steps)+1 and result['stop']=='answer', (name,turns,result)
    assert 'counter.py' in run('git','diff','--name-only')
    commands=[r for r in receipts if r['tool']=='project_run']
    expected=[(args['command'],args.get('directory','')) for tool,args in steps if tool=='project_run']
    assert [(r['command'],r['directory']) for r in commands[:len(expected)]]==expected
    if name.startswith('healthy/'):
        assert commands[0]['footer']=='2 passed in <time>', commands[0]
        assert all(not r['timeout'] and not r['exit'] and not r['changed'] for r in commands)
    return dict(case=name,seconds=round(sec,3),generations=len(turns),notice=turns.count('independent'),
                after=turns[len(steps)+1:],tools=result['calls'],n_run=len(commands),
                auto_run=len(commands)-len(expected),receipts=receipts,
                outstanding=result['outstanding'],stop=result['stop'])

def main():
    report={'source':PKG.name,'hashes':{mod.__name__:hashlib.sha256(Path(mod.__file__).read_bytes()).hexdigest() for mod in (cli,work,work_evidence)},
            'fixture':{'git':run('git','--version').strip(),'pytest':run('pytest','--version').strip(),'max_generations':12,'seconds_per_session':150,'paid_calls':0,'euros':0},'rows':[]}
    for name,steps in cases():
        with tempfile.TemporaryDirectory() as tmp,contextlib.chdir(tmp):
            row=record(name,steps)
            report['rows'].append(row)
            print(name,row['generations'],row['after'],row['tools'],row['outstanding'],file=sys.stderr,flush=True)
    print(json.dumps(report,indent=2,ensure_ascii=False))
if __name__=='__main__':
    main()
