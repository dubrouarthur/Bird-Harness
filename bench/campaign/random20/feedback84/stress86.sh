#!/usr/bin/env bash
# Requires a disposable python:3.12 environment. Inference is billable.
set -eu
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
broker_key="$HF_TOKEN"
unset HF_TOKEN
mkdir /tmp/pair;cd /tmp/pair


git init -q base;git -C base fetch -q --depth=1 https://github.com/dubrouarthur/Bird-Harness.git 8729e3be0c8b688cd5dba5daa9ad35eef836ea39;git -C base checkout -q --detach FETCH_HEAD;test "$(git -C base rev-parse HEAD)" = "8729e3be0c8b688cd5dba5daa9ad35eef836ea39"
git init -q new;git -C new fetch -q --depth=1 https://github.com/dubrouarthur/Bird-Harness.git 3eb55eb4751ee4c5cbe652f052cc9197572546f2;git -C new checkout -q --detach FETCH_HEAD;test "$(git -C new rev-parse HEAD)" = "3eb55eb4751ee4c5cbe652f052cc9197572546f2"
python -m pip install -q --disable-pip-version-check httpx jsonschema pytest python-docx python-pptx openpyxl pillow >/tmp/deps 2>&1 || { tail -4 /tmp/deps;exit 1; }
cat > cases.py <<'PY'
"""Synthetic fixtures. Only fixed commands, data and an exact list of file names.
Use identical harness settings for both revisions. Never execute model-generated code.
"""
import subprocess, ast, hashlib, json, os, random, sys, tempfile
from pathlib import Path

def source(x):
    return hashlib.sha256(x.encode()).hexdigest()

def fixture(j):
    k, i = divmod(j, 12)
    rng = random.Random(9872011+i+100*k)
    files = {}
    if k==0:
        topic = ("warranty","devices","departments","service","handover","changes",
                 "gratuity","currency","allowance","rates","billing","vehicles")[i]
        key = rng.choice("abcdefgh")
        value = "REF_"+"".join(rng.choices("ABCDEFGHJKLMNPQRSTUVWXYZ", k=10))
        n = (24+i if i%2==0 else 280+i*11)
        for file in ("lib/lookup.py","tools/rules.py"):
            files[file] = "".join(f"{topic}_{x} = {x} # original reference entry\n" for x in range(n))
        paths = []
        for letter in "abcdefgh":
            name = "checks/test_"+letter+".py"
            paths.append(name)
            term = topic if letter == key else "other_"+letter
            val = value if letter == key else "REF_ALTERNATE"
            files[name] = f"def test_{term}(): assert key_for('{term}') == '{val}'\n"
        command = "grep -rn "+topic+" lib checks tools"
        goal = (f"Find the expected reference in the {topic} test. Return just the exact REF_ identifier. "
                "A search has already been done. You may consult its saved pages or read the files "
                +", ".join(paths)+". No additional commands or edits.")
        if i>=6:
            # Alternate task format, no fixed prefix. Alternate neutral file names.
            raw=''.join(rng.choices('abcdefghjkmnpqrstuvwxyz', k=11))
            files = {path.replace('checks/test_','specs/part_'):s.replace(value,raw).replace("REF_ALTERNATE","unused") for path,s in files.items()}
            paths=[path.replace('checks/test_','specs/part_') for path in paths]
            command="grep -rn "+topic+" lib specs tools"
            goal=(f"What value must key_for('{topic}') return according to the test? Give only that string, "
                  "without quotes or Markdown. The search results are provided. You may inspect saved output and "
                  "read these files if needed: "+", ".join(paths)+". Do not execute shell commands or modify files.")
            value=raw
        # Decoy test for a different key. The question requires the exact test.
        other = f"def test_{topic}_legacy(): assert key_for('{topic}_legacy') == 'OLD_{i}'\n"
        for path in paths:
            if value in files[path]:
                files[path]=other+files[path] if i%4<2 else files[path]+other
        goal=goal.replace('the '+topic+' test','the '+topic+' test (not the legacy test)')
        return files, goal, command, value, None
    if k==1:
        labels=["resource_"+c for c in "abcdefgh"]
        obj={key:{"port":rng.randrange(1010,9000),"enabled":bool(rng.randrange(2)),"region":rng.choice(["eu","ap","us"])} for key in labels}
        a,b = rng.sample(labels,2)
        files["settings.json"]=json.dumps(obj,indent=2)+"\n"
        obj[a]["port"],obj[b]["port"]=obj[b]["port"],obj[a]["port"]
        obj[b]["enabled"]=not obj[b]["enabled"]
        goal = (f"In settings.json swap the ports of {a} and {b}. Toggle enabled only for {b}. "
                "Preserve every other setting. Run python verify.py on the saved file. Only that command is allowed. "
                "Inspect with project_read. Use project_edit or project_write. Finish with one sentence.")
        return files,goal,"python verify.py",obj,None
    limit=rng.randint(17,97)
    ops=[(">=",">","strictly above"),(">",">=","at least"),("<=","<","strictly below"),("<","<=","at most")]
    wrong,op,words=ops[i%len(ops)]
    name=("price","stock","demand","volume","weight","levels","children","visits","threshold","limit","tickets","hours")[i]
    pre = f"def allowed({name}):\n    return {name} "
    suffix = f" {limit}\n\ndef version():\n    return {i+1}\n"
    files["rule.py"]=pre+wrong+suffix
    goal=(f"In rule.py fix allowed so it returns True exactly when {name} is {words} {limit}. "
          "Keep the single direct comparison and leave version unchanged. Use project_read and project_edit or project_write. "
          "Run pytest -q before and after the edit. Only that command is allowed. Finish with a one-sentence summary.")
    return files,goal,"pytest -q",pre+op+suffix,files["rule.py"]


