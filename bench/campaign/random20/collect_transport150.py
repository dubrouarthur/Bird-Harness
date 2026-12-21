"""Read-only, offline snapshots of the four transport arms. Never emit ledger rows.

Before dispatch, independently pin the exact bytes of a JSON manifest with
transport=150, version, revision, arms (a list of names from ARMS) and sources
(alias -> reviewed host126 SHA256). preflight() verifies the three original
scripts in memory and returns only the expected transformed command hashes.

After job allocation, pin a separate JSON registry with manifest_sha256 and
jobs (arm -> alias -> public job ID). Supply filtered records keyed by job ID,
each containing command_sha256 measured from the actual job and lines (a JSON
array of host records). The caller must acquire the records and command hash
from that job. This module cannot authenticate a provider or dispatch anything.
Regenerate the snapshot from the complete inputs, never append to receipts89.
"""

import hashlib
import re

from random20 import collect139 as base
from random20 import collect147, transport150

ARMS = {
    "control": (False, False),
    "counters": (True, False),
    "deadline": (False, True),
    "both": (True, True),
}
LABEL = "profile150transport"


def _pinned(raw, digest, fields):
    base.need(
        type(raw) is bytes and hashlib.sha256(raw).hexdigest() == digest,
        "unapproved manifest or registry",
    )
    obj = base.parse(raw)
    base.need(type(obj) is dict and set(obj) == fields, "invalid manifest or registry")
    return obj


def preflight(manifest, sources, *, expected_sha256):
    plan = _pinned(
        manifest,
        expected_sha256,
        {"transport", "version", "revision", "arms", "sources"},
    )
    version, revision, arms = plan["version"], plan["revision"], plan["arms"]
    base.need(
        base.number(plan["transport"]) == 150
        and base.number(version) > 0
        and type(revision) is str
        and re.fullmatch("[0-9a-f]{40}", revision)
        and base.ledger.PILOTS.get(version, revision) == revision
        and all(k == version or v != revision for k, v in base.ledger.PILOTS.items()),
        "invalid version or revision",
    )
    base.need(
        type(arms) is list
        and arms
        and all(type(a) is str and a in ARMS for a in arms)
        and len(arms) == len(set(arms))
        and type(sources) is dict
        and type(plan["sources"]) is dict
        and set(sources) == set(plan["sources"]) == set(base.JOBS),
        "invalid arms or sources",
    )
    hashes = {arm: {} for arm in arms}
    seen = set()
    for alias, source in sources.items():
        for arm in arms:
            counters, deadline = ARMS[arm]
            script = transport150.install(
                source,
                expected_sha256=plan["sources"][alias],
                counters=counters,
                deadline=deadline,
            )
            slots = " ".join(map(str, base.JOBS[alias][1]))
            header = transport150._PROFILE.search(source)
            base.need(
                header["v"] == str(version)
                and f'revision="{revision}"' in header[0]
                and (header["network"] == "online") == (alias == "343")
                and re.findall(r"^for slot in .*", source, re.MULTILINE)
                == [f"for slot in {slots}; do"],
                "launcher differs from manifest",
            )
            digest = hashlib.sha256(script.encode()).hexdigest()
            base.need(digest not in seen, "duplicate launcher")
            seen.add(digest)
            hashes[arm][alias] = digest
    return hashes


def _registry(raw, digest, manifest_sha256, hashes):
    obj = _pinned(raw, digest, {"manifest_sha256", "jobs"})
    jobs = obj["jobs"]
    base.need(
        obj["manifest_sha256"] == manifest_sha256
        and type(jobs) is dict
        and set(jobs) == set(hashes),
        "registry binding",
    )
    used = {value[0] for value in base.JOBS.values()}
    used.update(
        base.parse((base.ledger.HERE / "run147.json").read_bytes())["jobs"].values()
    )
    used.update(
        r.get("profile_job")
        for r in base.parse((base.ledger.HERE / "receipts89.json").read_bytes())
    )
    for assignments in jobs.values():
        base.need(
            type(assignments) is dict and set(assignments) == set(base.JOBS),
            "registry schedule",
        )
        for job in assignments.values():
            base.need(
                type(job) is str
                and re.fullmatch("[0-9a-f]{24}", job)
                and job not in used,
                "repeated or invalid job",
            )
            used.add(job)
    return jobs


