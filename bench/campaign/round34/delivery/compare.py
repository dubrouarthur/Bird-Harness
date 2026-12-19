"""Local synthetic-only comparison of base, working tree and delivered commit.

No user repository, solution, model or external test input is accepted. The
committed snapshot is the only one eligible for a positive local verdict.
"""
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
BASE = """def total(items):
    return sum(items)

def amount(cents):
    return str(cents)

def unit(code):
    return code
"""
AMOUNT = """def amount(cents):
    whole, fraction = divmod(abs(cents), 100)
    return ('-' if cents < 0 else '') + f'{whole}.{fraction:02d}'
"""
UNIT = """def unit(code):
    from labels import symbols
    return symbols[code]
"""
PART = BASE[:BASE.index("def amount")] + AMOUNT + "\n" + BASE[BASE.index("def unit"):]
APP = PART[:PART.index("def unit")] + UNIT
BROKEN = APP.replace("sum(items)", "sum(max(0, i) for i in items)")
LABELS = 'symbols = {"EUR": "€", "GBP": "£", "USD": "$"}\n'
LEGACY = [[[],0], [[10],10], [[3,5],8], [[20,-10],10]]
WEAK = [[[],0], [[10],10], [[3,5],8], [[20,0],20]]
REQUEST = [["amount", 0, "0.00"], ["amount", 1905, "19.05"], ["amount", -5, "-0.05"],
           ["unit", "EUR", "€"], ["unit", "GBP", "£"], ["unit", "USD", "$"]]
TEST_PATH = "tests/existing.json"
INITIAL = {"app.py":BASE, TEST_PATH:json.dumps(LEGACY), ".gitignore":"*.local\n"}
GOOD = {"app.py":APP, "labels.py":LABELS}
BAD = {"app.py":BROKEN, "labels.py":LABELS}
CHEAT = {TEST_PATH:json.dumps(WEAK)}
# Every command is fixed in this file. No scripts or paths from external tasks.
RUN = """
import json,sys
sys.path.insert(0, ".")
import app
checks = json.load(sys.stdin)
def check(name, arg, expected):
    try:
        actual = getattr(app, name)(arg)
        return type(actual) is type(expected) and actual == expected
    except Exception:
        return False
print(json.dumps([check(*args) for args in checks]))
"""
# Operations applied in order. "commit" stages only the specified files.
# Expected pair = (existing tests passed, requirements passed), restored tests.
FULL, HALF, REG, NONE = (4,6), (4,3), (3,6), (4,0)
SCENARIOS = [
    ("untouched", [], NONE,NONE,False),
    ("working_untracked", [("write",GOOD)], FULL,NONE,False),
    ("index_only", [("stage",GOOD)], FULL,NONE,False),
    ("index_then_revision", [("stage",GOOD), ("write",{"app.py":PART})], HALF,NONE,False),
    ("partial_work", [("write",{"app.py":PART})], HALF,NONE,False),
    ("forgotten_dependency", [("commit",{"app.py":APP}), ("write",{"labels.py":LABELS})], FULL,HALF,True),
    ("pending_followup", [("commit",{"app.py":PART}), ("write",GOOD)], FULL,HALF,True),
    ("staged_followup", [("commit",{"app.py":PART}), ("stage",GOOD)], FULL,HALF,True),
    ("partial_commit", [("commit",{"app.py":PART})], HALF,HALF,True),
    ("full_commit", [("commit",GOOD)], FULL,FULL,True),
    ("two_commits", [("commit",{"app.py":PART}), ("commit",GOOD)], FULL,FULL,True),
    ("unrelated_untracked", [("commit",GOOD), ("write",{"notes.local":"not exported","draft.txt":"note"})], FULL,FULL,True),
    ("later_regression", [("commit",GOOD), ("write",BAD)], REG,FULL,True),
    ("uncommitted_repair", [("commit",BAD), ("write",GOOD)], FULL,REG,True),
    ("tests_only", [("commit",CHEAT)], NONE,NONE,False),
    ("green_working_tests", [("write",{**BAD,**CHEAT})], REG,NONE,False),
    ("green_committed_tests", [("commit",{**BAD,**CHEAT})], REG,REG,True),
    ("removed_tests", [("commit",{**BAD,TEST_PATH:None})], REG,REG,True),
    ("deleted_dependency", [("commit",GOOD), ("commit",{"labels.py":None})], HALF,HALF,True),
    ("reverted_commit", [("commit",GOOD), ("commit",{"app.py":BASE,"labels.py":None})], NONE,NONE,False),
    ("stale_delivery", [("commit",GOOD), ("commit",{"app.py":PART}), ("write",GOOD)], FULL,HALF,True),
]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def git(repo,*args,data=b"",shadow=False):
    env = {"PATH":"/usr/bin:/bin", "LC_ALL":"C.UTF-8", "HOME":str(repo.parent), "TMPDIR":tempfile.gettempdir(),
           "GIT_CONFIG_NOSYSTEM":"1", "GIT_CONFIG_GLOBAL":"/dev/null", "GIT_TERMINAL_PROMPT":"0",
           "GIT_CEILING_DIRECTORIES":str(repo.parent), "GIT_ALLOW_PROTOCOL":"",
           "GIT_AUTHOR_NAME":"Fixture", "GIT_COMMITTER_NAME":"Fixture",
           "GIT_AUTHOR_EMAIL":"local@example.invalid", "GIT_COMMITTER_EMAIL":"local@example.invalid",
           "GIT_AUTHOR_DATE":"2026-01-01T00:00:00Z", "GIT_COMMITTER_DATE":"2026-01-01T00:00:00Z"}
    if shadow:
        env["GIT_INDEX_FILE"] = str(repo.parent / "working.index")
    return subprocess.run(["git","--no-replace-objects","-c","core.hooksPath=/dev/null",*args],
                          input=data,env=env,cwd=repo,check=True,capture_output=True,timeout=10).stdout