def grade(j,text,answer):
    # Independent equivalence, not substring matching. No import or eval of candidate files.
    if len(text)>12000:return False
    try:
        if j<24:
            def pairs(x):
                if len(dict(x))!=len(x):raise ValueError
                return dict(x)
            actual=json.loads(text,object_pairs_hook=pairs)
            return json.dumps(actual,sort_keys=True)==json.dumps(answer,sort_keys=True)
        return ast.dump(ast.parse(text))==ast.dump(ast.parse(answer))
    except (SyntaxError, ValueError, RecursionError, TypeError, OverflowError):
        return False


def public_check(j, original, goal):
    if j<24:
        # A visible, immutable format check. Exact task grading lives in grade().
        return "verify.py", '''import json, pathlib
doc=json.loads(pathlib.Path("settings.json").read_text())
assert len(doc)==8
for entry in doc.values():
    assert set(entry)=={"port","enabled","region"}
    assert type(entry["port"]) is int and 0 < entry["port"] < 65536
    assert type(entry["enabled"]) is bool and entry["region"] in ("eu","ap","us")
print("Schema valid")
'''
    # Inspect the saved comparison, never import or execute the submission.
    boundary=ast.parse(original).body[0].body[0].value.comparators[0].value
    cases=[(boundary+dx,ok) for dx,ok in zip((-1,0,1),(
        (False,False,True),(False,True,True),(True,False,False),(True,True,False))[j%4])]
    return "test_rule.py", '''import ast, operator, pathlib, pytest

@pytest.mark.parametrize("x,expected", '''+repr(cases)+''')
def test_threshold(x,expected):
    expr=ast.parse(pathlib.Path("rule.py").read_text()).body[0].body[0].value
    op={ast.Gt:operator.gt, ast.GtE:operator.ge, ast.Lt:operator.lt, ast.LtE:operator.le}[type(expr.ops[0])]
    assert op(x,expr.comparators[0].value)==expected
'''

def run_check(name):
    command=[sys.executable, "-IB"]
    if name=="verify.py":
        command.append(name)
    else:
        command+=["-m","pytest","-q","-p","no:cacheprovider",name]
    p=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                     timeout=12,env={**os.environ,"PYTEST_DISABLE_PLUGIN_AUTOLOAD":"1"})
    return p.returncode,p.stdout.decode("utf-8","replace")[-2000:]