def _lines(record, digest, arm, campaign):
    base.need(
        type(record) is dict
        and set(record) == {"command_sha256", "lines"}
        and record["command_sha256"] == digest
        and type(record["lines"]) is list,
        "unbound job command",
    )
    counters, deadline = ARMS[arm]
    for line in record["lines"]:
        base.need(type(line) is str and "\n" not in line and "\r" not in line, "line")
        kind, _, body = line.partition(" ")
        if not kind.startswith("profile"):
            yield line
            continue
        base.need(kind == LABEL, "unexpected profile")
        data = base.parse(body)
        base.need(type(data) is dict, "profile object")
        slot = base.number(data.get("slot"))
        base.need(1 <= slot <= 20, "invalid slot")
        header = base.profile(slot, campaign=campaign)
        expected = dict(header, transport=150, counters=counters, deadline=deadline)
        base.need(base.canonical(data) == base.canonical(expected), "arm profile")
        # Only after matching the complete protocol record, delegate to the
        # unchanged meter, pin, suite, incident, postgrade and verdict checks.
        yield f"profile{campaign.version} " + base.canonical(header)


def collect(inputs, *, manifest, manifest_sha256, sources, registry, registry_sha256):
    hashes = preflight(manifest, sources, expected_sha256=manifest_sha256)
    plan = base.parse(manifest)
    jobs = _registry(registry, registry_sha256, manifest_sha256, hashes)
    base.need(
        type(inputs) is dict
        and set(inputs)
        <= {j for assignment in jobs.values() for j in assignment.values()},
        "unknown job",
    )
    results = {}
    common = set(range(1, 21))
    for arm, assignment in jobs.items():
        campaign = base.Campaign(
            plan["version"],
            plan["revision"],
            {alias: (job, base.JOBS[alias][1]) for alias, job in assignment.items()},
            collect147.TELEMETRY,
        )
        logs = {
            alias: list(_lines(inputs[job], hashes[arm][alias], arm, campaign))
            for alias, job in assignment.items()
            if job in inputs
        }
        rows, audit = base.collect(logs, [], campaign=campaign)
        graded = {}
        for row in rows:
            counts = row.get("counters", {})
            base.need(
                sum(v for k, v in counts.items() if k.startswith("refused_"))
                == counts.get("runs_refused", 0),
                "refusal breakdown",
            )
            # Omit the historic receipt identity and reward schema entirely.
            graded[str(row["slot"])] = {
                "solved": bool(row["reward"]),
                **{
                    k: row[k]
                    for k in (
                        "calls",
                        "nano",
                        "input",
                        "output",
                        "elapsed",
                        "stop",
                        "maxctx",
                        "counters",
                        "postgrade_classes",
                        "ctrf",
                        "f2p_total",
                        "f2p_passed",
                        "p2p_total",
                        "p2p_passed",
                    )
                    if k in row
                },
            }
        common.intersection_update(audit["graded_slots"])
        results[arm] = {
            "jobs": assignment,
            "graded": graded,
            "graded_nano": audit["graded_nano"],
            "ungraded_observed_nano": audit["ungraded_observed_nano"],
            "pending": audit["ungraded"],
            "no_profile": audit["no_profile"],
        }
    return {
        "protocol": LABEL,
        "rankable": False,
        "manifest_sha256": manifest_sha256,
        "registry_sha256": registry_sha256,
        "version": plan["version"],
        "revision": plan["revision"],
        "arms": results,
        "paired_slots": sorted(common) if len(results) >= 2 else [],
    }
