"""Check HF loopback parity using isolated base and reference controls.

From this directory use Python 3.12 with huggingface_hub==2.8.0 and httpx.
HF_TOKEN is consumed by the orchestrator and never passed to either sandbox.
No inference, agent code or user files. Creates three billed CPU sandboxes.
"""

import argparse
import concurrent.futures
import contextlib
import hashlib
import json
import os
import re
import subprocess
import tempfile
import tomllib
from pathlib import Path as P

from net110 import offline_policy, validate_controls

REVISION = "0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea"


def log(*a):
    print(*a, flush=True)


def spec(slot):
    if slot not in (12, 18):
        raise ValueError("This diagnostic is for the two local-service cases")
    task = {
        12: "eicrud-keyset-pagination-cursor",
        18: "ofetch-per-origin-circuit-breaker",
    }[slot]
    p = root / "tasks" / task
    c = tomllib.loads((p / "task.toml").read_text())
    if any(c[k]["network_mode"] != "no-network" for k in ("agent", "verifier")):
        raise ValueError("Unexpected network policy")
    return p, c


def runbox(box, c, **kw):
    r = box.run(c, check=False, **kw)
    if r.exit_code != 0:
        raise RuntimeError(f"worker {r.exit_code} {str(r.stderr)[-230:]}")
    return r.stdout


env = {
    "APP_DIR": "/tmp/app",
    "TESTS_DIR": "/tmp/tests",
    "VERIFIER_DIR": "/tmp/logs/verifier",
    "ARTIFACTS_DIR": "/tmp/logs/artifacts",
}


@contextlib.contextmanager
def swe(tag, slot, side):
    _p, conf = spec(slot)
    with Sandbox.create(
        image=conf["environment"]["docker_image"],
        token=TOKEN,
        network=network,
        flavor="cpu-basic",
        labels={"bird": tag, "part": side, "slot": str(slot)},
        idle_timeout=600,
        start_timeout=300,
    ) as b:
        cmd = """set -eu
test -z "${HF_TOKEN:-}"
mkdir /tmp/app; if [ -e /app/.pdm-build ]; then cd /app; tar --exclude=./.pdm-build -cf - . | tar -xf - -C /tmp/app;else cp -R /app/. /tmp/app/;fi
cd /tmp/app
test -w .git
test -x "$(command -v python3)"
git rev-parse HEAD
git status --porcelain --untracked-files=no |head -5
"""
        status = runbox(b, cmd, timeout=240).strip()
        if not re.fullmatch("[a-f0-9]{40}", status) or not status.startswith(
            conf["metadata"]["base_commit_hash"]
        ):
            raise RuntimeError("invalid base " + status[:68])
        if slot == 18:
            npm = runbox(
                b,
                [
                    "node",
                    "-p",
                    "require('./package.json').packageManager||require('/usr/lib/node_modules/pnpm/package.json').version",
                ],
                cwd="/tmp/app",
            ).strip()
            log("manager", slot, npm[:36])
            ver = re.fullmatch(
                r"(?:pnpm@)?([0-9]+\.[0-9]+\.[0-9]+)(?:\+sha[0-9]+\.[0-9a-f]+)?", npm
            )[1]
            origin = "https://registry.npmjs.org/pnpm"
            digest = (
                httpx.get(origin + "/" + ver)
                .raise_for_status()
                .json()["dist"]["integrity"]
            )
            packet = (
                httpx.get(origin + "/-/pnpm-" + ver + ".tgz").raise_for_status().content
            )
            import base64

            assert (
                digest
                == "sha512-"
                + base64.b64encode(hashlib.sha512(packet).digest()).decode()
            )
            if "+sha512." in npm:
                assert hashlib.sha512(packet).hexdigest() == npm.split("+sha512.")[1]
            b.files.write("/tmp/pnpm.tar.gz", packet)
            runbox(
                b,
                "mkdir -p $HOME/.cache/node/corepack/v1/pnpm/"
                + ver
                + ";tar xzf /tmp/pnpm.tar.gz -C $HOME/.cache/node/corepack/v1/pnpm/"
                + ver
                + " --strip-components=1",
            )
            b.files.write("/tmp/reg", "")
            shell = (
                "set -e;dir=$HOME/.cache/node/corepack/v1/pnpm/"
                + ver
                + "; printf '%s' '"
                + json.dumps(
                    {
                        "locator": {"name": "pnpm", "reference": ver},
                        "bin": {"pnpm": "./bin/pnpm.cjs", "pnpx": "./bin/pnpx.cjs"},
                        "hash": "sha512." + hashlib.sha512(packet).hexdigest(),
                    }
                )
                + '\' > "$dir/.corepack";COREPACK_ENABLE_NETWORK=0 corepack pnpm --version; npm_config_manage_package_manager_versions=false pnpm --version'
            )
            log("offline", slot, runbox(b, shell, cwd="/tmp/app", timeout=30)[:70])
            runbox(
                b,
                'mkdir -p "$HOME/.local/bin"; ln -sf "$HOME/.cache/node/corepack/v1/pnpm/'
                + ver
                + '/bin/pnpm.cjs" "$HOME/.local/bin/pnpm"; command -v pnpm; pnpm --version',
                cwd="/tmp/app",
                timeout=15,
            )

        yield b


