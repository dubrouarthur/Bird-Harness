"""Generate a community/bird bundle from the exact published source archive.

No networking, upload or benchmark execution. Validation optionally uses a local
checkout of the published Harness Leaderboard Space, at the exact pinned revision.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sys
import tarfile
import tomllib
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

REV = "c331c58f2a3852711c2bd3d901e3d295bda7014f"
ROOT = Path(__file__).resolve().parents[2]
CLI_PATH = "birds/standalone.py"


def release_version(root: Path) -> str:
    """Read the reviewed checkout, never import the candidate or select a version from its URL."""
    with (root / "pyproject.toml").open("rb") as f:
        project = tomllib.load(f)["project"]
    version = project.get("version")
    if (project.get("name") != "bird-harness" or not isinstance(version, str)
            or not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", version)):
        raise ValueError("Expected a final bird-harness release in pyproject.toml")
    tree = ast.parse((root / CLI_PATH).read_text(encoding="utf-8"))
    assignments = [node.value for node in tree.body if isinstance(node, ast.Assign)
                   and any(isinstance(target, ast.Name) and target.id == "VERSION" for target in node.targets)]
    if (len(assignments) != 1 or not isinstance(assignments[0], ast.Constant)
            or assignments[0].value != version):
        raise ValueError("Bird CLI VERSION must match pyproject.toml")
    return version


VERSION = release_version(ROOT)
ARCHIVE = f"bird-harness-{VERSION}.tar.gz"
LOGO = Path(__file__).resolve().parent / "bird" / "logo.svg"
DEFAULT_HOMEPAGE = "https://github.com/dubrouarthur/Bird-Harness"
# Only these upstream files are needed to check the schema and render every public route.
VALIDATOR_SHA256 = {
    "hlb/__init__.py": "154220e61e92dfb6043d1f2f31c4c189c89b6a71232f3dc7da892b96f86eeb2d",
    "hlb/config.py": "f5e185910bcbf99fb55b3620a5a439d1aed5f78748f2f0fa3560f079fb4da8b4",
    "hlb/community.py": "63846f138d009ba4b3b1abd70855de889db2764ebd6a278189b191078b39abdf",
    "hlb/conformity.py": "30adc2a372076163b47d7e3c31179b4789082cc69aed23a4cf875fa2075cb0ed",
    "hlb/wiring.py": "359472005c430146acd193056610b23d1683c3b8dd5631b63c14714f1ec28aea",
    "hlb/data/harnesses.json": "833463aa6177db69705692ec477e1030af55ee3124cec3a6726357b46a0584f2",
    "hlb/data/models.json": "adeb819bd1d4661b6062b720731d4adc55ab52c4d9cdaa9531af286096a5c9b4",
    "hlb/data/staged_releases.json": "8e30373128b57a7605eb77b1934945a1c94ac69d24e083b72ee326e06416a198",
    "pyproject.toml": "3eee9d2c93266fbabc825cad0a0b80d0e86f1c2d3e82a08c1dcff317c67faeae",
}


def digest(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def archive_digest(path: Path) -> str:
    """Check packaging without installing, importing or extracting the candidate."""
    if path.name != ARCHIVE:
        raise ValueError(f"Expected {ARCHIVE}")
    with tarfile.open(path, "r:gz") as tar:
        entries = {}
        for member in tar:
            key = PurePosixPath(member.name)
            if (key.is_absolute() or ".." in key.parts or str(key) in entries
                    or not (member.isdir() or member.isfile())):
                raise ValueError(f"Unsafe or ambiguous tar member {key}")
            entries[str(key)] = member
        if not {"pyproject.toml", "birds/__init__.py", CLI_PATH} <= entries.keys():
            raise ValueError("Archive root must contain pyproject.toml and birds/standalone.py")
        if "birds/standalone/__init__.py" in entries:
            raise ValueError("Ambiguous CLI package in archive")
        cli = entries[CLI_PATH]
        source = ROOT / CLI_PATH
        if not cli.isfile() or cli.size != source.stat().st_size:
            raise ValueError("Archive CLI differs from the checkout")
        with tar.extractfile(cli) as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != digest(source):
                raise ValueError("Archive CLI differs from the checkout")
        pyproject = entries["pyproject.toml"]
        if not pyproject.isfile() or pyproject.size > 200_000:
            raise ValueError("Invalid pyproject.toml")
        with tar.extractfile(pyproject) as f:
            project = tomllib.load(f)["project"]
        license_id = project.get("license")
        if isinstance(license_id, dict):
            license_id = license_id.get("text")
        if (project.get("name") != "bird-harness" or project.get("version") != VERSION
                or license_id != "Apache-2.0"):
            raise ValueError("Review the Bird version and license before changing the recipe")
    return digest(path)


def public_url(url: str) -> str:
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
            or parsed.query or parsed.fragment or re.search(r"[^a-zA-Z0-9._:/-]", url)):
        raise ValueError("Expected a public HTTPS URL with no credentials, secrets or query string")
    return url.rstrip("/")


def manifest(checksum: str, homepage: str, url: str | None = None) -> dict:
    homepage = public_url(homepage)
    # Match the exact public artifact, never redirect another build or a fork.
    if (url is None and homepage == DEFAULT_HOMEPAGE and VERSION == "0.1.9"
            and checksum == "9f378446bc0a85496151ca86b8c9214e750ef3cce5f36734f4553a4f25a7e8bd"):
        url = ("https://raw.githubusercontent.com/dubrouarthur/Bird-Harness/"
               "158f76c60fcad43e3d7876bc80676cb27ed47e5f/" + ARCHIVE)
    release = public_url(url or f"{homepage}/releases/download/v{VERSION}/{ARCHIVE}")
    if not release.endswith("/" + ARCHIVE):
        raise ValueError("Release URL must point to the exact versioned archive")
    if not re.fullmatch(r"[a-f0-9]{64}", checksum):
        raise ValueError("Expected the archive SHA-256")
    cli = "<install>/venv/bin/python -I -m birds.standalone"
    src = f"Bird {VERSION}, birds.standalone CLI"
    loop = f"Bird {VERSION}, birds/canvas/work.py, Loop.run and microcompact"
    command = (
        cli + " --task-file <task_file> --model '<model>' --effort '<effort>'"
        " --base-url '<base_url>' --context-window <context_window>"
        " --max-output-tokens <max_output_tokens> --trajectory <logs>/bird/trajectory.json"
        " --isolated --external-limits"
    )
    # Harbor 0.24 makes <logs> writable by all sandbox users. Keep Bird's
    # private-directory requirement and leave the shared mount untouched.
    private = (
        'test "$(realpath -e <logs>/bird)" = "<logs>/bird" && '
        'test "$(stat -c %u:%a <logs>/bird)" = "$(id -u):700"'
    )
    # The worker runs after_run in finally, even when Bird exits abnormally.
    # Publish only a complete checkpoint. Both paths are on one mount, so
    # link creates the final name atomically and refuses any existing entry.
    publish = (
        private + ' && cd -P <logs>/bird && test "$(pwd -P)" = "<logs>/bird" && '
        'test -f trajectory.json && '
        'test ! -L trajectory.json && test "$(stat -c %u:%a:%h trajectory.json)" = "$(id -u):600:1" && '
        'ln -PT trajectory.json ../trajectory.json && unlink trajectory.json'
    )
    return {
        "schema": 1,
        "id": "bird",
        "display": "Bird",
        "vendor": "Bird",
        "homepage": homepage,
        "license": "Apache-2.0",
        "logo": "logo.svg",
        "version": VERSION,
        "install": {
            "release": {"url": release, "sha256": checksum, "format": "tar.gz"},
            "tools": ["uv"],
            "system_packages": ["curl", "coreutils", "tar", "bash", "git"],
            "setup": [
                "uv python install 3.12",
                "uv venv --clear --python 3.12 <install>/venv",
                "uv pip install --python <install>/venv/bin/python <install>",
                'test "$(realpath -e <logs>)" = "<logs>" && mkdir -m 700 -- <logs>/bird',
            ],
        },
        "version_command": cli + " --version",
        "wire_api": "openai-chat",
        "key_env": "BIRD_API_KEY",
        # Only the log uses the private mask. Restore the inherited mask for
        # the CLI and its children so tasks keep their normal file permissions.
        "run": ('saved=$(umask); umask 077; set -C; ' + private +
                ' && { umask "$saved"; exec ' + command + '; } > <logs>/bird/bird.log 2>&1'),
        "after_run": [publish],
        "trajectory": "atif",
        "settings": {
            "context_window": {"given": True, "path": ["run"], "source": src + ", --context-window"},
            "output_limit": {"given": True, "path": ["run"], "source": src + ", --max-output-tokens"},
            "input_modalities": {
                "given": False, "path": None, "assumes": "text only",
                "why": "The standalone tool protocol returns text.", "source": src,
            },
            "compaction": {
                "trigger": "Context pressure during the task",
                "method": "Shorten earlier tool outputs while preserving calls and their corresponding results.",
                "source": loop,
            },
            "effort": {"path": ["run"], "sends": "Reasoning effort set by --effort", "source": src},
            "sampling": {"sends": "Provider defaults", "source": src},
            "disabled": [],
            "tools": {
                "default": "project_run, project_read, project_write, project_edit",
                "source": src,
            },
            "instructions": {
                "files": "The task is supplied via --task-file, external to the working tree.",
                "source": src,
            },
            "permissions": {
                "mode": "Noninteractive, inside a disposable task sandbox. Isolation is provided externally.",
                "source": src + ", --isolated",
            },
            "loop": {"limits": "Harbor sets the trial timeout. No additional trial budget. Per-command timeout and nonprogress stops remain.", "source": loop},
        },
        "board": {
            "command": (
                "python -Im birds.standalone --model <model> --effort <effort> --task-file <task> "
                "--base-url $METER --context-window $CTX --max-output-tokens $OUT "
                "--trajectory $LOG --isolated --external-limits"
            ),
            "wire_api": "OpenAI Chat Completions through the leaderboard meter",
            "deviations": "Text-only standalone runner. Uses the supplied model, effort and route limits.",
        },
    }


def validate(folder: Path, checkout: Path) -> None:
    for name, pinned in VALIDATOR_SHA256.items():
        if digest(checkout / name) != pinned:
            raise ValueError(f"Check out the official Space at {REV} before validation: {name}")
    sys.path.append(str(checkout.resolve()))
    from hlb import community, config
    if Path(community.__file__).resolve() != (checkout / "hlb/community.py").resolve():
        raise ValueError("Wrong Harness Leaderboard package")
    bundle = community.bundle(folder)
    recipe = bundle["manifest"]
    problems = community.check_schema(recipe, folder)
    errors = [p.message for p in problems if p.level == "error"]
    if errors:
        raise ValueError(errors)
    errors = community.conformity_problems(bundle)
    if errors:
        raise ValueError(errors)
    rendered = 0
    for model, spec in config.models().items():
        if not config.released(model):
            continue
        provider = spec["default_provider"]
        for effort in config.reasoning_efforts(model):
            plan = community.render(recipe, config.route_model(model, provider), effort, spec["limits"][provider])
            if plan["trajectory"] != "atif" or plan["key_env"] != "BIRD_API_KEY":
                raise ValueError("Unexpected trajectory or credential channel")
            rendered += 1
    print(f"HLB {REV}: schema and conformity passed, {rendered} route plans rendered")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--homepage", default=DEFAULT_HOMEPAGE)
    parser.add_argument("--release-url", help="Override the GitHub release URL, e.g. an immutable public HF URL")
    parser.add_argument("--out", type=Path, default=LOGO.parent, help="Target directory named bird")
    parser.add_argument("--validate-with", type=Path, help=f"Local checkout of harness-leaderboard at {REV}")
    args = parser.parse_args()
    if args.out.name != "bird":
        parser.error("--out must end in bird")
    # Only the source repository packages releases. A consumer archive need not contain the benchmark data.
    import subprocess
    subprocess.run([sys.executable, "-B", str(ROOT / "bench/campaign/release_check.py")], check=True)
    recipe = manifest(archive_digest(args.archive), args.homepage, args.release_url)
    args.out.mkdir(parents=True, exist_ok=True)
    if LOGO.resolve() != (args.out / LOGO.name).resolve():
        (args.out / LOGO.name).write_bytes(LOGO.read_bytes())
    target = args.out / "manifest.json"
    target.write_text(json.dumps(recipe, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{target}  {digest(target)}")
    if args.validate_with:
        validate(args.out, args.validate_with)


if __name__ == "__main__":
    main()