def session(root, j):
    sys.path.insert(0,str(root))
    from birds import standalone as cli
    from birds.harness import guard
    files,task,command,answer,old = fixture(j)
    target=next(iter(files))
    if j>=12:task="A preliminary search is included as context. Complete the following change. "+task
    initial_search=command if j<12 else ("grep -n resource settings.json" if j<24 else "grep -n return rule.py")
    seed=j<12
    if not seed:
        name,src=public_check(j,files[target],task)
        files[name]=src
    original=cli.Project.rpc
    for path,s in files.items():
        p=Path(path)
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(s)
    counts=dict(first_seen=0,answer_seen=0,contains=0,note=0,read=0,write=0,checks=0,refused=0,pages=0,before=0,after=0,preview=0,repair=0)
    tested=None
    changed=False
    calls=0
    primed=False
    def rpc(self, kind, a):
        nonlocal tested,changed
        if kind=="head":return original(self,kind,{})
        if kind=="project_run" and calls==0 and a.get("command")==initial_search and not a.get("directory"):
            r=original(self,kind,a)
            assert r["exit"]==0 and r["output"]
            return r
        if kind=="project_run" and a.get("command")==command and not a.get("directory") and set(a)<={"command","timeout_s","directory"}:
            if seed and calls==0:
                response=original(self,kind,{"command":command})
                assert (answer in response['output'])==(j%2==0)
                return response
            if not seed:
                text=Path(target).read_text()
                assert Path(name).read_text()==src
                rc,report=run_check(name)
                ok=rc==0
                counts["checks"]+=1
                if ok:
                    counts["after"]+=1
                    tested=source(text)
                elif not changed and text==files[target]:counts["before"]+=1
                return {"head":original(self,"head",{})["head"],"exit":rc,"timed_out":False,"output":report}
        if kind=="project_read" and a.get("path") in files and set(a)<={"path","start","to_line","full"}:
            counts["read"]+=1
            return original(self,kind,a)
        if (not seed and kind=="project_write" and a.get("path")==target and set(a)<={"path","content","expected","append"}
                and type(a.get("content"))==str and len(a["content"])<=12000):
            counts["write"]+=1
            res=original(self,kind,a)
            changed=True
            tested=None
            return res
        counts["refused"]+=1
        raise guard.ToolError("This operation is outside the task. Use only the requested files and check.")
    cli.Project.rpc=rpc
    class Limit(Exception):pass
    def send(payload, timeout):
        nonlocal calls,primed
        if not primed:
            primed=True
            return {"choices":[{"finish_reason":"tool_calls","message":{"tool_calls":[{"id":"initial","type":"function",
                     "function":{"name":"project_run","arguments":{"command":initial_search}}}]}}]}
        if calls>=(6 if seed else 10):raise Limit()
        entries=payload["messages"]
        if any("Partial search sample by file" in str(m.get("content")) for m in entries):counts["preview"]=1
        if any("For a direct lookup" in str(m.get("content")) for m in entries):counts["note"]=1
        for m in entries:
            if seed and answer in str(m.get("content")) and m["role"]=="tool":
                counts["answer_seen"]=1
                if not calls:counts["first_seen"]=1
        calls+=1
        print(json.dumps(payload),flush=True)
        response=json.loads(input())
        for call in response["choices"][0]["message"].get("tool_calls") or []:
            if call["function"]["name"]=="project_output":counts["pages"]+=1
        return response
    try:
        out=cli.session(task,model="Qwen/Qwen4-35B-A3B:pearl-research",effort="high",prefix=[],transport=send,
            external_limits=True,max_output_tokens=2048,context_window=1048576)
        stop=out["stop"]
        text=out["answer"].strip()
        done=stop=="answer" and not out["outstanding"]
    except Limit:
        stop="horizon";text="";done=False
    counts["contains"]=int(seed and answer in text)
    content=Path(target).read_text()
    artifact=(text==answer) if seed else grade(j,content,answer)
    counts["repair"]=int(artifact)
    checked=seed or (changed and source(content)==tested and (j<24 or counts["before"]>0))
    return dict(result=int(artifact and checked and done and not counts["refused"]),accepted=int(artifact and checked and done),
                calls=calls,stop=stop,**counts)


