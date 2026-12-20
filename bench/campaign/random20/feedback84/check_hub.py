"""Run from bench/campaign/random20. No model or credentials required."""
from pathlib import Path
from statistics import mean, median
from collections import defaultdict, Counter
from decimal import Decimal
import hashlib, urllib.request as U, json
u="https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/releases/v0.1.20/20261220T075659Z/"
def pull(name):
    with U.urlopen(u+name,timeout=40) as r:
        return r.read()
raw=pull("index.json")
print(len(raw),hashlib.sha256(raw).hexdigest())
index=json.loads(raw)
assert hashlib.sha256(raw).hexdigest()=="f0b94bacaa3d30db0e95e1cf373919962f5a6763a0e962e0c0eb36167e486a5f"
import csv, io, gzip
packed=pull("trials.csv.gz")
assert hashlib.sha256(packed).hexdigest()=="c63b5d2e2ecf0be40b512981e3a3448843b146291535c667c966b4bca6ff7ba6"
reader=csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj=io.BytesIO(packed)),encoding="utf-8"))

def local(name):
    with Path(name).open() as f:
        return list(csv.DictReader(f))

def key(row):
    return row['benchmark'],row['task'],row['attempt']

pop,cut,infra=defaultdict(list),{},0
plan={key(x):int(x["slot"]) for x in local("schedule.csv")}
for r in reader:
    if r["model"]!="Qwen/Qwen4-35B-A3B-FP8" or r["effort"]!="high":
        continue
    if r["verdict"]=="infra-excluded":
        assert not r["attempt"]
        infra+=1
        continue
    assert r["verdict"] in ("pass","fail") and r["attempt"] in ("1","2","3")
    h=r["harness"]
    pop[h].append(r)
    if key(r) in plan:
        ix=h,plan[key(r)]
        assert ix not in cut
        cut[ix]=r
assert len(pop)==25 and all(len(set(map(key,v)))==len(v)==585 for v in pop.values())
local_panel=local("controls79.csv")
assert len(cut)==len(local_panel)==len({(r['harness'],r['slot']) for r in local_panel})==1500
for row in local_panel:
    published=cut[row["harness"],int(row["slot"])]
    assert row["verdict"]==published["verdict"]
    for field in ("calls","agent_s","model_s","trial_s","cost_usd"):
        assert Decimal(row[field])==Decimal(published[field]),(row["harness"],field,row[field],published[field])
print("CHECKED",sum(map(len,pop.values())),infra,len(cut))
def passed(x):
    return int(x["verdict"]=="pass")
def macro(batch):
    return mean(mean(passed(r) for r in batch if r["benchmark"]==b) for b in ("terminal-bench-2.1","deep-swe"))
scores={h:macro(v) for h,v in pop.items()}
for x in index["setups"]:
    if x["model"]=="Qwen/Qwen4-35B-A3B-FP8" and x["effort"]=="high":
        assert abs(scores[x["harness"]]-x["macro"])<0.00006
print("TOP QWEN",sorted(scores.items(),key=lambda x:-x[1])[:4])
sample={key(x) for x in local("matched79.csv")}
for b in ("terminal-bench-2.1","deep-swe"):
    full=[r for v in pop.values() for r in v if r["benchmark"]==b]
    for label,rows in [("all",full),("draw",[r for r in full if key(r) in plan]),("matched",[r for r in full if key(r) in sample])]:
        print(b,label,len(rows),sum(map(passed,rows)),round(100*mean(map(passed,rows)),3),
              "metered",sum(bool(r["calls"]) for r in rows),"calls",round(mean(int(r["calls"]) for r in rows if r["calls"]),2),"median",median(int(r["calls"]) for r in rows if r["calls"]))
    for k in sorted(sample):
        if k[0]!=b:continue
        rows=[r for r in full if key(r)==k]
        print(k[1],sum(map(passed,rows)),median(int(r["calls"]) for r in rows if r["calls"]))

print("MATCHED >250 calls",sum(int(x["calls"])>250 for (h,i),x in cut.items() if key(x) in sample))
for label,v in (("25",list(pop)),("top3",sorted(scores,key=scores.get,reverse=True)[:3])):
    for b in ["terminal-bench-2.1","deep-swe"]:
        part=[x for (h,i),x in cut.items() if h in v and key(x) in sample and x["benchmark"]==b]
        print(label,b,len(part),sum(map(passed,part)),sum(int(r["calls"]) for r in part))
