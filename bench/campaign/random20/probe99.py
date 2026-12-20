"""Repeat the non-scoring Git and import probes in disposable HF Sandboxes.

Python >=3.11, huggingface_hub==2.8.0. No inference. Only --run starts paid CPU.
A task image never receives the controller credential. No solution or test files.
"""
import argparse
import hashlib
import json
import os
import re
import tomllib
import urllib.request

from audit99 import SLOTS, validate
from net110 import task_network

BASE = "https://raw.githubusercontent.com/datacurve-ai/deep-swe/0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea/tasks/"
COPY = """set -eu
test -z "${HF_TOKEN:-}"
mkdir /tmp/app; if [ -d /app/target ]; then cd /app; tar --exclude=./target -cf - . | tar -xf - -C /tmp/app; elif [ -e /app/.pdm-build ]; then cd /app; tar --exclude=./.pdm-build -cf - . | tar -xf - -C /tmp/app;else cp -R /app/. /tmp/app/;fi
cd /tmp/app
test -w .git
test -x "$(command -v python3)"
git rev-parse HEAD
git status --porcelain --untracked-files=no |head -5
"""
NATIVE = r"""import json,sys,os,pathlib,subprocess,shutil,tempfile,hashlib
from pathlib import Path
assert not os.getenv('HF_TOKEN') and Path.cwd()==Path('/app')
slot=int(sys.argv[1])
def run(*a,env=None):
    r=subprocess.run(a,stdin=subprocess.DEVNULL,stderr=subprocess.DEVNULL,stdout=subprocess.PIPE,timeout=35,env=env)
    return r.returncode,r.stdout.strip()
def git(*a):
    r,s=run("git",*a)
    if r: raise RuntimeError("git probe failed")
    return s
meta={'slot':slot,'writable':os.access('/app',os.W_OK),'git':os.access('/app/.git',os.W_OK),'owned_git':os.lstat('.git').st_uid==os.geteuid(),'rev':run('git','rev-parse','HEAD')[0]==0,'lock':Path('.git/index.lock').exists(),'nonroot':os.geteuid()!=0,'logs':os.access('/logs',os.W_OK),'root_owned':Path('/app').stat().st_uid==os.geteuid()}
print(json.dumps(meta))
"""
PROBE = r"""import json,sys,os,pathlib,subprocess,shutil,tempfile,hashlib
from pathlib import Path
assert not os.getenv('HF_TOKEN') and Path.cwd()==Path('/tmp/app')
slot=int(sys.argv[1])
def run(*a,env=None):
    r=subprocess.run(a,stdin=subprocess.DEVNULL,stderr=subprocess.DEVNULL,stdout=subprocess.PIPE,timeout=35,env=env)
    return r.returncode,r.stdout.strip()
def git(*a):
    r,s=run("git",*a)
    if r: raise RuntimeError("git probe failed")
    return s
head=git("rev-parse","HEAD")
def source(s):
    if not s: return "absent"
    return "copy" if s.startswith("/tmp/app/") else "image" if s.startswith("/app/") else "other"
r={"slot":slot,"root":git("rev-parse","--show-toplevel")==b"/tmp/app","clean":not git("status","--porcelain=v1","-uall"),
   "main":run('git','rev-parse','--verify','refs/heads/main')==(0,head),
   "identity":all(run("git","config","--get",v)[0]==0 for v in ("user.name","user.email")),
   "write_app":os.access('/app',os.W_OK)}
mods={7:"bandit",10:"sqlite_utils",15:"fastapi",17:"statemachine"}
if slot in mods:
    pkg=mods[slot]
    code="from importlib.util import find_spec\ns=find_spec('"+pkg+"')\nprint(s.origin if s else '')"
    r["python_c"]=source(run("python3","-B","-c",code)[1].decode())
    with tempfile.TemporaryDirectory(dir='/tmp/app') as d:
        path=Path(d)/'probe.py'
        path.write_text(code)
        alt=dict(os.environ,PYTHONPATH='/tmp/app:/tmp/app/src'+(':'+os.environ['PYTHONPATH'] if os.getenv('PYTHONPATH') else ''))
        r["script"]=source(run('python3','-B',str(path))[1].decode())
        r["script_path"]=source(run('python3','-B',str(path),env=alt)[1].decode())
        if shutil.which("pytest"):
            dest=Path(d)/'origin'
            path.write_text("def test_probe():\n    "+code.replace("print(s.origin if s else '')","open("+repr(str(dest))+",'w').write(s.origin if s else '')").replace("\n","\n    ")+"\n")
            for tag,env in [('pytest',os.environ),('pytest_path',alt),('pytest_module',os.environ)]:
                dest.unlink(missing_ok=True)
                ret,_=run(*(['python3','-m','pytest'] if tag=='pytest_module' else ['pytest']),'-q','--noconftest','-c','/dev/null',str(path),env=dict(env,PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',PYTHONDONTWRITEBYTECODE='1'))
                r[tag]=source(dest.read_text()) if ret==0 and dest.exists() else 'unavailable'
if slot in (4,9,12,18):
    r['node_app_path']=any(p.startswith('/app/') for p in os.getenv('PATH','').split(':'))
    r["node_bins"]={v:source(str((Path('node_modules/.bin')/v).resolve())) for v in ("jest","vitest","tsc") if (Path('node_modules/.bin')/v).exists()}
    r['external_links']=sum(1 for root,dirs,files in os.walk(".",followlinks=False) for x in dirs+files if os.path.islink(p:=os.path.join(root,x)) and os.path.realpath(p).startswith('/app/'))
if slot in (14,19):
    r['go_root']=source(run('go','env','GOMOD')[1].decode()) if shutil.which("go") else "absent"
if slot==3:
    r['cargo']=bool(shutil.which('cargo'))
assert r['root'] and r['clean']
f='bird-collection-probe.txt'
assert not os.path.lexists(f)
Path(f).write_text("collection probe\n")
r['unstaged_empty']=not git('diff','--binary',head,'HEAD')
git('add','--',f)
r['staged_empty']=not git('diff','--binary',head,'HEAD')
git('-c','user.name=Collection Probe','-c','user.email=probe@example.invalid','-c','core.hooksPath=/dev/null','commit','-qm','Disposable probe','--',f)
diff=git('diff','--binary',head,'HEAD')
r['collected']=bool(diff) and b'+collection probe' in diff
r["diff_sha256"]=hashlib.sha256(diff).hexdigest()
print(json.dumps(r))
"""