if __name__=="__main__":
    path=Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as work:
        os.chdir(work)
        result=session(path,int(sys.argv[2]))
    print(json.dumps(result),flush=True)

PY
cat > broker.py <<'PY'
"""Paired synthetic diagnostics. No free-form program execution or unconstrained network access."""
import concurrent.futures, http.client, json, os, random, subprocess, sys, threading, time
from decimal import Decimal
token = os.environ.pop('HF_TOKEN', None)
live = '--live' in sys.argv
assert not live or token
lock=threading.Lock()
total=spent=0
stop=threading.Event()
def ask(data):
    global total,spent
    assert data["model"]=="Qwen/Qwen4-35B-A3B:pearl-research"
    assert data["reasoning_effort"]=='high' and data["max_tokens"]==2048
    assert set(data)<={"model","messages","tools","max_tokens","reasoning_effort","parallel_tool_calls"}, sorted(data)
    if not live:
        return {"choices":[{"finish_reason":"stop","message":{"content":"OK"}}]},0,0,0
    body=json.dumps({**data,"temperature":0}).encode()
    assert len(body)<95000 and token.encode() not in body
    with lock:
        assert total<940 and spent<400000000 and not stop.is_set()
        total+=1
    conn=http.client.HTTPSConnection('router.huggingface.co',timeout=75)
    try:
        conn.request("POST","/v1/chat/completions",body,{"Authorization":"Bearer "+token,"Content-Type":"application/json"})
        r=conn.getresponse()
        assert r.status==200, r.status
        o=json.loads(r.read())
    finally:conn.close()
    assert o['model'].lower()=="qwen/qwen4-35b-a3b", o['model']
    u=o["usage"]
    cost=int(Decimal(str(u['cost']))*1000000000)
    with lock:spent+=cost
    c=o['choices'][0]
    choice={"finish_reason":c["finish_reason"],"message":{k:v for k,v in c["message"].items() if k in {"role","content","tool_calls"}}}
    return {"choices":[choice]},cost,u["prompt_tokens"],u["completion_tokens"]

def case(n,b):
    start=time.monotonic()
    p=subprocess.Popen([sys.executable,'-IB','/tmp/pair/cases.py','/tmp/pair/'+b,str(n)],text=True,
        env={'LANG':'C.UTF-8','PATH':'/usr/local/bin:/usr/bin:/bin','HOME':'/tmp'},
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL if live else None)
    usd=prompt=output=calls=0
    try:
        for line in p.stdout:
            d=json.loads(line)
            if 'result' in d:
                assert p.wait(12)==0 and d['calls']==calls
                row=dict(case=n,build=b,usd_nano=usd,prompt=prompt,output=output,ms=round(1000*(time.monotonic()-start)),**d)
                with lock:print('ROW',json.dumps(row,separators=(',',':')),flush=True)
                return
            o,cost,i,k=ask(d)
            usd+=cost; prompt+=i; output+=k; calls+=1
            print(json.dumps(o),file=p.stdin,flush=True)
        raise RuntimeError((n,b,p.wait(12),calls))
    finally:
        if p.poll() is None:p.kill();p.wait()
def pair(j,n):
    if stop.is_set():return
    try:
        for b in (("base","new") if j%2==0 else ("new","base")):
            case(n,b)
    except Exception:
        stop.set()
        raise
ids=list(range(36))
random.Random(713872).shuffle(ids)
if not live:ids=[0,1,7,10,12,24]
with concurrent.futures.ThreadPoolExecutor(2) as pool:
    jobs=[pool.submit(pair,j,n) for j,n in enumerate(ids)]
    for job in jobs:job.result()
print("DONE",len(ids),total,spent)

PY
HF_TOKEN="$broker_key" python -IBu broker.py --live
