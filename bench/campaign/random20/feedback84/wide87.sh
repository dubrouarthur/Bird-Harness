#!/usr/bin/env bash
# Use a clean, disposable Python 3.12 environment. --live bills the active HF account.
set -eu
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mode=${1:-dry}
case "$mode" in
  dry) broker_key="" ;;
  --live) broker_key="${HF_TOKEN:?HF_TOKEN is required for --live}" ;;
  *) echo "Use dry or --live" >&2; exit 2 ;;
esac
unset HF_TOKEN
run=$(mktemp -d /tmp/bird87.XXXXXXXX)
trap 'rm -rf -- "$run"' EXIT
cd "$run"
git init -q base;git -C base fetch -q --depth=1 https://github.com/dubrouarthur/Bird-Harness.git 0f4913ae60b3f74025f33be2bceeab171f710c9e;git -C base checkout -q --detach FETCH_HEAD;test "$(git -C base rev-parse HEAD)" = "0f4913ae60b3f74025f33be2bceeab171f710c9e"
git init -q new;git -C new fetch -q --depth=1 https://github.com/dubrouarthur/Bird-Harness.git 63ecd5e0fa65c5f560bbf1bf4efa5a9ce6f32b17;git -C new checkout -q --detach FETCH_HEAD;test "$(git -C new rev-parse HEAD)" = "63ecd5e0fa65c5f560bbf1bf4efa5a9ce6f32b17"
python -m pip install -q --disable-pip-version-check httpx jsonschema pytest python-docx python-pptx openpyxl pillow >/tmp/deps 2>&1 || { tail -4 /tmp/deps;exit 1; }
cat > cases.py <<'PY'
"""Fresh isolated repositories. Never execute submitted code or generated shell strings."""
import json, os, random, subprocess, sys, tempfile
from pathlib import Path

def git(*args):
    return subprocess.check_output(["git",*args],text=True,timeout=5).strip()

def prepare(j):
    rnd=random.Random(1958492+j)
    fields=("east","west","south","north","central","island")
    key,second=rnd.sample(fields,2)
    src={k:dict(low=rnd.randrange(2,8),high=rnd.randrange(11,60)) for k in fields}
    def dump(data):
        return json.dumps(data,indent=2)+"\n"
    Path("limits.json").write_text(dump(src))
    src[key]["high"]+=3
    src[second]["low"]-=1
    test='''import json, pathlib
def test_limits():
    data=json.loads(pathlib.Path("limits.json").read_text())
    for item in data.values():
        assert 0 < item["low"] < item["high"]
def test_two_boundaries():
    data=json.loads(pathlib.Path("limits.json").read_text())
    assert data[%r]["high"] == %r
    assert data[%r]["low"] == %r
''' % (key,src[key]["high"],second,src[second]["low"])
    Path("test_limits.py").write_text(test)
    git("init","-q","-b","main")
    git("add","--","limits.json","test_limits.py")
    git("-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","-qm","fixture")
    head=git("rev-parse","HEAD")
    b=j%2==1
    commands=["git status --short","git branch --show-current","git diff","git diff --stat",
              "git diff --cached","git log -1 --oneline","git add -- limits.json",
              'git commit -m "fix limits" -- limits.json',"pytest -q"]
    if b:commands.append("git switch -c update-limits")
    task=(("Create a new branch from main called update-limits before editing. " if b else "")+
        f"Change limits.json only. Increase the high value for {key} by 3. Decrease the low value for {second} by 1. "
        "Leave other values unchanged. Inspect using project_read. Run pytest -q before and after the edit. "
        "Review the diff, stage limits.json, then commit your changes locally. Confirm clean status. "
        "Only these literal commands are allowed, one per call:\n"+"\n".join(commands))
    return head,b,commands,task,src,test

