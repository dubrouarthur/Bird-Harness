"""Four synthetic, independent contracts. The fourth field runs only in the grader."""

tasks = {
    "savepoints": (
        """Fix Store(initial) and apply(store, ops) for a configuration editor. Store copies the initial dict shallowly. get(key, default=None) uses the default only for missing keys. put(key, value) and drop(key) update the current state, with missing drops harmless. Keys are hashable and values opaque, including None. snapshot() returns a fresh shallow dictionary in normal Python insertion order. Savepoint labels are case-sensitive strings and may repeat. mark(label) saves the current state. undo(label) restores the state at the most recent live mark with that label, removes younger marks and leaves the target mark live for another undo. release(label) removes the most recent such mark and all younger marks, preserving all current edits. Either operation on an unknown label raises KeyError without any change. apply takes a one-shot iterable of valid-arity tuples (method_name, *args) using these methods. Return all get and snapshot results as a list. If any label is unknown, roll back the entire batch including its marks, then re-raise KeyError. Successful batches retain their changes and marks. Do not copy values themselves.""",
        """class Store:
    def __init__(self, initial):
        self.data = initial
        self.marks = {}
    def get(self, key, default=None):
        return self.data.get(key) or default
    def put(self, key, value):
        self.data[key] = value
    def drop(self, key):
        del self.data[key]
    def snapshot(self):
        return self.data
    def mark(self, label):
        self.marks[label] = self.data.copy()
    def undo(self, label):
        self.data = self.marks.pop(label)
    def release(self, label):
        del self.marks[label]

def apply(store, ops):
    return [getattr(store, op)(*args) for op, *args in ops if op == 'get']
""",
        """import unittest, lib
class Editor(unittest.TestCase):
    def test_get(self):
        self.assertEqual(lib.Store({'x':2}).get('x'), 2)
    def test_batch(self):
        s=lib.Store({'x':1})
        self.assertEqual(lib.apply(s,[('mark','a'),('put','x',8),('get','x'),('undo','a'),('get','x')]),[8,1])
""",
        """from lib import Store, apply
def missing(fn, *args):
    try: fn(*args)
    except KeyError: return
    raise AssertionError
obj=object()
base={None:obj,'x':0,'y':None}
s=Store(base)
assert s.get('x',9)==0 and s.get('y',9) is None and s.get(None) is obj
s.drop('absent')
s.mark('A')
snap=s.snapshot()
s.drop('x')
s.put('x',7)
assert list(s.snapshot())==[None,'y','x'] and list(snap)==[None,'x','y']
snap.clear()
assert s.get(None) is obj
s.mark('a')
s.put('y',[])
s.mark('A')
s.drop(None)
s.mark('deep')
s.undo('A')
missing(s.release,'deep')
assert s.get(None) is obj and s.get('y')==[]
s.drop(None)
s.undo('A')
s.release('a')
missing(s.undo,'a')
assert s.get(None) is obj and s.get('x')==7 and s.get('y')==[]
s.undo('A')
assert s.snapshot()==base and list(s.snapshot())==[None,'x','y']
assert base=={None:obj,'x':0,'y':None}
out=apply(s,iter([('mark','q'),('put','x',12),('get','x'),('snapshot',),('drop','x'),('get','x','gone')]))
assert out[0]==12 and out[1]['x']==12 and out[1][None] is obj and out[2]=='gone'
assert apply(s,iter([]))==[]
missing(apply,s,iter([('release','A'),('drop',None),('mark','z'),('put',0,4),('undo','missing')]))
missing(s.undo,'z')
assert s.get('x','gone')=='gone' and s.get(None) is obj and s.get(0) is None
s.undo('q')
s.put(0,obj)
s.undo('q')
s.release('q')
s.undo('A')
assert s.snapshot()==base and s.get(None) is obj
""",
    ),
    "transfers": (
        """Repair plan(legs, origin, target, start, gap) for a finite timetable. Each leg is (unique_string_id, from_stop, to_stop, departure, arrival) with string stops, integer times and arrival strictly later than departure. Accept unsorted one-shot iterables without mutating inputs. The first departure must be at or after start. Each connection must depart at or after the previous arrival plus gap. Waiting is free. Return (earliest_arrival, tuple_of_ids) or None if unreachable. Among equally early arrivals prefer fewer legs, then lexicographically smallest ID tuple. If origin equals target return (start, ()). Validate all legs, even unreachable ones, and raise ValueError on duplicate IDs, nonpositive duration or negative gap, even for origin equals target. Also repair itinerary(legs, queries) returning a list of plan answers in input order for a one-shot iterable of (origin,target,start,gap) queries sharing the same one-shot timetable. Validate the timetable even with no queries. Avoid enumerating paths or recursion proportional to journey length.""",
        """def plan(legs, origin, target, start, gap):
    known={origin:(start,())}
    for key,a,b,dep,arr in legs:
        if a in known and known[a][0]+gap <= dep:
            option=(arr,known[a][1]+(key,))
            if b not in known or known[b]>option:
                known[b]=option
    return known.get(target)

def itinerary(legs, queries):
    return [plan(legs,*query) for query in queries]
""",
        """import unittest, lib
class Travel(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(lib.plan([], 'A','A',3,0),(3,()))
    def test_late_input(self):
        legs=[('b','B','C',5,7),('a','A','B',2,4)]
        self.assertEqual(lib.plan(legs,'A','C',2,1),(7,('a','b')))
""",
        """from lib import plan, itinerary
from random import Random
def reject(fn,*args):
    try: fn(*args)
    except ValueError: return
    raise AssertionError
a=[('early','s','a',0,1),('link','a','b',1,2),('z','s','b',0,4),('w','s','b',2,5),('last','b','t',5,6)]
assert plan(iter(a),'s','t',0,0)==(6,('w','last'))
assert plan(iter(a),'s','t',0,1)==(6,('z','last'))
assert plan(a,'s','b',0,0)==(2,('early','link'))
assert plan(a,'s','t',2,1) is None
assert itinerary(iter(a),iter([('s','t',2,0),('s','t',0,1),('t','s',0,0)]))==[(6,('w','last')),(6,('z','last')),None]
for bad in [[('bad','x','y',1,1)],[('bad','x','y',4,2)],[a[0],('early','x','t',4,6)]]:
    reject(plan,iter(bad),'s','s',0,0)
    reject(itinerary,iter(bad),iter([]))
reject(plan,[],'s','s',3,-1)
r=Random(104)
for _ in range(45):
    graph=[(str(i),r.choice('abc'),r.choice('abc'),d,d+r.randrange(1,5)) for i in range(10) for d in [r.randrange(-2,7)]]
    saved=graph.copy()
    queries=[('a','c',s,g) for s in (-4,0,3) for g in range(3)]
    def brute(u,t,s,g):
        best=[]
        def expand(x,available,ids):
            for k,a,b,d,e in graph:
                if a!=x or d<available: continue
                nxt=ids+(k,)
                if b==t: best.append((e,len(nxt),nxt))
                else: expand(b,e+g,nxt)
        expand(u,s,())
        if best:
            e,n,ids=min(best)
            return e,ids
    gold=[brute(*q) for q in queries]
    assert itinerary(iter(graph),iter(queries))==gold
    assert [plan(graph,*q) for q in queries]==gold and graph==saved
legs=[(str(i)+k,str(i),str(i+1),i,i+1) for i in range(1050) for k in ('a','b')]
assert plan(reversed(legs),'0','1050',0,0)==(1050,tuple(str(i)+'a' for i in range(1050)))
""",
    ),
    "wallclock": (
        """Fix occurrences(day, clock, zone) and schedule(start, stop, clocks, zone). day is a datetime.date, clock a naive datetime.time, zone an IANA key accepted by zoneinfo.ZoneInfo. Return a sorted list of all distinct UTC-aware datetime instants that display exactly that day and clock in that zone, ignoring clock.fold but preserving microseconds. Return both instants for an ambiguous time, none for a nonexistent local time. Do not assume a one-hour shift or that every local date exists. schedule takes aware datetime bounds in arbitrary zones and a one-shot iterable of naive times. Return a sorted unique list of matching UTC instants in the half-open absolute interval [start,stop), across all local days. Both folds count separately. Reject naive bounds, reversed intervals, or any clock with tzinfo set with ValueError even for empty ranges. Leave inputs unchanged. Generate candidates by date, never by stepping through seconds.""",
        """from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

def occurrences(day, clock, zone):
    return [datetime.combine(day,clock,ZoneInfo(zone)).astimezone(timezone.utc)]

def schedule(start, stop, clocks, zone):
    out=[]
    day=start.date()
    while day<=stop.date():
        for t in clocks:
            out.extend(x for x in occurrences(day,t,zone) if start<=x<=stop)
        day+=timedelta(days=1)
    return out
""",
        """import unittest, lib
from datetime import date, time, datetime, timezone
class Clock(unittest.TestCase):
    def test_ordinary(self):
        self.assertEqual(lib.occurrences(date(2024,1,2),time(9),'UTC'),[datetime(2024,1,2,9,tzinfo=timezone.utc)])
    def test_gap(self):
        self.assertEqual(lib.occurrences(date(2024,3,10),time(2,15),'America/New_York'),[])
""",
        """from lib import occurrences, schedule
from datetime import datetime,date,time,timedelta,timezone
from zoneinfo import ZoneInfo
z='America/New_York'
def utc(*args):return datetime(*args,tzinfo=timezone.utc)
def verify(got,want):
    assert got==want and all(x.tzinfo and x.utcoffset()==timedelta(0) for x in got)
for fold in (0,1):
    verify(occurrences(date(2024,11,3),time(1,23,14,89,fold=fold),z),[utc(2024,11,3,h,23,14,89) for h in (5,6)])
verify(occurrences(date(2011,12,30),time(11),'Pacific/Apia'),[])
verify(occurrences(date(2024,4,7),time(1,45),'Australia/Lord_Howe'),[utc(2024,4,6,14,45),utc(2024,4,6,15,15)])
a=datetime(2024,11,3,1,15,tzinfo=ZoneInfo(z))
b=a.replace(fold=1)
verify(schedule(a,b,iter([time(1,15)]),z),[utc(2024,11,3,5,15)])
ts=[time(0,0),time(1,30),time(2,30),time(1,30),time(23,40)]
for zone,first in [(z,utc(2024,3,9,5)),(z,utc(2024,11,2,2)),('Pacific/Apia',utc(2011,12,29,3)),('Asia/Kathmandu',utc(2024,1,1))]:
    end=first+timedelta(days=4)
    expected=[]
    for i in range(4*1440):
        t=first+timedelta(minutes=i)
        if t.astimezone(ZoneInfo(zone)).time() in ts: expected.append(t)
    verify(schedule(first.astimezone(timezone(timedelta(hours=11))),end.astimezone(timezone(timedelta(hours=-6))),iter(ts),zone),expected)
assert schedule(a,a,iter(ts),z)==[]
for fn,args in [(schedule,(b,a,[],z)),(schedule,(a.replace(tzinfo=None),b,[],z)),(schedule,(a,b.replace(tzinfo=None),[],z)),(schedule,(a,a,[time(tzinfo=timezone.utc)],z)),(occurrences,(a.date(),time(tzinfo=timezone.utc),z))]:
    try:fn(*args)
    except ValueError:pass
    else:raise AssertionError
""",
    ),
    "ruleset": (
        """Fix matches(pattern,path) and filter_paths(paths,rules) for a case-sensitive inventory. Patterns and paths are nonempty relative slash-separated strings. Empty segments, '.' and '..' segments raise ValueError. No normalization or escaping. Match the entire path. Within one segment '*' consumes zero or more characters and '?' exactly one, with all other characters literal including brackets and dots. A complete '**' segment consumes zero or more whole segments. Any other occurrence of consecutive stars in a pattern raises ValueError. Adjacent '**' segments are valid. filter_paths returns a list preserving input order and duplicates. Paths start excluded. Each rule is (include_boolean, pattern) and the last matching rule wins. Both arguments may be one-shot iterables. Validate all patterns and paths even if the opposite iterable is empty or a later rule overrides an earlier one. Avoid exponential backtracking and recursion proportional to path depth.""",
        """from fnmatch import fnmatchcase
def matches(pattern,path):
    return fnmatchcase(path,pattern)

def filter_paths(paths,rules):
    return [path for path in paths if any(include and matches(pattern,path) for include,pattern in rules)]
""",
        """import unittest, lib
class Paths(unittest.TestCase):
    def test_name(self):
        self.assertTrue(lib.matches('team/*.txt','team/a.txt'))
    def test_deep(self):
        self.assertTrue(lib.matches('team/**/doc','team/doc'))
    def test_exclusion(self):
        self.assertFalse(lib.matches('team/*','team/a/b'))
""",
        """from lib import matches, filter_paths
from itertools import product
from functools import lru_cache
def exact(p,q):
    @lru_cache(None)
    def go(i,j):
        if i==len(p):return j==len(q)
        if p[i]=='**':return go(i+1,j) or (j<len(q) and go(i,j+1))
        if j==len(q):return False
        a,b=p[i],q[j]
        def one(s,t):
            if not s:return not t
            if s[0]=='*':return any(one(s[1:],t[k:]) for k in range(len(t)+1))
            return bool(t) and (s[0]=='?' or s[0]==t[0]) and one(s[1:],t[1:])
        return one(a,b) and go(i+1,j+1)
    return go(0,0)
paths=['a','a/.x','a/b/z','a/[a]','a/[a]','a/α/z','a/z','a/α/zy','b/z']
rules=[(True,'a/**'),(False,'**/?/z'),(True,'**/b/*'),(False,'a/.?')]
assert filter_paths(iter(paths),iter(rules))==['a','a/b/z','a/[a]','a/[a]','a/α/zy','b/z']
for pat in product(('**','a','*a','?','[a]','.*','a*b'),repeat=3):
    for path in paths+['[a]/x/a','a/b/[a]','ax/aab/α','a/a/ab']:
        assert matches('/'.join(pat),path) is exact(pat,path.split('/'))
assert matches('a/**/b','a/'+'x/'*1500+'b')
assert not matches('**/'*24+'b','x/'*40+'z')
assert not matches('*a'*30+'z','a'*100)
for invalid in ('','a/','/a','x//z','x/.','..','./a','x/../b'):
    for fn,args in [(matches,(invalid,'a')),(matches,('**',invalid)),(filter_paths,([invalid],[])),(filter_paths,([] ,[(True,invalid)]))]:
        try:fn(*args)
        except ValueError:pass
        else:raise AssertionError
for invalid in ('x**y','***','a/**z','a/***b'):
    try:filter_paths(['a'],[(False,invalid),(True,'**')])
    except ValueError:pass
    else:raise AssertionError
""",
    ),
}
