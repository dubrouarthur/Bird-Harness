"""Original graph and scheduling exercises. Only the first three fields enter the model's workspace."""

tasks = {
    "bridges": (
        """Fix bridges(edges) for an undirected multigraph. Each input pair has integer vertex labels (possibly negative or sparse). Return an increasing list of zero-based input edge indices whose INDIVIDUAL removal increases the number of connected components. Retain all original vertices when considering removals. Support disconnected components, self-loops, repeated edges in either orientation and a one-shot iterable. Do not mutate the input. Use linear expected time and space, and support chains of 10,000 vertices without changing the recursion limit.""",
        """def bridges(edges):
    degree = {}
    for a, b in edges:
        degree[a] = degree.get(a, 0) + 1
        degree[b] = degree.get(b, 0) + 1
    return [i for i, (a, b) in enumerate(edges) if min(degree[a], degree[b]) == 1]
""",
        """import unittest, lib

class Smoke(unittest.TestCase):
    def test_triangle(self):
        self.assertEqual(lib.bridges([(1, 2), (2, 3), (3, 1)]), [])
    def test_middle(self):
        self.assertEqual(lib.bridges([(0, 1), (1, 2), (2, 3)]), [0, 1, 2])
""",
        """from lib import bridges as f
import sys
assert f(iter([])) == []
a = [(0, 0), (8, 9), (9, 8), (-7, 0), (9, 20), (20, 80), (80, 20), (-7, -7), (10**22, 8)]
old = a.copy()
assert f(a) == [3, 4, 8] and a == old
assert f(iter(a)) == [3, 4, 8]
a = [(2, 4), (0, 1), (1, 2), (4, 5), (5, 6), (6, 4), (2, 0), (8, 9), (1, 10), (11, 10)]
assert f(iter(a)) == [0, 7, 8, 9]
assert f(iter([(1, 2), (1, 2), (1, 2)])) == []
limit = sys.getrecursionlimit()
chain = [(i, i+1) for i in range(9999)]
assert f(iter(chain)) == list(range(9999))
assert f(iter(chain + [(9999, 0)])) == []
assert sys.getrecursionlimit() == limit
""",
    ),
    "fare": (
        """Repair fare(edges, start, end). Directed edges (source, destination, price) use string station names and nonnegative integer prices. A journey may pay price // 2 on at most ONE edge, paying full price elsewhere. Choose the least total cost, then fewest edges, then lexicographically smallest sequence of station names using Python string order. Return (cost, list_of_stations) including both endpoints, None if unreachable, or (0, [start]) when start equals end, even for an empty graph. Support zero-cost cycles, parallel edges, arbitrary precision and a one-shot input without mutation. Do not enumerate all paths.""",
        """def fare(edges, start, end):
    if start == end:
        return 0, [start]
    for a, b, p in edges:
        if a == start and b == end:
            return p // 2, [a, b]
    return None
""",
        """import unittest, lib

class Smoke(unittest.TestCase):
    def test_direct(self):
        self.assertEqual(lib.fare([('a', 'b', 9)], 'a', 'b'), (4, ['a', 'b']))
    def test_connection(self):
        edges = [('a', 'z', 25), ('a', 'b', 3), ('b', 'z', 12)]
        self.assertEqual(lib.fare(edges, 'a', 'z'), (9, ['a', 'b', 'z']))
""",
        """from lib import fare as f
assert f(iter([]), 'x', 'x') == (0, ['x'])
assert f([('end', 'start', 0)], 'start', 'end') is None
a = [('b','b',0), ('b','a',0), ('a','b',0), ('b','c',21), ('a','c',21), ('a','c',25)]
old = a.copy()
assert f(a, 'a', 'c') == (10, ['a','c']) and a == old
a = [('s','b',4),('s','a',4),('b','d',4),('a','z',4),('d','t',8),('z','t',8),('s','t',26)]
for seq in (a, a[::-1]):
    assert f(iter(seq), 's','t') == (12, ['s','a','z','t'])
assert f(iter(a + [('s','t',25)]),'s','t') == (12, ['s','t'])
assert f(iter([('s','a',9),('s','a',3),('a','t',101)]),'s','t') == (53, ['s','a','t'])
assert f([('s','a',101),('a','t',3)],'s','t') == (53, ['s','a','t'])
assert f([('s','a',0),('a','s',0),('a','t',0)],'s','t') == (0, ['s','a','t'])
assert f([('s','a',10**30+1),('a','t',1)],'s','t') == (5*10**29+1, ['s','a','t'])
nodes = [['s']] + [[str(i)+'b', str(i)+'a'] for i in range(28)] + [['t']]
edges = ((a, b, 2) for left, right in zip(nodes, nodes[1:]) for a in left for b in right)
assert f(edges, 's', 't') == (57, ['s']+[str(i)+'a' for i in range(28)]+['t'])
""",
    ),
    "roster": (
        """Implement roster(jobs) for a single machine. Each integer triple (start, end, reward) occupies [start, end). Jobs may touch but cannot overlap. Reject any start >= end with ValueError, even on an unprofitable job. Choose a subset maximizing total reward, then minimizing job count, then minimizing the lexicographic sequence of original zero-based input indices in EXECUTION order. Return (reward, list_of_indices) in that order. Selecting no jobs is allowed. Times and rewards may be negative. Support duplicates, one-shot inputs and large integer rewards without mutation. Avoid enumerating all subsets.""",
        """def roster(jobs):
    chosen = []
    total = 0
    free = None
    for i, (a, b, reward) in sorted(enumerate(jobs), key=lambda item: item[1][1]):
        if free is None or free <= a:
            chosen.append(i)
            total += reward
            free = b
    return total, chosen
""",
        """import unittest, lib

class Smoke(unittest.TestCase):
    def test_touch(self):
        self.assertEqual(lib.roster([(1, 2, 4), (0, 1, 2)]), (6, [1, 0]))
    def test_tradeoff(self):
        self.assertEqual(lib.roster([(0, 1, 3), (0, 2, 7), (1, 2, 2)]), (7, [1]))
""",
        """from lib import roster as f
assert f(iter([])) == (0, [])
assert f([(-4,-1,-1),(2,3,0)]) == (0, [])
a = [(7,10,3),(-4,0,2),(0,7,5),(-4,7,7),(0,10,8),(11,12,-3)]
old = a.copy()
assert f(a) == (10, [1,4]) and a == old
assert f(iter(a + [(-4,10,10)])) == (10, [6])
a = [(5,8,7), (0,4,3), (0,3,3), (3,8,7), (5,8,7)]
assert f(iter(a)) == (10,[1,0])
assert f([(9,11,1),(-2,3,5),(0,2,5),(3,9,4),(0,2,5)]) == (10,[1,3,0])
assert f([(0,1,10**30),(1,2,1),(0,2,10**30)]) == (10**30+1,[0,1])
for job in [(1,1,-2), (4,3,0)]:
    try: f(iter([(0,5,10),job]))
    except ValueError: pass
    else: raise AssertionError
assert f((i,i+2,1) for i in range(80)) == (40,list(range(0,80,2)))
""",
    ),
    "alarms": (
        """Fix alarm(streams, n). A stream (first, period, count) fires at integer times first + k*period for k starting at 0. count is the number of firings or None for an infinite stream. Each firing is a separate event. Order by time ascending, then by original zero-based stream index ascending. Return (time, stream_index) of the ONE-based nth event, or None when there are too few. Raise ValueError for n <= 0, any period <= 0, or any negative count, even for unused streams. Support negative first times, one-shot inputs and arbitrary-size integers. Do not mutate input or iterate through the events one at a time. n may exceed 10**25.""",
        """def alarm(streams, n):
    events = []
    for i, (first, period, count) in enumerate(streams):
        events.append((first, i))
    events.sort()
    if n <= len(events):
        return events[n - 1]
""",
        """import unittest, lib

class Smoke(unittest.TestCase):
    def test_first(self):
        self.assertEqual(lib.alarm([(9, 2, 2), (1, 3, 5)], 1), (1, 1))
    def test_repeat(self):
        self.assertEqual(lib.alarm([(1, 2, 4), (9, 3, 1)], 3), (5, 0))
""",
        """from lib import alarm as f
assert f(iter([]), 2) is None
a = [(0, 3, 0), (-8, 4, 3), (-4, 2, 3), (-4, 1, 1), (-8, 8, 2)]
old = a.copy()
expected = [(-8,1), (-8,4), (-4,1), (-4,2), (-4,3), (-2,2), (0,1), (0,2), (0,4), None]
for n,z in enumerate(expected,1):
    assert f(iter(a),n) == z and f(a,n) == z and a == old
big = 10**29
assert f([(3,2,None),(3,2,None),(3,2,None)],3*big+2) == (3+2*big,1)
assert f([(-big, 1, big),(-big, 3, None)],4) == (-big+2,0)
assert f([(0, 3, big),(big*3-3, 2, None)],big+1) == (3*big-3,1)
assert f([(-big**2, big+3, big)],big) == (-big**2+(big-1)*(big+3),0)
assert f([(1,2,0)],1) is None
for items,n in [([],0),([], -1), ([(1,2,None),(0,0,0)],1), ([(1,-1,None)],2), ([(1,3,-1)],2)]:
    try: f(iter(items),n)
    except ValueError: pass
    else: raise AssertionError
""",
    ),
}