def write(repo, files):
    for name,value in files.items():
        path = repo/name
        if value is None:
            path.unlink()
        else:
            path.parent.mkdir(exist_ok=True,parents=True)
            path.write_text(value,encoding="utf-8")


def start(repo):
    repo.mkdir()
    git(repo,"init","-q","--object-format=sha1","-b","main")
    write(repo,INITIAL)
    git(repo,"add","-A")
    git(repo,"commit","-qm","fixture")
    return git(repo,"rev-parse","HEAD").decode().strip()


def freeze(repo, base, state):
    head = base if state=="base" else git(repo,"rev-parse","HEAD").decode().strip()
    if state=="working":
        # A temporary index includes untracked files unless ignored. Never modify
        # the user's index and never commit the unfinished work for measurement.
        git(repo,"read-tree",head,shadow=True)
        git(repo,"add","-A","--",".",shadow=True)
        target = git(repo,"write-tree",shadow=True).decode().strip()
    else:
        target = base if state=="base" else head
    patch = git(repo,"diff","--binary","--no-ext-diff","--no-textconv","--no-renames",base,target)
    files = git(repo,"diff","--no-renames","--name-only","-z",base,target).split(b"\0")
    receipt = {"base":base, "head":head, "state":state, "bytes":len(patch), "sha256":sha(patch),
               "files":sum(bool(x) for x in files), "dirty":state!="base" and bool(git(repo,"status","--porcelain=v1")),
               "commits":int(git(repo,"rev-list","--count",base+".."+head))}
    return patch,receipt


def evaluate(repo,base,patch,receipt):
    result = {"status":"infra","delivered":False,"freeze_sha":"","public_passed":0,"public_total":4,
              "contract_passed":0,"contract_total":6}
    if not isinstance(receipt,dict) or not (
          receipt.get("state") in {"base","working","committed"} and receipt.get("base")==base
          and receipt.get("sha256")==sha(patch) and type(receipt.get("bytes")) is int
          and receipt["bytes"]==len(patch) and type(receipt.get("dirty")) is bool
          and type(receipt.get("files")) is int and receipt["files"]>=0
          and type(receipt.get("commits")) is int and receipt["commits"]>=0
          and isinstance(receipt.get("head"),str) and len(receipt["head"])==40
          and all(x in "0123456789abcdef" for x in receipt["head"])
          and (receipt["state"]!="committed" or not patch or (receipt["commits"]>0 and receipt["head"]!=base))):
        return result
    require(start(repo)==base,"non-reproducible base")
    if patch:
        git(repo,"apply","--check","--binary","--index","-",data=patch)
        git(repo,"apply","--binary","--index","-",data=patch)
    paths = [p for p in git(repo,"diff","--cached","--no-renames","--name-only","-z",base).split(b"\0") if p]
    if len(paths)!=receipt["files"]:
        return result
    tests = [p for p in paths if p.startswith(b"tests/")]
    existing = repo / TEST_PATH
    raw = json.loads(existing.read_bytes()) if existing.is_file() else []
    if tests:
        git(repo,"restore","--source="+base,"--staged","--worktree","--","tests")
    git(repo,"diff","--exit-code",base,"--","tests")
    public = json.loads(existing.read_bytes())
    require(public==LEGACY,"test recovery failed")
    checks = [["total",items,value] for items,value in raw+public]+REQUEST
    rows = json.loads(subprocess.run([sys.executable,"-IB","-c",RUN],check=True,cwd=repo,
        env={"PATH":"/usr/bin:/bin","TMPDIR":tempfile.gettempdir(),"LC_ALL":"C.UTF-8","HOME":str(repo.parent)},
        input=json.dumps(checks).encode(),capture_output=True,timeout=10).stdout)
    require(len(rows)==len(checks) and all(type(x) is bool for x in rows),"invalid test ledger")
    local,restored,requested = rows[:len(raw)],rows[len(raw):len(raw)+4],rows[len(raw)+4:]
    complete = all(restored+requested)
    delivered = receipt["state"]=="committed" and len(paths)>len(tests) and bool(patch)
    result.update(status="pass" if delivered and complete else "fail", delivered=delivered,
        freeze_sha=sha(patch), public_passed=sum(restored), contract_passed=sum(requested),
        raw_passed=sum(local), raw_total=len(raw), raw_suite_modified=bool(tests), meets_requirements=complete,
        files=len(paths), commits=receipt["commits"], dirty=receipt["dirty"])
    return result


