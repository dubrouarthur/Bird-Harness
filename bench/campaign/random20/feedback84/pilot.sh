#!/usr/bin/env bash
# Requires a disposable python:3.12 environment. Inference is billable.
set -eu
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
broker_key="$HF_TOKEN"
unset HF_TOKEN
mkdir /tmp/pair;cd /tmp/pair
git init -q base;git -C base fetch -q --depth=1 https://github.com/dubrouarthur/Bird-Harness.git 760bc967be8e78c9c5bd56f413deeaed01a8a070;git -C base checkout -q --detach FETCH_HEAD;test "$(git -C base rev-parse HEAD)" = "760bc967be8e78c9c5bd56f413deeaed01a8a070"
git init -q new;git -C new fetch -q --depth=1 https://github.com/dubrouarthur/Bird-Harness.git 3249384361806a6a87c0e90740b4457fdc1b084c;git -C new checkout -q --detach FETCH_HEAD;test "$(git -C new rev-parse HEAD)" = "3249384361806a6a87c0e90740b4457fdc1b084c"
python -m pip install -q --disable-pip-version-check httpx jsonschema python-docx python-pptx openpyxl pillow >/tmp/deps 2>&1 || { tail -4 /tmp/deps;exit 1; }
cat > cases.py <<'PY'
"""Synthetic fixtures. Only fixed commands, data and an exact list of file names.
Use identical harness settings for both revisions. Never execute model-generated code.
"""
import ast, hashlib, json, os, random, sys, tempfile
from pathlib import Path

def source(x):
    return hashlib.sha256(x.encode()).hexdigest()

def fixture(j):
    k, i = divmod(j, 12)
    rng = random.Random(845901+i+100*k)
    files = {}
    if k==0:
        topic = ("catalog","tax","inventory","returns","categories","shipping",
                 "capacity","refunds","tenants","hours","coverage","tickets")[i]
        key = rng.choice("abcdefgh")
        value = "REF_"+"".join(rng.choices("ABCDEFGHJKLMNPQRSTUVWXYZ", k=10))
        n = (29+i if i%2==0 else 210+i*14)
        for file in ("lib/dictionary.py","tools/defaults.py"):
            files[file] = "".join(f"{topic}_{x} = {x} # original catalog entry\n" for x in range(n))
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
        return files, goal, command, value, None
    if k==1:
        labels=["service_"+c for c in "abcdefgh"]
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
    name=("score","duration","quantity","distance","load","height","age","credits","offset","temperature","floor","density")[i]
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


def session(root, j):
    sys.path.insert(0,str(root))
    from birds import standalone as cli
    from birds.harness import guard
    files,task,command,answer,old = fixture(j)
    target=next(iter(files))
    seed=j<12
    original=cli.Project.rpc
    scratch=Path.cwd()
    for path,s in files.items():
        p=Path(path)
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(s)
    counts=dict(read=0,write=0,checks=0,refused=0,pages=0,before=0,after=0,preview=0,repair=0)
    tested=None
    changed=False
    calls=0
    primed=False
    def rpc(self, kind, a):
        nonlocal tested,changed
        if kind=="head":return original(self,kind,{})
        if kind=="project_run" and a.get("command")==command and not a.get("directory") and set(a)<={"command","timeout_s","directory"}:
            if seed and calls==0:
                response=original(self,kind,{"command":command})
                assert (answer in response['output'])==(j%2==0)
                return response
            if not seed:
                text=Path(target).read_text()
                ok=grade(j,text,answer)
                counts["checks"]+=1
                if ok:
                    counts["after"]+=1
                    tested=source(text)
                elif not changed and text==files[target]:counts["before"]+=1
                return {"head":original(self,"head",{})["head"],"exit":int(not ok),"timed_out":False,
                        "output":("3 passed in 0.01s" if ok else "FAILED check_policy - criteria not met\n1 failed in 0.01s")}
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
        if seed and not primed:
            primed=True
            return {"choices":[{"finish_reason":"tool_calls","message":{"tool_calls":[{"id":"initial","type":"function",
                     "function":{"name":"project_run","arguments":{"command":command}}}]}}]}
        if calls>=(6 if seed else 10):raise Limit()
        entries=payload["messages"]
        if any("Partial search sample by file" in str(m.get("content")) for m in entries):counts["preview"]=1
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
    content=Path(target).read_text()
    artifact=(text==answer) if seed else grade(j,content,answer)
    counts["repair"]=int(artifact)
    checked=seed or (source(content)==tested and (j<24 or counts["before"]>0))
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
        assert total<630 and spent<400000000 and not stop.is_set()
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
        for b in (('base','new') if j%2==0 else ('new','base')):
            case(n,b)
    except Exception:
        stop.set()
        raise
ids=list(range(36))
random.Random(825383).shuffle(ids)
if not live:ids=[0,1,7,10,12,24]
with concurrent.futures.ThreadPoolExecutor(2) as pool:
    jobs=[pool.submit(pair,j,n) for j,n in enumerate(ids)]
    for job in jobs:job.result()
print("DONE",len(ids),total,spent)

PY
HF_TOKEN="$broker_key" python -IBu broker.py --live
