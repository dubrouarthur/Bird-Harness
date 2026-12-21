"""Offline-only transform for an independently pinned host126 Qwen launcher.

Pass the reviewed source digest from the experiment manifest. Never compute the
expected digest from the untrusted input at the point of installation. Each arm,
including the unchanged control, uses a dedicated profile. No submission, model
call, grader or ledger operation occurs here.
"""

import hashlib
import inspect
import re
import textwrap

if __package__:
    from .transport132 import HISTORICAL
    from .wire115 import WIRE_ROUTE, trial_reply
else:
    from transport132 import HISTORICAL
    from wire115 import WIRE_ROUTE, trial_reply


_PROFILE = re.compile(
    r'^log\("profile(?P<v>[1-9][0-9]*)",json\.dumps\(dict\(slot=int\(sys\.argv\[1\]\),'
    r'v=(?P=v),revision="[0-9a-f]{40}",model=MODEL,effort="high",host=126,'
    r'network="(?P<network>loopback|online)",cap_nano=CAP\)\)\)$',
    re.MULTILINE,
)
_ALARM = "  signal.alarm(int(limit))"
_SESSION = (
    "  signal.signal(signal.SIGALRM,expired)\n" + _ALARM + "\n  try:\n"
    "   with tempfile.TemporaryDirectory() as d:\n"
    "    outcome=cli.session(task,model=MODEL,effort='high',transport=ask,"
    "prefix=['runner'],external_limits=True,\n"
    "     trajectory=P(d)/'t.json',context_window=1048576,max_output_tokens=393216"
)


def _check(source, expected_sha256):
    if (
        type(source) is not str
        or type(expected_sha256) is not str
        or hashlib.sha256(source.encode()).hexdigest() != expected_sha256
    ):
        raise ValueError("launcher digest mismatch")

    match = _PROFILE.search(source)
    if (
        not match
        or any(
            s in source
            for s in (
                "\r",
                "\0",
                "transport150",
                "profile150transport",
                "delivery_deadline",
                "deadline150",
                "trial_reply",
                "WIRE_ROUTE",
                "project132",
            )
        )
        or source.count("signal.alarm(") != 2
        or any(
            source.count(s) != 1
            for s in (
                'log("profile',
                "host=126",
                "MODEL=",
                "CAP=",
                "RESERVE=",
                "def evaluate(",
                "def ask(",
                "settle(previous_charge",
                "m['nano']+=",
                HISTORICAL,
                "signal.signal(",
                "cli.session(",
                "transport=ask",
            )
        )
    ):
        raise ValueError("unexpected launcher or already installed")

    ds = match["network"] == "loopback"
    cap = 1_650_000_000 if ds else 1_100_000_000
    session = _SESSION + (",**defaults)" if ds else ")")
    # Match complete, ordered lines in the reviewed launcher. The meter is
    # upstream of the projection. No treatment can run before settlement.
    pos = 0
    for block in (
        f"MODEL={WIRE_ROUTE!r}",
        f"CAP={cap}\nRESERVE=170000000",
        match[0],
        "def evaluate(slot,v,worker,task,limit" + (",defaults):" if ds else "):"),
        (
            "  def ask(data,timeout):\n"
            "   assert data[\"model\"]==MODEL and data['reasoning_effort']=='high'"
        ),
        (
            f"   if d.get('model','').lower()!={WIRE_ROUTE.split(':')[0].lower()!r}:raise Incident('model')\n"
            "   u=d.get('usage',{})\n"
            "   if u.get('cost') is None:raise Incident('usage')\n"
            "   settle(previous_charge,u['cost'])"
        ),
        "   m['nano']+=round(Decimal(str(u['cost']))*1000000000)",
        HISTORICAL + "\n" + session,
        "  finally:signal.alarm(0)",
    ):
        offset = source.find("\n" + block + "\n", pos)
        if offset < 0:
            raise ValueError("unrecognized launcher structure")
        pos = offset + len(block) + 1
    return match[0], session


def install(source, *, expected_sha256, counters, deadline):
    """Return one of four isolated protocol variants as text. Never execute it."""
    if type(counters) is not bool or type(deadline) is not bool:
        raise ValueError("choose both experimental switches explicitly")
    profile, session = _check(source, expected_sha256)

    # Keep the actual host, revision, version and network. Legacy readers must
    # fail closed even for the control arm with both switches disabled.
    label = profile.replace(profile.split(",", 1)[0], 'log("profile150transport"', 1)
    label = label[:-3] + f",transport=150,counters={counters},deadline={deadline})))"
    result = source.replace(profile, label, 1)
    if counters:
        # wire115 returns precisely role/content/tool_calls plus validated
        # counters. transport132.project132 would add a legacy-call marker.
        definition = textwrap.indent(inspect.getsource(trial_reply), "   ")
        projection = (
            f"   WIRE_ROUTE={WIRE_ROUTE!r}\n"
            + definition
            + "   return trial_reply(d, wired=True)"
        )
        result = result.replace(HISTORICAL, projection, 1)
    if deadline:
        # Match the alarm's integer duration and monotonic clock. The hint is
        # sampled just before arming, never reset on retry or on session entry.
        changed = session.replace(
            _ALARM, "  deadline150=time.monotonic()+int(limit)\n" + _ALARM, 1
        ).replace(
            "external_limits=True,",
            "external_limits=True,delivery_deadline=deadline150,",
            1,
        )
        result = result.replace(session, changed, 1)
    return result
