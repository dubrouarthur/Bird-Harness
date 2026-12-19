import os, sys, json, contextlib, io, shutil, tempfile, subprocess, csv
from pathlib import Path
from openpyxl import load_workbook
if not __debug__ or len(sys.argv) not in (3,4) or sys.argv[2] not in ("bounded", "default"):
    raise SystemExit("Use python -IB lifecycle.py PATH_TO_TRUSTED_BIRD_CHECKOUT default|bounded [--skip-calc]")
base = Path(sys.argv[1]).resolve()
sys.path.insert(0,str(base))
from birds import standalone as runner, office_check
assert Path(runner.__file__).resolve().is_relative_to(base)
writer = csv.writer(sys.stdout,lineterminator="\n")
writer.writerow(["format","range","requests","actions","repair","reopened","bird_check","recalculated"])
for ext, options in [("docx","--tables 1"),("pptx","--slides 3 --charts 1"),("xlsx","--sheet Sales --charts 1")]:
    with tempfile.TemporaryDirectory() as d:
        os.chdir(d)
        path=Path(f"report.{ext}")
        shutil.copyfile(Path(__file__).with_name("fixture.py"),"fixture.py")
        Path("notes.txt").write_text("one\nreview-this-row\nthree\n")
        seen=[]
        def send(payload, timeout):
            seen.append(json.dumps(payload["messages"]))
            n=len(seen)
            if n==1:
                name="project_read"
                args={"path":"notes.txt","start":2}
                if sys.argv[2]=="bounded":
                    args["to_line"]=2
            elif n in (2,5):
                if n==2:
                    assert "review-this-row" in seen[-1]
                    if sys.argv[2]=="bounded":
                        assert "three" not in str(payload["messages"][-1]["content"]).lower()
                if n==5:
                    assert "Office verified" in seen[-1]
                return {"choices":[{"message":{"content":"Ready."},"finish_reason":"stop"}]}
            elif n in (3,4):
                if n==3:
                    assert "package is invalid" in seen[-1]
                name="project_run"
                args={"command":"python3 -IB fixture.py "+("build " if n==3 else "check ")+str(path)}
            else:
                raise AssertionError("Unexpected extra round")
            return {"choices":[{"message":{"tool_calls":[{"function":{"name":name,"arguments":args}}]},"finish_reason":"tool_calls"}]}
        out=runner.session(f"Create {path}.",model="fixture",effort="high",prefix=[],transport=send,delivery_checkpoints=True)
        assert out["stop"]=="answer" and not out["outstanding"] and len(seen)==5
        raw=path.read_bytes()
        with contextlib.redirect_stdout(io.StringIO()):
            status=office_check.main([str(path),*options.split()])
        assert status==0 and raw==path.read_bytes()
        calc=""
        if ext=="xlsx" and "--skip-calc" not in sys.argv:
            Path("roundtrip").mkdir()
            subprocess.run(["soffice","-env:UserInstallation="+Path("profile").absolute().as_uri(),"--headless","--norestore","--convert-to","xlsx","--outdir","roundtrip",str(path)],capture_output=True,check=True,timeout=180)
            saved=Path("roundtrip")/path
            sheet=load_workbook(saved,data_only=True)["Sales"]
            assert [sheet[f"D{i}"].value for i in range(2,6)]==[50,30,30,110]
            native=load_workbook(saved)["Sales"]
            assert len(native._charts)==1 and native["D5"].value=="=SUM(D2:D4)"
            assert native._charts[0].series[0].val.numRef.f.endswith("!$D$2:$D$4")
            calc=sheet["D5"].value
        writer.writerow([ext,sys.argv[2],len(seen),out["calls"],1,1,status,calc])