def grade(tag, slot, patch):
    p, conf = spec(slot)
    with swe(tag, slot, "verify") as b:
        runbox(b, "mkdir -p /tmp/tests /tmp/logs/verifier /tmp/logs/artifacts")
        b.files.write("/tmp/logs/artifacts/model.patch", patch)
        for f in (p / "tests").rglob("*"):
            if not f.is_file() or f.name == "Dockerfile":
                continue
            assert not f.is_symlink()
            data = f.read_bytes()
            if f.name == "test.sh":
                data = re.sub(
                    rb'(?<![\w/.-])/(app|logs|tests)(?=/|\s|$|["\x27])',
                    rb"/tmp/\1",
                    data,
                )
                if (slot - 1) % 20 + 1 == 12:
                    data = data.replace(
                        b"/var/log/mongod.log", b"/tmp/mongod.log"
                    ).replace(b"/data/db", b"/tmp/data/db")
            if f.name == "config.json":
                data = data.replace(b'"/logs/verifier/', b'"/tmp/logs/verifier/')
            b.files.write("/tmp/tests/" + f.relative_to(p / "tests").as_posix(), data)
        r = b.run(
            ["bash", "/tmp/tests/test.sh"],
            env={**env, "NODE_OPTIONS": "--dns-result-order=ipv4first"}
            if (slot - 1) % 20 + 1 == 18
            else env,
            cwd="/tmp/app",
            timeout=conf["verifier"]["timeout_sec"],
            check=False,
        )
        if r.exit_code != 0:
            raise RuntimeError("grader fault " + str(r.exit_code))
        result = json.loads(b.files.read("/tmp/logs/verifier/reward.json"))
        keys = [
            "reward",
            "f2p_passed",
            "f2p_total",
            "p2p_passed",
            "p2p_total",
            "apply_failed",
        ]
        return {k: result[k] for k in keys if k in result}


# Isolated non-scored controls only. Never return patch bodies or hidden tests.
def calibrate(slot):
    tag = "cal111"
    p, c = spec(slot)
    with swe(tag, slot, "control") as b:
        cmd = (
            c["verifier"]["collect"][0]["command"]
            .replace("/app", "/tmp/app")
            .replace("/logs", "/tmp/logs")
        )

        def collect():
            runbox(b, cmd, timeout=300)
            return b.files.read("/tmp/logs/artifacts/model.patch")

        neg = collect()
        assert not neg
        b.files.write(
            "/tmp/reference.patch", (p / "solution" / "solution.patch").read_bytes()
        )
        r = b.run(
            [
                "bash",
                "-ce",
                "git apply --whitespace=nowarn /tmp/reference.patch && git checkout -qb feature/solution && git add -A && git -c user.name=oracle -c user.email=oracle@local commit -q --no-verify -m 'Apply reference solution'",
            ],
            cwd="/tmp/app",
            timeout=120,
            check=False,
        )
        assert r.exit_code == 0, "reference application failed"
        pos = collect()
        assert 0 < len(pos) < 20000000
        log("control sizes", slot, len(neg), len(pos))

    def verify(pair):
        name, diff = pair
        s = grade(tag + name, slot, diff)
        log("calibration", json.dumps(dict(slot=slot, case=name, **s)))
        return s

    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        negres, posres = list(pool.map(verify, [("empty", neg), ("reference", pos)]))
    validate_controls(negres, posres)
    log("OK", slot)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--slot", type=int, required=True, choices=(12, 18))
    parser.add_argument(
        "--run", action="store_true", help="Allow creation of billed HF CPU sandboxes"
    )
    parser.add_argument(
        "--reproduce-blocked",
        action="store_true",
        help="Expect calibration failure. No model evaluation.",
    )
    args = parser.parse_args()
    if not args.run or not __debug__:
        parser.error("Use --run and do not disable assertions")
    import httpx
    from huggingface_hub import Sandbox

    TOKEN = os.environ.pop("HF_TOKEN")
    network = "none" if args.reproduce_blocked else offline_policy()
    with tempfile.TemporaryDirectory() as work:
        root = P(work)

        def git(*args):
            return subprocess.check_output(["git", "-C", str(root), *args])

        git("init", "-q")
        git(
            "fetch",
            "-q",
            "--depth=1",
            "https://github.com/datacurve-ai/deep-swe.git",
            REVISION,
        )
        if git("rev-parse", "FETCH_HEAD").decode().strip() != REVISION:
            raise RuntimeError("Wrong benchmark revision")
        git("checkout", "-q", "--detach", "FETCH_HEAD")
        calibrate(args.slot)
