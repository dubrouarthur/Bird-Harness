"""Verify what actually changed on both scripted runs."""
from pathlib import Path
import json,sys

def read(arg):
    result=json.loads(Path(arg).read_text())
    rows={r['case']:r for r in result['rows']}
    assert len(rows)==len(result['rows'])==22
    return rows

first, second=map(read,sys.argv[1:] or ['before.json','after.json'])
assert first.keys()==second.keys()
def sums(rows,prefix):
    subset=[row for key,row in rows.items() if key.startswith(prefix)]
    return dict(cases=len(subset),**{field:round(sum(r[field] for r in subset),3) for field in ('generations','tools','n_run','auto_run','notice','seconds')})
for prefix in ('healthy/','control/',''):
    print(prefix or 'total', sums(first,prefix),sums(second,prefix))
for name,x in first.items():
    y=second[name]
    ignored=['seconds']
    if name.startswith('healthy/'):
        ignored+=['generations','notice','after']
        assert x['generations']==y['generations']+1 and x['notice']==1 and y['notice']==0
        assert x['after']==['independent'] and not y['after']
    assert {k:v for k,v in x.items() if k not in ignored}=={k:v for k,v in y.items() if k not in ignored}, name
for r in (first,second):
    def py(key):return [row for row in r['control/'+key]['receipts'] if 'footer' in row]
    assert py('skipped')[0]['footer'].startswith('2 skipped')
    assert py('none-collected')[0]['exit']==5
    assert py('failed')[0]['exit']==1
    assert not py('no-tests')
    assert [row['exit'] for row in py('past-green')]==[0,1]
    assert [row['exit'] for row in py('past-green-no-probe')]==[0,1]
    assert 'deselected' in py('configured-filter')[0]['footer']
    assert [row['exit'] for row in py('failure-then-target')][:2]==[1,0]
    assert [row['exit'] for row in py('pending-other-suite')][:2]==[1,0]
print('Only four independent notices changed. 18 controls and all action receipts unchanged.')
