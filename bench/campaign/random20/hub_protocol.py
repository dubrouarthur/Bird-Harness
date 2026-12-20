"""Check a local Harness Hub checkout without executing any of its code or starting an evaluation."""
import argparse
import ast
import hashlib
import json
from pathlib import Path

REVISION = "b440a1d965b6a02f991521321de96a6c56d5c76d"
FILES = {
    "data/community_light.json": "28d415ca956dbf92d650c1ba698a802a2f34dfe43aa01dc2ccf78c2f3979ba4c",
    "community_eval.py": "777433e3858d51e3f85155f4aede174b4259f3bd493483153c2922337b0acc3f",
    "scoring.py": "1143a55a819a9aadc21fe394383c9d9f81e7a7dd0886c4587e0cd3440f33423d",
}


def constant(data, name):
    for node in ast.parse(data).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise ValueError(f"Missing {name}")


def protocol(root):
    sources = {}
    for path, expected in FILES.items():
        data = (root / "hlb" / path).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"{path} differs from {REVISION}. Review before making comparisons.")
        sources[path] = data
    selection = json.loads(sources["data/community_light.json"])
    community = sources["community_eval.py"]
    scoring = sources["scoring.py"]
    light = [(row["model"], row["effort"]) for row in selection["setups"]]
    full = constant(community, "FULL_SETUPS")
    qwen = ("Qwen/Qwen4-35B-A3B-FP8", "high")
    from random20 import draw
    draw.check()
    counts = {k: len(v) for k, v in selection["tasks"].items()}
    complete = sum(n for n, _ in draw.SIZES.values())
    if len(light) != 3 or qwen in light or qwen not in full or len(full) != 7 or complete != 195:
        raise ValueError("Review changed model or task coverage")
    return dict(revision=REVISION, light_version=selection["version"], tasks=counts,
                light_trials=len(light) * sum(counts.values()) * selection["attempts"],
                light_has_qwen=qwen in light, full_setups=len(full), all_trials=complete * 3 * len(full),
                qwen_trials=complete * 3, contributor_headroom_usd=constant(community, "HEADROOM_USD"),
                accuracy_weight=constant(scoring, "OVERALL_DEFAULT_WEIGHT"),
                resamples=constant(scoring, "BOOTSTRAP_RESAMPLES"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    print(json.dumps(protocol(parser.parse_args().checkout), indent=2))
