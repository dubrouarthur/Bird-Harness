"""Reproduce the two host commands from the previous pinned job exports. No launch."""

import hashlib
import re
from pathlib import Path

HOST = {
    "33d": "e9578531d78b1e90e7d9ce5dba34ef0e3dfc45c2c1e705197b08427455b2f4d8",
    "33f": "c5155b477bbc026f292eb4beb91586834dea53b853449de6d3ebd908518dcba3",
}
PRIOR = "2b09ee94d5cd4220e6b00b65e1c66ade2f92f4ab"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def build(alias, original, revision):
    if digest(original) != HOST[alias] or not re.fullmatch("[0-9a-f]{40}", revision) or revision == PRIOR:
        raise ValueError("unrecognized host or revision")
    source = original.decode()
    if source.count("147") != 6 or source.count(PRIOR) != 2:
        raise ValueError("unexpected host shape")
    source = source.replace("147", "159").replace(PRIOR, revision)
    prefix = "prefix=['runner'],external_limits=True,"
    marker = "def evaluate(slot,v,worker,task,limit,defaults):"
    end = "  finally:signal.alarm(0)\n m.pop('initial_head',None)"
    if any(source.count(key) != 1 for key in (prefix, marker, end)):
        raise ValueError("ambiguous injection")
    source = source.replace(prefix, prefix + "direct_git=True,record_decisions=True,")
    flow = Path(__file__).with_name("flow.py").read_text()
    source = source.replace(marker, flow + "\n" + marker)
    source = source.replace(end, """  finally:signal.alarm(0)
 if m.get('stop')!='time':
  log('flow159',slot,projection159(outcome['decision_log']) or 'missing')
 m.pop('initial_head',None)""")
    preflight = "   previous_charge=reserve()"
    if source.count(preflight) != 1:
        raise ValueError("ambiguous request path")
    source = source.replace(preflight, """   if not m['calls']:
    enabled=any(row.get('role')=='system' and 'Keep the investigation short.' in (row.get('content') or '') for row in data['messages'])
    log('controller159',slot,enabled)
    if not enabled:raise Incident('controller')
   previous_charge=reserve()""")
    # Compile without executing any instructions from a task, runner or model.
    program = source.split("cat > trial159.py <<'PY'\n", 1)[1].split("\nPY\n", 1)[0]
    compile(program, "trial159.py", "exec")
    return source.encode()