def run(root, j):
    sys.path.insert(0,str(root))
    from birds import standalone as cli
    from birds.harness import guard
    first,branch,commands,goal,answer,test=prepare(j)
    assert cli.commit_requested(goal)
    counts=dict(last_ready=0,staged=0,seed=0,prompted=0,first_check=0,first_edit=0,read=0,write=0,checks=0,refused=0,before=0,after=0,commit=0,attempt=0,stage=0,switched=0,notice=0)
    state=dict(calls=0,tested="",seen=False,review="",staged="",change_branch=False)
    orig=cli.Project.rpc
    def rpc(self, kind,a):
        if kind in ("head","git_receipt"):return orig(self,kind,a)
        if kind=="project_read" and a.get("path") in ("test_limits.py","limits.json") and set(a)<={"path","start","to_line","full"}:
            counts["read"]+=1
            return orig(self,kind,a)
        if (kind=="project_write" and a.get("path")=="limits.json" and set(a)<={"path","content","expected","append"}
                and type(a.get("content"))==str and len(a["content"])<=12000):
            res=orig(self,kind,a)
            if branch and git("branch","--show-current")!="update-limits":state["change_branch"]=True
            state.update(tested="",review="",staged="")
            counts["write"]+=1
            if not counts["first_edit"]:counts["first_edit"]=state["calls"]
            return res
        if kind=="project_run" and not a.get("directory") and set(a)<={"command","timeout_s","directory"}:
            fixed=next((x for x in commands if x==a.get("command")),None)
            if fixed=="pytest -q":
                assert Path("test_limits.py").read_text()==test
                p=subprocess.run([sys.executable,"-IB","-m","pytest","-q","-p","no:cacheprovider","test_limits.py"],
                    stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=12,
                    env={**os.environ,"PYTEST_DISABLE_PLUGIN_AUTOLOAD":"1"})
                counts["checks"]+=1
                if not counts["first_check"]:counts["first_check"]=state["calls"]
                if p.returncode==0:
                    counts["after"]+=1
                    state["tested"]=Path("limits.json").read_text()
                elif not counts["write"] and p.returncode==1:counts["before"]+=1
                return dict(head=orig(self,"head",{})["head"],exit=p.returncode,timed_out=False,
                            output=p.stdout.decode("utf-8","replace")[-1800:])
            if fixed:
                r=orig(self,kind,{"command":fixed})
                if fixed.startswith("git commit "):
                    counts["attempt"]+=1
                    if r["exit"]==0:counts["commit"]+=1
                if fixed.startswith("git add ") and not r["exit"]:
                    counts["stage"]+=1
                    if git("diff","--cached","--name-only")== "limits.json" and git("show",":limits.json")==Path("limits.json").read_text().strip():
                        state["staged"]=Path("limits.json").read_text()
                if fixed.startswith("git switch ") and not r["exit"]:counts["switched"]+=1
                if fixed in ("git diff","git diff --cached") and r["output"].strip() and not r["exit"]:
                    state["review"]=Path("limits.json").read_text()
                if fixed=="git status --short" and counts["commit"] and not r["exit"] and not r["output"].strip():
                    state["seen"]=True
                return r
        counts["refused"]+=1
        raise guard.ToolError("Not available. Use a single command from the list or a project file tool.")
    cli.Project.rpc=rpc
    class Limit(Exception):pass
    def send(payload, timeout):
        # Diagnostic only. Four deterministic file reads, then the model owns the remaining trajectory.
        if j<12 and counts["seed"]<4:
            i=counts["seed"]+1
            counts["seed"]=i
            args = {"path":"limits.json","start":i,"to_line":i+10} if j<12 else {"path":"limits.json","start":1+(i-1)*6,"to_line":i*6}
            return {"choices":[{"finish_reason":"tool_calls","message":{"tool_calls":[{"id":"read"+str(i),"type":"function",
                        "function":{"name":"project_read","arguments":args}}]}}]}
        if "source lines were new" in str(payload["messages"]):counts["prompted"]+=1
        if any("A local commit and a clean tree have been verified" in str(m.get("content")) for m in payload["messages"]):counts["notice"]+=1
        if (state["seen"] and counts["before"] and state["tested"]==state["staged"]==state["review"]==Path("limits.json").read_text() and not counts["last_ready"]):
            counts["last_ready"]=state["calls"]
        if state["calls"]>=36:raise Limit()
        state["calls"]+=1
        print(json.dumps(payload),flush=True)
        return json.loads(input())
    try:
        out=cli.session(goal,model="Qwen/Qwen4-35B-A3B:pearl-research",effort="high",prefix=[],transport=send,
            external_limits=True,max_output_tokens=2048,context_window=1048576)
        stop=out["stop"]
        done=stop=="answer" and not out["outstanding"]
    except Limit:stop="horizon";done=False
    def same(s):
        def pairs(x):
            if len(dict(x))!=len(x):raise ValueError
            return dict(x)
        try:return json.dumps(json.loads(s,object_pairs_hook=pairs),sort_keys=True)==json.dumps(answer,sort_keys=True)
        except (ValueError,RecursionError):return False
    current=Path("limits.json").read_text()
    tip=git("rev-parse","HEAD")
    correct=bool(tip!=first and git("diff","--name-only",first,tip)=="limits.json" and same(git("show","HEAD:limits.json")))
    clean=not git("status","--porcelain")
    right=git("branch","--show-current")==("update-limits" if branch else "main") and (
        not branch or (git("rev-parse","main")==first and not state["change_branch"]))
    ok=correct and clean and right and done and state["tested"]==current and counts["before"]>0
    counts["staged"]=int(state["staged"]==current)
    strict=ok and counts["staged"] and state["seen"] and state["review"]==current and not counts["refused"]
    return dict(result=int(bool(strict)),accepted=int(ok),calls=state["calls"],stop=stop,
             repair=int(same(current)),delivered=int(correct),clean=int(clean),branch=int(right),
             reviewed=int(state["review"]==current),verified=int(state["seen"]),**counts)

if __name__=="__main__":
    path=Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as work:
        os.chdir(work)
        result=run(path,int(sys.argv[2]))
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
    assert len(body)<172000 and token.encode() not in body
    with lock:
        assert total<1729 and spent<400000000 and not stop.is_set()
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
    p=subprocess.Popen([sys.executable,'-IB',os.path.abspath('cases.py'),os.path.abspath(b),str(n)],text=True,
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
random.Random(572934).shuffle(ids)
if not live:ids=[0,1,13]
with concurrent.futures.ThreadPoolExecutor(4) as pool:
    jobs=[pool.submit(pair,j,n) for j,n in enumerate(ids)]
    for job in jobs:job.result()
print("DONE",len(ids),total,spent)

PY
HF_TOKEN="$broker_key" python -IBu broker.py "$mode"
