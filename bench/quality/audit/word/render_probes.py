"""Optional render checks for our synthetic probes. No original documents required."""
import argparse,csv,os,subprocess,sys,tempfile
from pathlib import Path
from mutations import HERE,BASE,fixture,variants
def run(rubric,save):
    sys.path.insert(0,str(rubric.resolve()))
    import panel,render
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        env={"HOME":str(d),"TMPDIR":str(d),"XDG_CACHE_HOME":str(d),"XDG_CONFIG_HOME":str(d),"PATH":os.environ["PATH"],"LANG":"C.UTF-8","SAL_USE_VCLPLUGIN":"svp"}
        profile="-env:UserInstallation="+(d/"profile").as_uri()
        rows=[]
        for task in BASE:
            for name,expected,mutate in variants(task):
                doc=fixture(task)
                mutate(doc)
                path=d/(task+"-"+name+".docx")
                doc.save(path)
                assert panel.package(path)
                rows.append((task,name,expected,path))
        subprocess.run(["soffice",profile,"--headless","--norestore","--nologo","--convert-to","pdf","--outdir",str(d),*[str(r[3]) for r in rows]],env=env,cwd=d,capture_output=True,check=True,timeout=180)
        assert len(list(d.glob("*.pdf")))==len(rows)
        with save.open("w",encoding='utf-8',newline='')as f:
            writer=csv.writer(f)
            writer.writerow(("task","case","expected","render","failed_pdf"))
            for task,name,expected,path in rows:
                pdf=path.with_suffix(".pdf")
                checks=render.review("word-"+task,pdf)
                writer.writerow((task,name,expected,all(checks.values())," ".join(k for k,v in checks.items()if not v)))
                if not all(checks.values()):print("pdf fail",task,name,checks)
                if name in ("schedule_on_page_one","missing_first_page_header","extra_footer_digit"):
                    text=subprocess.run(["pdftotext","-layout",str(pdf),"-"],check=True,capture_output=True,text=True,timeout=20).stdout
                    print(name,[" ".join(item.split())[:225]for item in text.split("\f")if item.strip()])
if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--rubric",type=Path,default=HERE.parents[1]/'birdquality')
    cli.add_argument("--save",type=Path,required=True)
    args=cli.parse_args()
    run(args.rubric,args.save)