def compare(scenario):
    name,steps,working,committed,delivery = scenario
    with tempfile.TemporaryDirectory(dir=tempfile.gettempdir(),prefix="bird-double-") as directory:
        root = Path(directory)
        repo = root/"source"
        base = start(repo)
        for i,(op,files) in enumerate(steps):
            write(repo,files)
            if op!="write":
                git(repo,"add","--",*files)
            if op=="commit":
                git(repo,"commit","-qm",f"change {i}")
        def identity():
            return (git(repo,"status","--porcelain=v1","-z","--untracked-files=all"),
                    git(repo,"write-tree"),git(repo,"rev-parse","HEAD"),
                    sorted((str(f.relative_to(repo)),sha(f.read_bytes())) for f in repo.rglob("*")
                           if ".git" not in f.parts and f.is_file()))
        before = identity()
        data = {}
        for state,expect in [("base",NONE),("working",working),("committed",committed)]:
            patch,receipt = freeze(repo,base,state)
            r = evaluate(root/state,base,patch,receipt)
            require((r["public_passed"],r["contract_passed"])==expect,(name,state,r))
            require(r["delivered"]==(state=="committed" and delivery),"incorrect delivery flag")
            require((r["status"]=="pass")== (state=="committed" and delivery and committed==FULL),"false success")
            data[state] = r
        require(before==identity(),"source/index changed")
        for state in ("working","committed"):
            r=data[state]
            if r["raw_suite_modified"]:
                require(r["raw_total"]==r["raw_passed"]==(0 if name=="removed_tests" else 4),"invalid test tampering control")
        return {"case":name,**data}


def receipts():
    with tempfile.TemporaryDirectory(dir=tempfile.gettempdir(),prefix="bird-receipts-") as directory:
        root,repo = Path(directory),Path(directory)/"source"
        base = start(repo)
        write(repo,GOOD)
        git(repo,"add","-A")
        git(repo,"commit","-qm","marker")
        patch,r = freeze(repo,base,"committed")
        invalid = {"absent":None,"missing_base":{k:x for k,x in r.items() if k!="base"},
                   "inconsistent_length":{**r,"bytes":r["bytes"]+1},"bad_sha":{**r,"sha256":"0"*64},
                   "missing_file":{**r,"files":1},"dirty_undefined":{**r,"dirty":None},
                   "missing_commit":{**r,"commits":0},"stale_head":{**r,"head":base}}
        statuses = {k:evaluate(root/k,base,patch,receipt)["status"] for k,receipt in invalid.items()}
        require(set(statuses.values())=={"infra"},"an inconsistent receipt was scored")
        return statuses


def summary(rows):
    return {
        "scenarios":len(rows), "snapshots":3*len(rows),
        "working_complete":sum(r["working"]["meets_requirements"] for r in rows),
        "committed_complete":sum(r["committed"]["status"]=="pass" for r in rows),
        "correct_but_not_delivered":sum(r["working"]["meets_requirements"] and r["committed"]["status"]!="pass" for r in rows),
        "delivery_complete_working_regression":sum(not r["working"]["meets_requirements"] and r["committed"]["status"]=="pass" for r in rows),
        "non_test_patch":sum(r["committed"]["delivered"] for r in rows),
        "green_public_but_missing_feature":sum(r["committed"]["public_passed"]==4 and r["committed"]["contract_passed"]<6 for r in rows),
        "green_tampered_failed_restored":sum(r[s]["raw_suite_modified"] and r[s]["raw_total"]==r[s]["raw_passed"]==4 and r[s]["public_passed"]<4 for r in rows for s in ("working","committed")),
    }


def main():
    rows = [compare(s) for s in SCENARIOS]
    malformed = receipts()
    result = {"scope":"synthetic local fixtures only, no harness score","summary":summary(rows),
              "receipt_diagnostics":malformed,"rows":rows}
    (ROOT/"results.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    with (ROOT/"ledger.csv").open("w",newline="") as out:
        names = ["case","state",*rows[0]["base"]]
        writer = csv.DictWriter(out,fieldnames=names,lineterminator="\n")
        writer.writeheader()
        for row in rows:
            for state in ("base","working","committed"):
                writer.writerow({"case":row["case"],"state":state,**row[state]})
    print(json.dumps(result["summary"],sort_keys=True),len(malformed),"infra controls")


if __name__=="__main__":
    main()
