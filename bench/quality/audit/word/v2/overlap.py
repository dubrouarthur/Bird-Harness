"""Post-hoc sensitivity to exact OOXML duplicates. Does not rescore or fit the rule."""
import hashlib,io,json,sys
from pathlib import Path
from zipfile import ZipFile
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from mutations import BASE,fixture,variants
import holdout
def identify(doc):
    payload=io.BytesIO()
    doc.save(payload)
    h=hashlib.sha256()
    with ZipFile(payload) as z:
        for name in sorted(z.namelist()):
            if name.startswith("word/"):
                h.update(name.encode()+b"\x00")
                h.update(z.read(name))
    return h.hexdigest()
def keys(fn):
    for task in BASE:
        for name,label,change in fn(task):
            doc=fixture(task)
            change(doc)
            yield task,name,label,identify(doc)
if __name__=="__main__":
    known={h:(t,n,l) for t,n,l,h in keys(variants)}
    overlaps={}
    for task,name,label,h in keys(holdout.cases):
        if h in known:
            t,n,l=known[h]
            assert t==task and l==label
            overlaps[name]=dict(task=t,development=n,sha256=h)
    e=[json.loads(line) for line in (here/'cases.jsonl').read_text().splitlines()]
    filtered=[r for r in e if r["kind"]=="holdout" and r["case"] not in overlaps]
    result={"exact_word_xml_duplicates":overlaps,"n_after_exclusion":len(filtered),
            "correct_after_exclusion":{m:sum(r["expected"]==r["scores"][m] for r in filtered)
            for m in ("native","reviewed","experimental")}}
    print(json.dumps(result,indent=2))
