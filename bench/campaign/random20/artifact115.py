"""Run from the root of H114 or H115 with pytest on PATH.

Use python -B - < bench/campaign/random20/artifact115.py. No API calls.
An output file is not grounds to discard a revision mismatch.
"""
from pathlib import Path
import tempfile,os
from birds import standalone as cli
from birds.canvas import work_evidence as rules
for typ,extra in (("normal",""),("artifact","    open('report.txt','w').write('ready')\n"), ("source","    open('calc.py','w').write('value=1')\n")):
 with tempfile.TemporaryDirectory() as d:
  cwd=Path.cwd()
  try:
   os.chdir(d)
   Path('test_math.py').write_text("def test_value():\n"+extra+"    assert 2==2\n")
   p=cli.Project([],[])
   args={"command":"pytest -q"}
   report=p.execute("project_run",args)
   r=p.state["last_run"]
   rules.observe(p.state,args,r,report,long_repository=True)
   print(typ,r['exit'],r.get('changed_during_run'),rules.current_test(p.state,p.state["head"]),len(rules.pending(p.state,p.state["head"])))
   assert r["exit"]==0 and rules.current_test(p.state,p.state["head"])==(typ=="normal")
  finally:os.chdir(cwd)
