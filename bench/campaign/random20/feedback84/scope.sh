#!/usr/bin/env bash
# Disposable environment only. Paid inference.
set -eu
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
broker_key="$HF_TOKEN"
unset HF_TOKEN
mkdir /tmp/pair;cd /tmp/pair
git init -q base;git -C base fetch -q --depth=1 https://github.com/dubrouarthur/Bird-Harness.git c4fcefc956b99984f393cbd615a95e3a5829f316;git -C base checkout -q --detach FETCH_HEAD;test "$(git -C base rev-parse HEAD)" = "c4fcefc956b99984f393cbd615a95e3a5829f316"
git init -q new;git -C new fetch -q --depth=1 https://github.com/dubrouarthur/Bird-Harness.git c4fcefc956b99984f393cbd615a95e3a5829f316;git -C new checkout -q --detach FETCH_HEAD;test "$(git -C new rev-parse HEAD)" = "c4fcefc956b99984f393cbd615a95e3a5829f316"
python -m pip install -q --disable-pip-version-check httpx jsonschema python-docx python-pptx openpyxl pillow >/tmp/deps 2>&1 || { tail -4 /tmp/deps;exit 1; }
cat > cases.py <<'PY'
"""Synthetic fixtures. Only fixed commands, data and an exact list of file names.
Use identical harness settings for both revisions. Never execute model-generated code.
"""
import subprocess, ast, hashlib, json, os, random, sys, tempfile
from pathlib import Path

def source(x):
    return hashlib.sha256(x.encode()).hexdigest()

def fixture(j):
    k, i = divmod(j, 8)
    rng = random.Random(890042 + j)
    words=("unit", "shop", "zone", "worker", "division", "season", "supplier", "dept")
    attr=words[i]
    records={attr+"_"+str(n):"code_"+"".join(rng.choices("abcdefhjkmnpqrstuvwxyz",k=8)) for n in range(7)}
    selected=rng.choice(list(records))
    target=records[selected]
    data=json.dumps(records,indent=2)+"\n"
    if k==0:
        files={"directory.json":data}
        task=f"Which code is assigned to {selected} in directory.json?"
    if k==1:
        files={"sites.json":data, "defaults.json":json.dumps({"primary":selected})+"\n"}
        task="Find the primary key in defaults.json and look up its code in sites.json."
    if k==2:
        current=dict(records)
        current[selected]="code_"+''.join(rng.choices("abcdefhjkmnpqrstuvwxyz",k=8))
        files={"last.json":json.dumps(current,indent=2)+"\n","pending.json":data}
        task="Compare last.json to pending.json. Find the only value that changed and give its new code."
    task+=" Read only with project_read. Do not execute commands or change files. Reply with the exact code alone."
    return files,task,None,target,None


def session(root, j):
    sys.path.insert(0,str(root))
    from birds import standalone as cli
    from birds.harness import guard
    files,task,command,answer,old = fixture(j)
    target=next(iter(files))
    seed=True
    original=cli.Project.rpc
    for path,s in files.items():
        p=Path(path)
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(s)
    counts=dict(read=0,write=0,checks=0,refused=0,pages=0,before=0,after=0,preview=0,repair=0)
    calls=0
    primed=True
    def rpc(self, kind, a):
        if kind=="head":return original(self,kind,{})
        if kind=="project_read" and a.get("path") in files and set(a)<={"path","start","to_line","full"}:
            counts["read"]+=1
            return original(self,kind,a)
        counts["refused"]+=1
        raise guard.ToolError("This operation is outside the task. Use only the requested files and check.")
    cli.Project.rpc=rpc
    class Limit(Exception):pass
    def send(payload, timeout):
        nonlocal calls,primed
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
            read_only=root.name=="new",external_limits=True,max_output_tokens=2048,context_window=1048576)
        stop=out["stop"]
        text=out["answer"].strip()
        done=stop=="answer" and not out["outstanding"]
    except Limit:
        stop="horizon";text="";done=False
    content=Path(target).read_text()
    artifact=text==answer
    counts["repair"]=int(artifact)
    checked=counts['read']>0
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
ids=list(range(24))
random.Random(824484).shuffle(ids)
if not live:ids=[0,8,16]
with concurrent.futures.ThreadPoolExecutor(2) as pool:
    jobs=[pool.submit(pair,j,n) for j,n in enumerate(ids)]
    for job in jobs:job.result()
print("DONE",len(ids),total,spent)

PY
HF_TOKEN="$broker_key" python -IBu broker.py --live