def check(slot):
    from huggingface_hub import Sandbox
    with urllib.request.urlopen(BASE + SLOTS[slot] + "/task.toml", timeout=30) as f:
        conf = tomllib.load(f)
    token = os.environ["HF_TOKEN"]

    def sandbox(side):
        return Sandbox.create(
            image=conf["environment"]["docker_image"], token=token,
            network=task_network("deep-swe", conf), flavor="cpu-basic", idle_timeout=600, start_timeout=300,
            labels={"bird": "probe99", "part": side, "slot": str(slot)})

    def call(box, command, **kw):
        result = box.run(command, timeout=240, check=False, **kw)
        if result.exit_code != 0:
            raise RuntimeError(f"probe failed in slot {slot} ({result.exit_code})")
        return result.stdout.strip()

    def probe(box, code, directory):
        return json.loads(call(box, ["python3", "-IB", "-c", code, str(slot)], cwd=directory))

    with sandbox("native") as box:
        native = probe(box, NATIVE, "/app")
    with sandbox("copy") as box:
        status = call(box, COPY)
        if not (re.fullmatch("[a-f0-9]{40}", status)
                and status.startswith(conf["metadata"]["base_commit_hash"])):
            raise ValueError("unexpected checkout")
        report = probe(box, PROBE, "/tmp/app")
        cmd = conf["verifier"]["collect"][0]["command"]
        call(box, cmd.replace("/app", "/tmp/app").replace("/logs", "/tmp/logs"))
        patch = box.files.read("/tmp/logs/artifacts/model.patch")
        report["collect_match"] = hashlib.sha256(patch.strip()).hexdigest() == report["diff_sha256"]
    return {"task": SLOTS[slot], "copy": report, "native": native}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="start two billed sandboxes per slot")
    parser.add_argument("--slot", type=int, choices=sorted(SLOTS))
    args = parser.parse_args()
    if not args.run:
        parser.print_help()
    else:
        results = [check(i) for i in ([args.slot] if args.slot else sorted(SLOTS))]
        print(json.dumps(results, indent=2))
        if not args.slot:
            validate(results)
