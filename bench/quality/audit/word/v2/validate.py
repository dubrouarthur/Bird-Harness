"""Reproduce the v1, review and experimental Word checks without changing original files."""
from pathlib import Path
import argparse, csv, hashlib, json, statistics, sys, tempfile
from collections import Counter
import rules
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from mutations import BASE,fixture,variants

def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()

def assess(task,path,case,kind,expected):
    assert panel.package(path)
    name="word-"+task
    raw=panel.measure(name,path)
    eq=review.equivalents(name,path,raw)
    new=rules.evaluate(name,path,panel)
    return dict(task=task,case=case,kind=kind,expected=expected,
                scores={k:all(v.values())for k,v in [("native",raw),("reviewed",eq),("experimental",new)]},
                criteria=dict(native=raw,reviewed=eq,experimental=new))

def synthetic(builder,kind):
    rows=[]
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'probe.docx'
        for task in BASE:
            for case,expected,mutate in builder(task):
                doc=fixture(task)
                mutate(doc)
                doc.save(path)
                row=assess(task,path,case,kind if case!="control" else "control",expected)
                rows.append(row)
    return rows

def metrics(rows):
    out={}
    for group in ("control","dev","holdout","original"):
        selection=[r for r in rows if r["kind"]==group]
        if not selection:continue
        counts={}
        for method in ("native","reviewed","experimental"):
            summary=Counter()
            for row in selection:
                want=row["expected"]; ok=row["scores"][method]
                if want is None: summary["pass" if ok else "fail"]+=1
                else: summary[("true" if ok==want else "false")+("_accept" if ok else "_reject")]+=1
            counts[method]=dict(summary)
        out[group]=counts
    return out

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--rubric",type=Path,default=HERE.parents[2]/'birdquality')
    cli.add_argument("--originals",type=Path)
    cli.add_argument("--dev-only",action='store_true')
    cli.add_argument("--out",type=Path)
    args=cli.parse_args()
    sys.path.insert(0,str(args.rubric.resolve()))
    import panel,review
    rows=synthetic(variants,'dev')
    if not args.dev_only:
        pins=json.loads((HERE/'freeze.json').read_text())
        for fn,fp in pins.items():
            assert digest(HERE/fn)==fp
        import holdout
        rows+=synthetic(holdout.cases,'holdout')
    if args.originals:
        pins={r['trial']:r for r in map(json.loads,(HERE.parents[2]/'reportoffice22'/'checks.jsonl').read_text().splitlines())}
        files=sorted(args.originals.glob('base-word-*.docx'))
        assert len(files)==12
        for path in files:
            assert digest(path)==pins[path.stem]['sha256']
            row=assess(path.stem[10:-2],path,path.stem,"original",None)
            assert row["criteria"]["native"]==pins[path.stem]["checks"]
            assert row["criteria"]["reviewed"]==pins[path.stem]["reviewed"]
            row['sha256']=pins[path.stem]['sha256']
            rows.append(row)
    counts=metrics(rows)
    print(json.dumps(counts,indent=2))
    for row in rows:
        new=row["scores"]["experimental"]
        if row["expected"] is not None and row["expected"]!=new or row['kind']=='original' and not new:
            print(row['kind'],row['task'],row['case'],new,[k for k,v in row['criteria']['experimental'].items() if not v])
    if args.out:
        args.out.mkdir(exist_ok=True,parents=True)
        (args.out/"summary.json").write_text(json.dumps(counts,indent=2)+"\n")
        (args.out/"cases.jsonl").write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n'for r in rows))
