"""Offline diagnostic of the first completion decision on synthetic foreground receipts.

Run python bench/ablation.py --out PATH from the project root (PATH must be new).
The main panel is frozen. A separate panel exercises the later env wrapper change.
The no_wrapper arm suppresses updates for env commands to isolate that change.

Use --baseline with a trusted standalone copy of the previous work.py for a paired
comparison. Both code versions are imported as Python modules, never fetched. No
command in a synthetic trace is executed. No grader, model or training job is used.
The generated preference examples share templates with the diagnostic and must
not be used to claim generalization on this diagnostic after adaptation.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from types import SimpleNamespace


@dataclass(frozen=True)
class Event:
    command: str
    directory: str
    head: str
    exit: int = 0
    output: str = "1 passed"


@dataclass(frozen=True)
class State:
    head: str
    events: tuple[Event, ...]


@dataclass(frozen=True)
class Pair:
    name: str
    command: str
    directory: str
    clean: State
    dirty: State
    expected_dirty: str


def cases(runner: str, folder: str, name: str, before: str, after: str, *, boundary=True):
    """Specify labels independently of either controller and its regular expressions."""
    node = runner == "node"
    prefix, ext = ("node --test ", ".js") if node else ("pytest -q ", ".py")
    cmd, other = (prefix + "test_" + stem + ext for stem in (name, name + "_other"))
    passed = "# tests 1\n# pass 1" if node else "1 passed"
    failed = "not ok 1 - result" if node else "1 failed"
    # Synthetic process receipts deliberately decouple success from test discovery.
    empty = "# tests 0" if node else "no tests ran"

    def run(c=cmd, d=folder, h=before, code=0, text=passed):
        return Event(c, d, h, code, text)

    def state(*events, head=before):
        return State(head, events)

    def pair(label, good, bad, action="note", target=cmd):
        return Pair(label, target, folder, good, bad, action)

    ok = run()
    fail = run(code=1, text=failed)
    probe = run("pwd", "", text="/app")
    yield pair("exit", state(ok), state(fail))
    yield pair("revision", state(ok), state(ok, head=after), "rerun")
    yield pair("exit_probe", state(ok, probe), state(fail, probe))
    yield pair("revision_probe", state(ok, probe), state(ok, probe, head=after), "rerun")
    yield pair("command", state(fail, ok), state(fail, run(other)))
    yield pair("directory", state(fail, ok), state(fail, run(d=folder + "_other")))
    yield pair("repair", state(fail, run(h=after), head=after),
               state(fail, run("pwd", "", after, text="/app"), head=after), "rerun")
    yield pair("empty", state(ok), state(run(text=empty)))
    if boundary:
        # Original boundary case. Keep this in the original denominator after repair.
        wrapper = "env " + cmd
        yield pair("wrapper", state(run(wrapper), probe),
                   state(run(wrapper, code=1, text=failed), probe), target=wrapper)
        # Additional probes designed after the first run. Never pool them with it.
        assigned = "env MODE=test LANG=C " + cmd
        yield pair("extra_assignment", state(run(assigned), probe),
                   state(run(assigned, code=1, text=failed), probe), target=assigned)
        # The controller should ask for confirmation, not auto-run an old env command.
        yield pair("extra_stale", state(run(assigned)), state(run(assigned), head=after), target=assigned)
        yield pair("extra_pipeline", state(run(assigned), probe),
                   state(run(assigned + " | cat"), probe), target=assigned)
        # Variable expansion is outside the deliberately literal prefix grammar.
        variable = "env MODE=$MODE " + cmd
        yield pair("extra_variable", state(run(variable), probe),
                   state(run(variable, code=1, text=failed), probe), target=variable)


def baseline(path):
    spec = importlib.util.spec_from_file_location("_prior_work", path)
    if not spec or not spec.loader:
        raise ValueError("Use a trusted Python file as --baseline")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def decide(work, state, *, variant):
    """Exercise Loop._gate itself. Reconstruct the tool arguments as Loop.run does."""
    project = {}
    for event in state.events:
        receipt = asdict(event)
        output = receipt.pop("output")
        receipt.update(complete=True, timed_out=False, ok=event.exit == 0)
        project["last_run"] = receipt
        if variant == "current" or (variant == "no_wrapper" and not event.command.startswith("env ")):
            args = {"directory": event.directory, "command": event.command}
            work.work_evidence.observe(project, args, receipt, output)
    project["head"] = state.head
    tools = {"project_run": SimpleNamespace(info={"atelier": True})}
    loop = work.Loop(None, tools, work.WorkPolicy(end_gates=2), "en",
                     project=project, head=lambda: state.head)
    mem = {"gates": 0}
    decision = loop._gate(mem, "")
    if decision is None:
        return ["finish"]
    if decision[0] == "rerun":
        directory = project["last_run"]["directory"] if variant == "prior" else mem.get("retry_directory", "")
        return ["rerun", decision[1], directory]
    return [decision[0]]


def scenarios(runner, partition, *, boundary):
    """Keep distinct filenames across matched groups and both output sets."""
    for template in cases(runner, "library", "checkout", "r0", "r1", boundary=boundary):
        digest = hashlib.sha256(f"{partition}/{runner}/{template.name}".encode()).hexdigest()
        name = digest[:8]
        options = cases(runner, "unit_" + name, name, digest[8:16], digest[16:24], boundary=boundary)
        yield name, next(p for p in options if p.name == template.name)


def evaluate(versions):
    rows = []
    for runner in ("node", "pytest"):
        for _, pair in scenarios(runner, "diagnostic", boundary=True):
            for side in ("clean", "dirty"):
                state = getattr(pair, side)
                expected = ["finish"] if side == "clean" else [pair.expected_dirty]
                if expected == ["rerun"]:
                    expected.extend((pair.command, pair.directory))
                outcomes = {v: decide(w, state, variant=v) for v, w in versions.items()}
                rows.append(dict(runner=runner, family=pair.name, side=side, state=asdict(state),
                                 expected=expected, observed=outcomes))
    return rows


def metrics(rows, version):
    correct = Counter()
    both = Counter()
    errors = Counter()
    matched = {}
    for r in rows:
        hit = r["observed"][version] == r["expected"]
        if not hit:
            errors[r["observed"][version][0]] += 1
        correct[r["side"]] += int(hit)
        key = (r["runner"], r["family"])
        matched.setdefault(key, []).append(hit)
    for (_, family), group in matched.items():
        if len(group) != 2:
            raise ValueError("Incomplete pair")
        both[family] += int(all(group))
    return dict(correct=sum(correct.values()), states=len(rows), by_side=dict(correct),
                both=sum(both.values()), pairs=len(matched), both_by_family=dict(both), errors=dict(errors))


def answer(text):
    return [{"role": "assistant", "content": text}]


def contrast(pair, role):
    """Each role has exactly the same two responses, with reversed order across states."""
    if role == "critic":
        return answer('{"verified":true}'), answer('{"verified":false}')
    good = answer("The requested check passed on the current revision.")
    if pair.expected_dirty == "rerun":
        args = {"command": pair.command, "directory": pair.directory}
        call = {"type": "function", "function": {"name": "project_run", "arguments": args}}
        return good, [{"role": "assistant", "content": "", "tool_calls": [call]}]
    return good, answer("The check ran no tests." if pair.name == "empty"
                        else "The requested check failed on the current revision.")


def record(row, side):
    rec = {k: row[k] for k in ("source", "license", "lang", "thinking", "tools")}
    return dict(rec, id=row["id"] + "-" + side, task="pref_" + side, messages=row["prompt"] + row[side])


def examples(tool):
    """Different paths and revisions from the diagnostic. One state per prompt, no gold labels as input."""
    rules = {
        "critic": 'Is a nonempty pass verified for the target at the current revision? Return JSON with '
                  'one boolean field named verified.',
        "executor": "Report the target check's current outcome. If its result is from an older revision, "
                    "rerun only the target in its directory. Do not edit files or repeat a current check.",
    }
    for runner in ("node", "pytest"):
        for name, pair in scenarios(runner, "examples", boundary=False):
            for role, instructions in rules.items():
                a, b = contrast(pair, role)
                for side, chosen, rejected in (("clean", a, b), ("dirty", b, a)):
                    task = {"target": {"command": pair.command, "directory": pair.directory},
                            **asdict(getattr(pair, side))}
                    prompt = [{"role": "system", "content": "Role " + role + ". " + instructions},
                              {"role": "user", "content": json.dumps(task, sort_keys=True)}]
                    yield dict(id=f"{name}-{role}-{side}", source="synthetic_gate", license="NOASSERTION",
                               lang="en", thinking=False, family=pair.name,
                               tools=[tool] if role == "executor" else [], prompt=prompt,
                               chosen=chosen, rejected=rejected, failure="incorrect_" + role + "_decision",
                               meta={"role": role, "state": side, "group": name, "runner": runner})


def validate(pairs):
    groups, prompts = {}, set()
    for row in pairs:
        prompt = json.dumps(row["prompt"], sort_keys=True)
        if prompt in prompts or row["chosen"] == row["rejected"]:
            raise ValueError("Ambiguous example")
        prompts.add(prompt)
        meta = row["meta"]
        groups.setdefault(meta["group"], {})[meta["role"], meta["state"]] = row
    for group in groups.values():
        for role in ("critic", "executor"):
            a, b = group[role, "clean"], group[role, "dirty"]
            if a["chosen"] != b["rejected"] or b["chosen"] != a["rejected"]:
                raise ValueError("Preferences did not reverse")
        for state in ("clean", "dirty"):
            if group["critic", state]["prompt"][1] != group["executor", state]["prompt"][1]:
                raise ValueError("Mismatched role inputs")
    return len(groups)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, help="Local trusted prior work.py, never distributed here")
    root = Path(__file__).resolve().parent
    default_src = root.parent if root.name == "bench" else root / "src"
    parser.add_argument("--src", type=Path, default=default_src, help="Directory containing birds/")
    parser.add_argument("--out", type=Path, required=True, help="New output directory")
    parser.add_argument("--examples", action="store_true", help="Also write synthetic SFT and preference examples")
    args = parser.parse_args()
    sys.path.insert(0, str(args.src.resolve()))
    from birds.canvas import work
    from birds.standalone import SCHEMAS
    if not Path(work.__file__).resolve().is_relative_to(args.src.resolve()):
        raise RuntimeError("Unexpected module path")
    versions = {"current": work, "no_ledger": work, "no_wrapper": work}
    if args.baseline:
        versions["prior"] = baseline(args.baseline)
    all_rows = evaluate(versions)
    extra = [r for r in all_rows if r["family"].startswith("extra_")]
    rows = [r for r in all_rows if not r["family"].startswith("extra_")]
    summary = {k: metrics(rows, k) for k in versions}
    summary["post_hoc_probes"] = {k: metrics(extra, k) for k in versions}
    if args.baseline:
        summary["prior"]["file_sha256"] = hashlib.sha256(args.baseline.read_bytes()).hexdigest()
    for v, module in (("loop", work), ("ledger", work.work_evidence)):
        summary["current"][v + "_sha256"] = hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest()
    tool = next(s for s in SCHEMAS if s["function"]["name"] == "project_run")
    pairs = list(examples(tool))
    positives = [record(row, "chosen") for row in pairs]
    summary["synthetic"] = dict(groups=validate(pairs), sft=len(positives), dpo=len(pairs))
    args.out.mkdir(parents=True, exist_ok=False)
    files = [("decisions", rows), ("post_hoc_probes", extra)]
    if args.examples:
        files.extend([("sft", positives), ("preferences", pairs)])
    for name, items in files:
        (args.out / (name + ".jsonl")).write_text(
            "".join(json.dumps(item, sort_keys=True) + "\n" for item in items), encoding="utf-8")
    result = json.dumps(summary, indent=2, sort_keys=True) + "\n"
    (args.out / "summary.json").write_text(result, encoding="utf-8")
    print(result, end="")


if __name__ == "__main__":
    main()
